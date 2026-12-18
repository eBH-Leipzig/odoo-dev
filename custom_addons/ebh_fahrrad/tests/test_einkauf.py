# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestBestellvorschlag(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kat = cls.env["product.category"].create(
            {"name": "Test Räder Einkauf", "ebh_fahrrad": True}
        )
        cls.stock = (
            cls.env["stock.warehouse"]
            .search([("company_id", "=", cls.env.company.id)], limit=1)
            .lot_stock_id
        )
        cls.kunde = cls.env["res.partner"].create({"name": "Test Kunde Einkauf"})

    def _lieferant(self, name, schwelle=0):
        return self.env["res.partner"].create(
            {"name": name, "is_company": True, "ebh_bestell_schwelle": schwelle}
        )

    def _rad(self, name, lieferant, grundsortiment=False, im_lager=0):
        rad = self.env["product.product"].create(
            {
                "name": name,
                "type": "consu",
                "categ_id": self.kat.id,
                "ebh_grundsortiment": grundsortiment,
                "seller_ids": [(0, 0, {"partner_id": lieferant.id, "price": 1000})],
            }
        )
        for i in range(im_lager):
            lot = self.env["stock.lot"].create(
                {"name": f"{name}-{i}", "product_id": rad.id}
            )
            self.env["stock.quant"]._update_available_quantity(
                rad, self.stock, 1, lot_id=lot
            )
        return rad

    def _vorschlag(self, lieferant):
        werte = self.env["ebh.bestellvorschlag"]._ebh_vorschlag_berechnen(lieferant)
        return {w["product_id"]: w for w in werte}

    def test_kunde_wartet_und_grundsortiment(self):
        """Happy Path VanMoof: 6 Varianten Grundsortiment, Schwelle 4."""
        vm = self._lieferant("Test VanMoof", schwelle=4)
        raeder = [
            self._rad(
                f"Test VM {i}", vm, grundsortiment=True, im_lager=1 if i < 2 else 0
            )
            for i in range(6)
        ]
        # Kunde kauft Variante 2 (nicht da)
        auftrag = self.env["sale.order"].create(
            {
                "partner_id": self.kunde.id,
                "order_line": [
                    (0, 0, {"product_id": raeder[2].id, "product_uom_qty": 1})
                ],
            }
        )
        auftrag.action_confirm()
        v = self._vorschlag(vm)
        self.assertEqual(v[raeder[2].id]["grund"], "rueckstand")
        # 1 für den Kunden + 1 fürs Grundsortiment
        self.assertEqual(v[raeder[2].id]["menge"], 2)
        self.assertIn(auftrag.name, v[raeder[2].id]["info"])
        self.assertEqual(v[raeder[0].id]["menge"], 0)
        for rad in raeder[3:]:
            self.assertEqual(v[rad.id]["grund"], "grundsortiment")
            self.assertEqual(v[rad.id]["menge"], 1)
        # 5 Räder Bedarf >= Schwelle 4: nichts aufgefüllt
        self.assertEqual(sum(w["menge"] for w in v.values()), 5)
        self.assertFalse([w for w in v.values() if w["grund"] == "auffuellen"])

    def test_auffuellen_bis_schwelle(self):
        """Deruiz: 1 Rad Bedarf, Rabatt ab 10 → Vorschlag 10, Grundsortiment zuerst."""
        dr = self._lieferant("Test Deruiz", schwelle=10)
        fokus = self._rad("Test DR Fokus", dr, grundsortiment=True)
        andere = self._rad("Test DR Andere", dr, im_lager=2)
        v = self._vorschlag(dr)
        self.assertEqual(sum(w["menge"] for w in v.values()), 10)
        self.assertEqual(v[fokus.id]["grund"], "grundsortiment")
        self.assertGreaterEqual(v[fokus.id]["menge"], v[andere.id]["menge"])
        self.assertEqual(v[andere.id]["grund"], "auffuellen")

    def test_ohne_bedarf_kein_vorschlag(self):
        """Edge Case: alles da → nichts bestellen, auch nicht bis zur Schwelle."""
        lm = self._lieferant("Test Lemmo", schwelle=4)
        self._rad("Test Lemmo One", lm, grundsortiment=True, im_lager=1)
        self._rad("Test Lemmo Two", lm, im_lager=0)
        v = self._vorschlag(lm)
        self.assertEqual(sum(w["menge"] for w in v.values()), 0)
        zubehoer = self.env["product.product"].create(
            {
                "name": "Test Schloss",
                "type": "consu",
                "seller_ids": [(0, 0, {"partner_id": lm.id, "price": 10})],
            }
        )
        self.assertNotIn(zubehoer.id, v)

    def test_bestellung_anlegen(self):
        tw = self._lieferant("Test Tenways")
        rad = self._rad("Test TW 1", tw, grundsortiment=True)
        vorschlag = self.env["ebh.bestellvorschlag"].create({"partner_id": tw.id})
        vorschlag._onchange_partner_id()
        self.assertEqual(vorschlag.zeile_ids.menge, 1)
        aktion = vorschlag.ebh_bestellung_anlegen()
        bestellung = self.env["purchase.order"].browse(aktion["res_id"])
        self.assertEqual(bestellung.partner_id, tw)
        self.assertEqual(bestellung.order_line.product_id, rad)
        self.assertEqual(bestellung.order_line.product_qty, 1)
        self.assertEqual(bestellung.order_line.price_unit, 1000)
        # API für ClaudIA
        daten = self.env["ebh.bestellvorschlag"].ebh_bestellvorschlag(tw.id)
        self.assertEqual(daten["zeilen"][0]["artikel"], rad.display_name)
        # Nochmal ohne Menge: öffnet die offene Bestellung, legt keine zweite an
        vorschlag.zeile_ids.menge = 0
        vorschlag.ebh_bestellung_anlegen()
        self.assertEqual(
            self.env["purchase.order"].search_count([("partner_id", "=", tw.id)]), 1
        )
        leer = self.env["ebh.bestellvorschlag"].create(
            {"partner_id": self._lieferant("Test Leer").id}
        )
        with self.assertRaises(UserError):
            leer.ebh_bestellung_anlegen()


