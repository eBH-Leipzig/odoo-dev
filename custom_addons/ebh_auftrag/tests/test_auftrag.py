# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestAuftrag(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Partner = cls.env["res.partner"]
        cls.kunde = Partner.create({"name": "Test Kundin"})
        cls.agl = Partner.create({"name": "Test AGL GmbH", "is_company": True})
        cls.leasing = Partner.create(
            {
                "name": "Test Leasing GmbH",
                "is_company": True,
                "ebh_rechnung_an_id": cls.agl.id,
            }
        )
        cls.versicherung = Partner.create(
            {"name": "Test Versicherung AG", "is_company": True}
        )
        cls.hersteller = Partner.create({"name": "Test Werk GmbH", "is_company": True})
        cls.marke = cls.env["ebh.fahrrad.marke"].create(
            {"name": "TestMarkeA", "hersteller_id": cls.hersteller.id}
        )
        cls.rad = cls.env["ebh.fahrrad"].create(
            {
                "partner_id": cls.kunde.id,
                "marke_id": cls.marke.id,
                "modell_id": cls.marke.platzhalter_modell().id,
                "leasing_partner_id": cls.leasing.id,
                "versicherung_partner_id": cls.versicherung.id,
            }
        )
        cls.service = cls.env["product.product"].create(
            {
                "name": "Test Inspektion",
                "type": "service",
                "invoice_policy": "order",
                "list_price": 100.0,
            }
        )

    def _auftrag(self, zahler):
        auftrag = self.env["sale.order"].create(
            {
                "partner_id": self.kunde.id,
                "ebh_fahrrad_id": self.rad.id,
                "order_line": [
                    (0, 0, {"product_id": self.service.id, "price_unit": preis})
                    for preis in [10.0 * (i + 1) for i in range(len(zahler))]
                ],
            }
        )
        for zeile, partner in zip(auftrag.order_line, zahler):
            if partner:
                zeile.ebh_rechnungsempfaenger_id = partner
        return auftrag

    def test_vorgabe_ist_kunde(self):
        auftrag = self._auftrag([False])
        self.assertEqual(auftrag.order_line.ebh_rechnungsempfaenger_id, self.kunde)
        self.assertFalse(auftrag.ebh_mehrere_empfaenger)

    def test_vorschlaege_aus_dem_rad(self):
        auftrag = self._auftrag([False])
        rollen = auftrag.ebh_empfaenger_vorschlaege()
        self.assertEqual(
            list(rollen.items()),
            [
                (str(self.kunde.id), "Kunde"),
                (str(self.agl.id), "Leasing"),  # „Rechnungen gehen an“
                (str(self.versicherung.id), "Versicherung"),
                (str(self.hersteller.id), "Hersteller"),
            ],
        )

    def test_auswahl_vorschlaege_oben_mit_rolle(self):
        rollen = f"{self.versicherung.id}:Versicherung|{self.agl.id}:Leasing"
        treffer = (
            self.env["res.partner"]
            .with_context(ebh_rollen=rollen)
            .name_search("", limit=50)
        )
        self.assertEqual(
            treffer[0], (self.versicherung.id, "Test Versicherung AG · Versicherung")
        )
        self.assertEqual(treffer[1], (self.agl.id, "Test AGL GmbH · Leasing"))
        self.assertNotIn(self.agl.id, [t[0] for t in treffer[2:]])
        # Suche nach Namen findet weiterhin jeden Kontakt
        treffer = (
            self.env["res.partner"]
            .with_context(ebh_rollen=rollen)
            .name_search("Test Werk")
        )
        self.assertEqual([t[0] for t in treffer], [self.hersteller.id])

    def test_rechnung_je_empfaenger_kunde_an_kasse(self):
        auftrag = self._auftrag([False, self.agl, self.versicherung, self.agl])
        self.assertTrue(auftrag.ebh_mehrere_empfaenger)
        auftrag.action_confirm()
        rechnungen = auftrag._create_invoices()
        self.assertEqual(len(rechnungen), 2)
        nach_partner = {r.partner_id: r for r in rechnungen}
        self.assertEqual(set(nach_partner), {self.agl, self.versicherung})
        self.assertEqual(len(nach_partner[self.agl].invoice_line_ids), 2)
        self.assertEqual(len(nach_partner[self.versicherung].invoice_line_ids), 1)
        # Kundenposition bleibt offen für die Kasse
        kunden_zeile = auftrag.order_line.filtered(
            lambda z: z.ebh_rechnungsempfaenger_id == self.kunde
        )
        self.assertEqual(kunden_zeile.qty_to_invoice, 1)
        self.assertEqual(kunden_zeile.qty_invoiced, 0)

    def test_nur_kunde_normale_rechnung(self):
        auftrag = self._auftrag([False, False])
        auftrag.action_confirm()
        rechnungen = auftrag._create_invoices()
        self.assertEqual(len(rechnungen), 1)
        self.assertEqual(rechnungen.partner_id, self.kunde)
        self.assertEqual(len(rechnungen.invoice_line_ids), 2)

    def test_abschnitt_nur_mit_eigenen_positionen(self):
        auftrag = self._auftrag([self.agl])
        self.env["sale.order.line"].create(
            [
                {
                    "order_id": auftrag.id,
                    "display_type": "line_section",
                    "name": "Kunde",
                },
                {
                    "order_id": auftrag.id,
                    "product_id": self.service.id,
                    "price_unit": 5.0,
                },
                {
                    "order_id": auftrag.id,
                    "display_type": "line_section",
                    "name": "Werk",
                },
                {
                    "order_id": auftrag.id,
                    "product_id": self.service.id,
                    "price_unit": 7.0,
                    "ebh_rechnungsempfaenger_id": self.hersteller.id,
                },
            ]
        )
        auftrag.action_confirm()
        rechnungen = auftrag._create_invoices()
        werk = rechnungen.filtered(lambda r: r.partner_id == self.hersteller)
        abschnitte = werk.invoice_line_ids.filtered(
            lambda z: z.display_type == "line_section"
        ).mapped("name")
        self.assertEqual(abschnitte, ["Werk"])

    def test_rechnungsadresse_wechsel_zieht_mit(self):
        auftrag = self._auftrag([False, self.agl])
        neue = self.env["res.partner"].create(
            {
                "name": "Rechnungsadresse Kundin",
                "parent_id": self.kunde.id,
                "type": "invoice",
            }
        )
        auftrag.partner_invoice_id = neue
        zahler = auftrag.order_line.mapped("ebh_rechnungsempfaenger_id")
        self.assertIn(neue, zahler)
        self.assertNotIn(self.kunde, zahler)
        self.assertIn(self.agl, zahler)

    def test_kasse_bekommt_nur_kundenanteil(self):
        auftrag = self._auftrag([False, self.agl])
        auftrag.action_confirm()
        config = self.env["pos.config"].create({"name": "Test Kasse eBH"})
        # Artikel-Laden der Kasse braucht eine offene Kassensitzung; hier egal
        ProductTemplate = type(self.env["product.template"])
        with patch.object(ProductTemplate, "load_product_from_pos", return_value={}):
            daten = auftrag.load_sale_order_from_pos(config.id)
        kunden_zeile = auftrag.order_line.filtered(
            lambda z: z.ebh_rechnungsempfaenger_id == self.kunde
        )
        self.assertEqual([z["id"] for z in daten["sale.order.line"]], kunden_zeile.ids)
        self.assertEqual(daten["sale.order"][0]["order_line"], kunden_zeile.ids)
        self.assertEqual(
            auftrag.ebh_empfaenger_rollen.split("|")[0], f"{self.kunde.id}:Kunde"
        )

    # --- Werkstatt-Status -----------------------------------------------------

    def _werkstatt(self):
        return self.env["sale.order"].create(
            {
                "partner_id": self.kunde.id,
                "ebh_fahrrad_id": self.rad.id,
                "ebh_ist_werkstatt": True,
            }
        )

    def test_werkstatt_startet_angekuendigt(self):
        auftrag = self._werkstatt()
        self.assertEqual(auftrag.ebh_werkstatt_status, "angekuendigt")
        normal = self._auftrag([False])
        self.assertFalse(normal.ebh_werkstatt_status)

    def test_pausieren_braucht_grund(self):
        auftrag = self._werkstatt()
        with self.assertRaises(ValidationError):
            auftrag.ebh_status_setzen("pausiert")

    def test_pause_mit_grund_und_wieder_weiter(self):
        teile = self.env["ebh.pausengrund"].create({"name": "Teile warten"})
        auftrag = self._werkstatt()
        auftrag.ebh_status_setzen("pausiert", teile.id)
        self.assertEqual(auftrag.ebh_pausengrund_id, teile)
        self.assertTrue(auftrag.ebh_pausiert_seit)
        seit = auftrag.ebh_pausiert_seit
        # Grund wechseln: „pausiert seit“ bleibt
        kunde = self.env["ebh.pausengrund"].create({"name": "Kundenfreigabe warten"})
        auftrag.ebh_pausengrund_id = kunde
        auftrag.ebh_status_setzen("pausiert", kunde.id)
        self.assertEqual(auftrag.ebh_pausiert_seit, seit)
        # Weiter: Grund und Datum werden geleert
        auftrag.ebh_status_setzen("in_arbeit")
        self.assertFalse(auftrag.ebh_pausengrund_id)
        self.assertFalse(auftrag.ebh_pausiert_seit)
