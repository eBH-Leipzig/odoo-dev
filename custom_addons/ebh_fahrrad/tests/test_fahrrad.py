# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestFahrrad(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kunde = cls.env["res.partner"].create({"name": "Test Kunde Rad"})
        cls.marke = cls.env["ebh.fahrrad.marke"].create({"name": "TestMarke"})
        cls.modell = cls.env["ebh.fahrrad.modell"].create(
            {"name": "T1", "marke_id": cls.marke.id}
        )
        cls.kat_ebikes = cls.env["product.category"].create(
            {"name": "Test eBikes", "ebh_fahrrad": True}
        )
        cls.kat_city = cls.env["product.category"].create(
            {"name": "Test eCitybike", "parent_id": cls.kat_ebikes.id}
        )
        cls.kat_zubehoer = cls.env["product.category"].create({"name": "Test Zubehör"})
        cls.rad_artikel = cls.env["product.product"].create(
            {
                "name": "TestMarke T1 Artikel",
                "is_storable": True,
                "tracking": "serial",
                "categ_id": cls.kat_city.id,
            }
        )
        cls.modell.product_tmpl_id = cls.rad_artikel.product_tmpl_id
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )

    def _liefern(self, product, lot, partner):
        stock = self.warehouse.lot_stock_id
        self.env["stock.quant"]._update_available_quantity(
            product, stock, 1, lot_id=lot
        )
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.warehouse.out_type_id.id,
                "partner_id": partner.id if partner else False,
                "location_id": stock.id,
                "location_dest_id": self.env.ref("stock.stock_location_customers").id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": product.id,
                            "product_uom_qty": 1,
                            "location_id": stock.id,
                            "location_dest_id": self.env.ref(
                                "stock.stock_location_customers"
                            ).id,
                        },
                    )
                ],
            }
        )
        picking.action_confirm()
        picking.action_assign()
        picking.move_line_ids.lot_id = lot
        picking.move_ids.picked = True
        picking._action_done()
        self.assertEqual(picking.state, "done")
        return picking

    # --- Marken und Modelle -------------------------------------------------

    def test_marke_bekommt_platzhalter(self):
        platzhalter = self.marke.platzhalter_modell()
        self.assertEqual(platzhalter.name, "unbekannt")
        self.assertTrue(platzhalter.ist_platzhalter)
        self.assertEqual(self.modell.display_name, "TestMarke T1")

    def test_marke_doppelt_verboten(self):
        with self.assertRaises(ValidationError):
            self.env["ebh.fahrrad.marke"].create({"name": "  testmarke "})

    def test_modell_doppelt_verboten(self):
        with self.assertRaises(ValidationError):
            self.env["ebh.fahrrad.modell"].create(
                {"name": "t1", "marke_id": self.marke.id}
            )

    # --- Rad-Akte -----------------------------------------------------------

    def test_fremdes_rad_anlegen(self):
        rad = self.env["ebh.fahrrad"].create(
            {
                "partner_id": self.kunde.id,
                "modell_id": self.marke.platzhalter_modell().id,
                "bezeichnung": "Vitalo Klapprad",
                "rahmennummer": " ab-12 34 ",
            }
        )
        self.assertEqual(rad.marke_id, self.marke)
        # Rahmennummer bleibt wie eingegeben, nur äußere Leerzeichen weg
        self.assertEqual(rad.rahmennummer, "ab-12 34")
        self.assertEqual(rad.rahmennummer_vergleich, "AB1234")
        self.assertFalse(rad.von_uns)
        self.assertEqual(rad.display_name, "TestMarke Vitalo Klapprad · ab-12 34")
        self.assertEqual(self.kunde.ebh_fahrrad_count, 1)

    def test_rahmennummer_doppelt_verboten(self):
        self.env["ebh.fahrrad"].create(
            {"partner_id": self.kunde.id, "rahmennummer": "XY99"}
        )
        with self.assertRaises(ValidationError):
            self.env["ebh.fahrrad"].create(
                {"partner_id": self.kunde.id, "rahmennummer": "xy-99"}
            )

    def test_modell_muss_zur_marke_passen(self):
        andere = self.env["ebh.fahrrad.marke"].create({"name": "AndereMarke"})
        with self.assertRaises(ValidationError):
            self.env["ebh.fahrrad"].create(
                {
                    "partner_id": self.kunde.id,
                    "marke_id": andere.id,
                    "modell_id": self.modell.id,
                }
            )

    # --- Automatisch beim Verkauf -------------------------------------------

    def test_verkauf_legt_rad_akte_an(self):
        lot = self.env["stock.lot"].create(
            {"name": "EBH-9001", "ref": "WTU 123 45", "product_id": self.rad_artikel.id}
        )
        picking = self._liefern(self.rad_artikel, lot, self.kunde)
        rad = self.env["ebh.fahrrad"].search([("lot_id", "=", lot.id)])
        self.assertEqual(len(rad), 1)
        self.assertEqual(rad.partner_id, self.kunde)
        self.assertEqual(rad.modell_id, self.modell)
        self.assertEqual(rad.marke_id, self.marke)
        self.assertEqual(rad.ebh_nummer, "EBH-9001")
        self.assertEqual(rad.rahmennummer, "WTU 123 45")
        self.assertEqual(rad.verkauf_picking_id, picking)
        self.assertTrue(rad.von_uns)
        self.assertEqual(
            rad.kaufdatum,
            fields.Date.context_today(rad, timestamp=picking.date_done),
        )
        # Akte bleibt, auch wenn der Artikel später archiviert wird
        self.rad_artikel.product_tmpl_id.active = False
        self.assertEqual(rad.modell_id, self.modell)
        # Zweiter Aufruf legt keine zweite Akte an
        self.env["ebh.fahrrad"].ebh_aus_seriennummer(lot, self.kunde, picking)
        self.assertEqual(
            self.env["ebh.fahrrad"].search_count([("lot_id", "=", lot.id)]), 1
        )

    def test_verkauf_ohne_modell_nutzt_artikelnamen(self):
        artikel = self.env["product.product"].create(
            {
                "name": "Unbekanntes Lagerrad",
                "is_storable": True,
                "tracking": "serial",
                "categ_id": self.kat_ebikes.id,
            }
        )
        lot = self.env["stock.lot"].create(
            {"name": "EBH-9002", "product_id": artikel.id}
        )
        self._liefern(artikel, lot, self.kunde)
        rad = self.env["ebh.fahrrad"].search([("lot_id", "=", lot.id)])
        self.assertFalse(rad.modell_id)
        self.assertEqual(rad.bezeichnung, "Unbekanntes Lagerrad")
        self.assertFalse(rad.rahmennummer)

    def test_zubehoer_und_ohne_kunde_keine_akte(self):
        zubehoer = self.env["product.product"].create(
            {
                "name": "Test Akku mit Seriennummer",
                "is_storable": True,
                "tracking": "serial",
                "categ_id": self.kat_zubehoer.id,
            }
        )
        lot = self.env["stock.lot"].create(
            {"name": "AKKU-1", "product_id": zubehoer.id}
        )
        self._liefern(zubehoer, lot, self.kunde)
        self.assertFalse(self.env["ebh.fahrrad"].search([("lot_id", "=", lot.id)]))
        lot2 = self.env["stock.lot"].create(
            {"name": "EBH-9003", "product_id": self.rad_artikel.id}
        )
        self._liefern(self.rad_artikel, lot2, False)
        self.assertFalse(self.env["ebh.fahrrad"].search([("lot_id", "=", lot2.id)]))

    def test_suche_ueber_nummern(self):
        rad = self.env["ebh.fahrrad"].create(
            {
                "partner_id": self.kunde.id,
                "rahmennummer": "WAW 2024-77",
                "zusatznummer": "BikeID 555-ABC",
            }
        )
        suche = self.env["ebh.fahrrad"].name_search
        self.assertIn(rad.id, [r[0] for r in suche("WAW 2024")])
        self.assertIn(rad.id, [r[0] for r in suche("WAW202477")])
        self.assertIn(rad.id, [r[0] for r in suche("555-ABC")])

    def test_verkauf_an_leasinggesellschaft(self):
        tag = self.env["res.partner.category"].search(
            [("name", "=", "Leasinggesellschaft")], limit=1
        ) or self.env["res.partner.category"].create({"name": "Leasinggesellschaft"})
        leasing = self.env["res.partner"].create(
            {"name": "Test Leasing GmbH", "is_company": True, "category_id": tag.ids}
        )
        lot = self.env["stock.lot"].create(
            {"name": "EBH-9010", "product_id": self.rad_artikel.id}
        )
        self.env["stock.quant"]._update_available_quantity(
            self.rad_artikel, self.warehouse.lot_stock_id, 1, lot_id=lot
        )
        auftrag = self.env["sale.order"].create(
            {
                "partner_id": leasing.id,
                "partner_shipping_id": self.kunde.id,
                "order_line": [
                    (0, 0, {"product_id": self.rad_artikel.id, "product_uom_qty": 1})
                ],
            }
        )
        auftrag.action_confirm()
        picking = auftrag.picking_ids
        picking.action_assign()
        picking.move_line_ids.lot_id = lot
        picking.move_ids.picked = True
        picking._action_done()
        rad = self.env["ebh.fahrrad"].search([("lot_id", "=", lot.id)])
        # Fahrer (Lieferadresse) ist der Kunde, Leasinggesellschaft wird gesetzt
        self.assertEqual(rad.partner_id, self.kunde)
        self.assertEqual(rad.leasing_partner_id, leasing)
        self.assertFalse(rad.leasing_paket)

    def test_normaler_verkauf_ohne_leasing(self):
        lot = self.env["stock.lot"].create(
            {"name": "EBH-9011", "product_id": self.rad_artikel.id}
        )
        self._liefern(self.rad_artikel, lot, self.kunde)
        rad = self.env["ebh.fahrrad"].search([("lot_id", "=", lot.id)])
        self.assertFalse(rad.leasing_partner_id)

    def test_mitarbeiter_legt_marke_und_modell_an(self):
        mitarbeiter = self.env["res.users"].create(
            {
                "name": "Test Werkstatt",
                "login": "test_werkstatt_rad",
                "group_ids": [(6, 0, [self.env.ref("base.group_user").id])],
            }
        )
        env = self.env(user=mitarbeiter)
        marke_id, _name = env["ebh.fahrrad.marke"].name_create("Test Riese")
        modell_id, _name = (
            env["ebh.fahrrad.modell"]
            .with_context(default_marke_id=marke_id)
            .name_create("Test Supercharger")
        )
        modell = env["ebh.fahrrad.modell"].browse(modell_id)
        self.assertEqual(modell.marke_id.id, marke_id)
        rad = env["ebh.fahrrad"].create(
            {"partner_id": self.kunde.id, "marke_id": marke_id, "modell_id": modell_id}
        )
        self.assertIn("Test Supercharger", rad.display_name)