@tagged("post_install", "-at_install")
class TestNachbestellenBeiAuftrag(TransactionCase):
    """Kunde kauft, was nicht da ist → Anfrage beim Lieferanten, gebündelt."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Einstellung wie ops/einrichtung.py nachbestellen()
        route = cls.env.ref("stock.route_warehouse0_mto").with_context(
            active_test=False
        )
        route.active = True
        route.product_categ_selectable = True
        cls.wh = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        regeln = route.rule_ids | cls.wh.mto_pull_id
        regeln.write({"active": True, "procure_method": "mts_else_mto"})
        cls.kat = cls.env["product.category"].create(
            {
                "name": "Test Räder MTO",
                "ebh_fahrrad": True,
                "route_ids": [(4, route.id)],
            }
        )
        cls.vm = cls.env["res.partner"].create(
            {"name": "Test VanMoof MTO", "is_company": True, "ebh_bestell_schwelle": 4}
        )
        cls.kunde = cls.env["res.partner"].create({"name": "Test Kunde MTO"})

    def _rad(self, name, lieferant=True, grundsortiment=False):
        werte = {
            "name": name,
            "type": "consu",
            "categ_id": self.kat.id,
            "ebh_grundsortiment": grundsortiment,
        }
        if lieferant:
            werte["seller_ids"] = [(0, 0, {"partner_id": self.vm.id, "price": 2100})]
        return self.env["product.product"].create(werte)

    def _verkaufen(self, rad, kunde=None):
        auftrag = self.env["sale.order"].create(
            {
                "partner_id": (kunde or self.kunde).id,
                "warehouse_id": self.wh.id,
                "order_line": [(0, 0, {"product_id": rad.id, "product_uom_qty": 1})],
            }
        )
        auftrag.action_confirm()
        return auftrag

    def _anfrage(self):
        return self.env["purchase.order"].search(
            [("partner_id", "=", self.vm.id), ("state", "=", "draft")]
        )

    def test_auftraege_sammeln_sich_in_einer_anfrage(self):
        a5 = self._rad("Test A5 Grau MTO", grundsortiment=True)
        s5 = self._rad("Test S5 Grau MTO", grundsortiment=True)
        erster = self._verkaufen(a5)
        zweiter = self._verkaufen(a5, self.env["res.partner"].create({"name": "K2"}))
        anfrage = self._anfrage()
        self.assertEqual(len(anfrage), 1, "eine Anfrage je Lieferant")
        self.assertEqual(anfrage.order_line.product_id, a5)
        self.assertEqual(sum(anfrage.order_line.mapped("product_qty")), 2)
        self.assertIn(erster, anfrage._get_sale_orders())
        self.assertIn(zweiter, anfrage._get_sale_orders())
        # Bestellvorschlag zählt die Anfrage mit, bestellt die Kunden nicht doppelt
        werte = {
            w["product_id"]: w
            for w in self.env["ebh.bestellvorschlag"]._ebh_vorschlag_berechnen(self.vm)
        }
        self.assertEqual(werte[a5.id]["anfrage"], 2)
        self.assertEqual(werte[a5.id]["grund"], "rueckstand")
        self.assertIn("in der Anfrage", werte[a5.id]["info"])
        # Grundsortiment: je 1 fehlt (A5 und S5) → 2 dazu, mit Anfrage 4 = Schwelle
        self.assertEqual(werte[a5.id]["menge"], 1)
        self.assertEqual(werte[s5.id]["menge"], 1)
        vorschlag = self.env["ebh.bestellvorschlag"].create({"partner_id": self.vm.id})
        vorschlag._onchange_partner_id()
        self.assertEqual(vorschlag.anfrage_id, anfrage)
        vorschlag.ebh_bestellung_anlegen()
        self.assertEqual(len(self._anfrage()), 1, "ergänzt, keine zweite Bestellung")
        self.assertEqual(sum(anfrage.order_line.mapped("product_qty")), 4)
        # Bestellen und einbuchen: das Rad ist für den Kunden reserviert
        anfrage.button_confirm()
        eingang = anfrage.picking_ids
        eingang.button_validate()
        lieferung = erster.picking_ids
        self.assertEqual(lieferung.move_ids.quantity, 1, "für den Kunden reserviert")
        self.assertTrue(
            eingang.message_ids.filtered(lambda m: erster.name in (m.body or ""))
        )
        self.assertTrue(
            erster.message_ids.filtered(lambda m: eingang.name in (m.body or ""))
        )

    def test_aussenlager_zaehlt_als_da(self):
        rad = self._rad("Test Rad im Außenlager MTO")
        aussen = self.env["stock.warehouse"].create(
            {"name": "Test Außenlager MTO", "code": "TAM"}
        )
        lot = self.env["stock.lot"].create({"name": "EBH-TAM1", "product_id": rad.id})
        self.env["stock.quant"]._update_available_quantity(
            rad, aussen.lot_stock_id, 1, lot_id=lot
        )
        self._verkaufen(rad)
        self.assertFalse(
            self._anfrage(), "Rad steht im Außenlager: umlagern statt bestellen"
        )

    def test_ohne_lieferant_wird_nichts_bestellt(self):
        """Edge Case: Artikel ohne Lieferant blockiert den Auftrag nicht."""
        rad = self._rad("Test Rad ohne Lieferant MTO", lieferant=False)
        auftrag = self._verkaufen(rad)
        self.assertEqual(auftrag.state, "sale")
        self.assertFalse(self._anfrage())

    def test_bestellung_fuer_auftrag(self):
        """Teil von Hand für einen Werkstattauftrag bestellen."""
        teil = self.env["product.product"].create(
            {
                "name": "Test Bremsbelag MTO",
                "is_storable": True,
                "seller_ids": [(0, 0, {"partner_id": self.vm.id, "price": 9})],
            }
        )
        kabel = self.env["product.product"].create(
            {
                "name": "Test Schaltzug MTO",
                "is_storable": True,
                "seller_ids": [(0, 0, {"partner_id": self.vm.id, "price": 3})],
            }
        )
        auftrag = self._verkaufen(kabel)  # Kabel steht schon im Auftrag
        anfragen_vorher = self._anfrage()
        bestellung = self.env["purchase.order"].create(
            {
                "partner_id": self.vm.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": teil.id,
                            "product_qty": 2,
                            "ebh_auftrag_id": auftrag.id,
                        },
                    ),
                ],
            }
        )
        neu = auftrag.order_line.filtered(lambda z: z.product_id == teil)
        self.assertEqual(neu.product_uom_qty, 2, "im Auftrag nachgetragen")
        self.assertEqual(bestellung.order_line.sale_line_id, neu)
        self.assertEqual(bestellung.order_line.ebh_kunde_id, self.kunde)
        self.assertEqual(
            self._anfrage() - bestellung, anfragen_vorher, "keine doppelte Anfrage"
        )
        self.assertTrue(
            auftrag.picking_ids.move_ids.filtered(lambda m: m.product_id == teil)
        )
        # Artikel steht schon im Auftrag → nur verknüpfen
        bestellung.order_line = [
            (
                0,
                0,
                {
                    "product_id": kabel.id,
                    "product_qty": 1,
                    "ebh_auftrag_id": auftrag.id,
                },
            )
        ]
        self.assertEqual(
            len(auftrag.order_line.filtered(lambda z: z.product_id == kabel)), 1
        )
        # Einbuchen → für den Kunden reserviert
        bestellung.button_confirm()
        bestellung.picking_ids.button_validate()
        zug = auftrag.picking_ids.move_ids.filtered(lambda m: m.product_id == teil)
        self.assertEqual(zug.quantity, 2)

    def test_auftrag_ueber_kunden_finden(self):
        kunde = self.env["res.partner"].create({"name": "Test Kunde Suche Zzyzx"})
        teil = self.env["product.product"].create(
            {"name": "Test Teil Suche", "is_storable": True}
        )
        auftrag = self.env["sale.order"].create(
            {
                "partner_id": kunde.id,
                "order_line": [(0, 0, {"product_id": teil.id, "product_uom_qty": 1})],
            }
        )
        # Suche nach dem Kundennamen findet den Auftrag
        gefunden = (
            self.env["sale.order"]
            .with_context(sale_show_partner_name=True)
            .name_search("Zzyzx")
        )
        self.assertIn(auftrag.id, [g[0] for g in gefunden])
        # Kunde gewählt, genau ein offener Auftrag → wird gleich gesetzt
        zeile = self.env["purchase.order.line"].new({"ebh_kunde_id": kunde.id})
        zeile._onchange_ebh_kunde_id()
        self.assertEqual(zeile.ebh_auftrag_id, auftrag)


class TestLieferantJePosition(TransactionCase):
    """Lieferant in der Auftragsposition und Hinweis „Billiger bei …“."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        route = cls.env.ref("stock.route_warehouse0_mto").with_context(
            active_test=False
        )
        route.active = True
        cls.wh = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        (route.rule_ids | cls.wh.mto_pull_id).write(
            {"active": True, "procure_method": "mts_else_mto"}
        )
        cls.kunde = cls.env["res.partner"].create({"name": "Test Kunde LP"})
        cls.hartje = cls.env["res.partner"].create(
            {"name": "Test Hartje LP", "is_company": True}
        )
        cls.grofa = cls.env["res.partner"].create(
            {"name": "Test Grofa LP", "is_company": True}
        )
        cls.belag = cls.env["product.product"].create(
            {
                "name": "Test Bremsbelag CBP-530",
                "type": "consu",
                "is_storable": True,
                "route_ids": [(4, route.id)],
                "seller_ids": [
                    (0, 0, {"partner_id": cls.hartje.id, "price": 5.39}),
                    (0, 0, {"partner_id": cls.grofa.id, "price": 4.90}),
                ],
            }
        )

    def _belag_verkaufen(self, lieferant=None):
        auftrag = self.env["sale.order"].create(
            {
                "partner_id": self.kunde.id,
                "warehouse_id": self.wh.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.belag.id,
                            "product_uom_qty": 2,
                            "ebh_lieferant_id": lieferant and lieferant.id,
                        },
                    )
                ],
            }
        )
        auftrag.action_confirm()
        return self.env["purchase.order.line"].search(
            [("product_id", "=", self.belag.id), ("state", "=", "draft")]
        )

    def test_nachbestellung_beim_gewaehlten_lieferanten(self):
        """Happy Path: Lieferant der Position gewinnt, Hinweis nennt den billigeren."""
        zeile = self._belag_verkaufen(self.hartje)
        self.assertEqual(zeile.order_id.partner_id, self.hartje)
        self.assertEqual(zeile.price_unit, 5.39)
        self.assertTrue(
            zeile.ebh_billiger.startswith("Billiger bei Test Grofa LP: 4,90")
        )

    def test_ohne_lieferant_der_guenstigste(self):
        """Edge Case: leer → Odoo nimmt den günstigsten, kein Hinweis."""
        zeile = self._belag_verkaufen()
        self.assertEqual(zeile.order_id.partner_id, self.grofa)
        self.assertFalse(zeile.ebh_billiger)
