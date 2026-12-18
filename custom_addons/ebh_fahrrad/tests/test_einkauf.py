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
        vorschlag.zeile_ids.menge = 0
        with self.assertRaises(UserError):
            vorschlag.ebh_bestellung_anlegen()
