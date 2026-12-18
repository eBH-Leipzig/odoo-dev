# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools.safe_eval import safe_eval


@tagged("post_install", "-at_install")
class TestRaederBestand(TransactionCase):
    """Räder im Lager: EBH-Nr. beim Eingang, Rahmennummer beim Aufbau."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.nummernkreis = cls.env["ir.sequence"].search(
            [("code", "=", "ebh.fahrrad")], limit=1
        ) or cls.env["ir.sequence"].create(
            {"name": "Fahrradnummer", "code": "ebh.fahrrad", "prefix": "EBH-"}
        )
        cls.kunde = cls.env["res.partner"].create({"name": "Test Kunde Bestand"})
        cls.kat_rad = cls.env["product.category"].create(
            {"name": "Test Räder Bestand", "ebh_fahrrad": True}
        )
        cls.kat_unter = cls.env["product.category"].create(
            {"name": "Test Trekking", "parent_id": cls.kat_rad.id}
        )
        cls.modell_x = cls.env["product.product"].create(
            {"name": "Test Modell X", "type": "consu", "categ_id": cls.kat_unter.id}
        )
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.aussenlager = cls.env["stock.location"].create(
            {"name": "Test Außenlager", "usage": "internal"}
        )

    def _rad_einlagern(self, name, ort=None, ref=False):
        lot = self.env["stock.lot"].create(
            {"name": name, "product_id": self.modell_x.id, "ref": ref}
        )
        self.env["stock.quant"]._update_available_quantity(
            self.modell_x, ort or self.warehouse.lot_stock_id, 1, lot_id=lot
        )
        return lot

    def _auftrag(self):
        return self.env["sale.order"].create(
            {
                "partner_id": self.kunde.id,
                "order_line": [
                    (0, 0, {"product_id": self.modell_x.id, "product_uom_qty": 1})
                ],
            }
        )

    def test_fahrradkategorie_stellt_artikel_ein(self):
        """Artikel in einer Fahrrad-(Unter)Kategorie: Bestand, Seriennr., EBH-."""
        tmpl = self.modell_x.product_tmpl_id
        self.assertTrue(tmpl.is_storable)
        self.assertEqual(tmpl.tracking, "serial")
        self.assertEqual(tmpl.lot_sequence_id, self.nummernkreis)
        zubehoer = self.env["product.product"].create(
            {"name": "Test Klingel", "type": "consu"}
        )
        self.assertNotEqual(zubehoer.tracking, "serial")
        zubehoer.categ_id = self.kat_rad
        self.assertEqual(zubehoer.tracking, "serial")

    def test_angebot_ohne_nummer_aufbau_und_lieferung(self):
        """Happy Path: Auftrag ohne Nummer, Aufbau wählt Rad, Lieferung nimmt es."""
        lot_a = self._rad_einlagern("EBH-T001")
        self._rad_einlagern("EBH-T002")
        auftrag = self._auftrag()
        zeile = auftrag.order_line
        self.assertTrue(zeile.ebh_ist_fahrrad)
        auftrag.action_confirm()  # geht ohne Nummer
        # Aufbau: Rad wählen, Rahmennummer eintragen
        zeile.ebh_lot_id = lot_a
        zeile.ebh_rahmennummer = "WTU 4711 X"
        self.assertEqual(lot_a.ref, "WTU 4711 X")
        self.assertTrue(lot_a.ebh_aufgebaut)
        picking = auftrag.picking_ids
        picking.action_assign()
        self.assertEqual(picking.move_line_ids.lot_id, lot_a)
        picking.move_ids.picked = True
        picking._action_done()
        rad = self.env["ebh.fahrrad"].search([("lot_id", "=", lot_a.id)])
        self.assertEqual(rad.partner_id, self.kunde)
        self.assertEqual(rad.rahmennummer, "WTU 4711 X")
        self.assertEqual(rad.ebh_nummer, "EBH-T001")
        # Rahmennummer später korrigiert -> Rad-Akte zieht mit
        lot_a.ebh_rahmennummer_setzen("WTU 4711 Y")
        self.assertEqual(rad.rahmennummer, "WTU 4711 Y")

    def test_rad_im_aussenlager_erst_umlagern(self):
        lot = self._rad_einlagern("EBH-T003", ort=self.aussenlager)
        auftrag = self._auftrag()
        auftrag.order_line.ebh_lot_id = lot
        auftrag.action_confirm()
        with self.assertRaises(UserError):
            auftrag.picking_ids.button_validate()

    def test_rad_nur_einmal_und_menge_eins(self):
        lot = self._rad_einlagern("EBH-T004")
        erster = self._auftrag()
        erster.order_line.ebh_lot_id = lot
        zweiter = self._auftrag()
        with self.assertRaises(ValidationError):
            zweiter.order_line.ebh_lot_id = lot
        with self.assertRaises(ValidationError):
            erster.order_line.product_uom_qty = 2

    def test_rahmennummer_doppelt_verboten(self):
        self._rad_einlagern("EBH-T005", ref="WTU-555")
        lot = self._rad_einlagern("EBH-T006")
        with self.assertRaises(ValidationError):
            lot.ebh_rahmennummer_setzen("wtu 555")

    def test_bestandsliste(self):
        aufgebaut = self._rad_einlagern("EBH-T007", ref="RN-7")
        offen = self._rad_einlagern("EBH-T008")
        action = self.env.ref("ebh_fahrrad.ebh_raeder_bestand_action")
        lots = self.env["stock.lot"].search(safe_eval(action.domain))
        self.assertIn(aufgebaut, lots)
        self.assertIn(offen, lots)
        self.assertFalse(offen.ebh_aufgebaut)
        self.assertTrue(aufgebaut.ebh_aufgebaut)

    def test_wareneingang_vergibt_ebh_nummern(self):
        """Einbuchen ohne Seriennummern: Odoo vergibt EBH-Nummern selbst."""
        lieferant = self.env["res.partner"].create({"name": "Test Lieferant Räder"})
        eingang = self.env["stock.picking"].create(
            {
                "picking_type_id": self.warehouse.in_type_id.id,
                "partner_id": lieferant.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.modell_x.id,
                            "product_uom_qty": 3,
                            "location_id": self.ref("stock.stock_location_suppliers"),
                            "location_dest_id": self.warehouse.lot_stock_id.id,
                        },
                    )
                ],
            }
        )
        eingang.action_confirm()
        # eine Nummer von Hand eingetragen, der Rest bleibt leer
        eingang.move_line_ids[0].lot_name = "EBH-HAND"
        eingang.button_validate()
        self.assertEqual(eingang.state, "done")
        lots = eingang.move_line_ids.lot_id
        self.assertEqual(len(lots), 3)
        self.assertIn("EBH-HAND", lots.mapped("name"))
        automatisch = lots.filtered(lambda x: x.name != "EBH-HAND")
        self.assertTrue(all(n.startswith("EBH-") for n in automatisch.mapped("name")))
        self.assertFalse(any(lots.mapped("ebh_aufgebaut")))
        nachricht = eingang.message_ids.filtered(
            lambda m: "EBH-Nummern vergeben" in (m.body or "")
        )
        self.assertTrue(nachricht)
        self.assertNotIn("EBH-HAND", nachricht.body)

    def test_kunde_mit_raedern_anlegen_und_kein_schnellanlegen(self):
        """Kunde samt Fahrrädern in einem Rutsch; im Auftrag kein Schnellanlegen."""
        from lxml import etree

        kunde = self.env["res.partner"].create(
            {
                "name": "Test Kunde mit Rädern",
                "ebh_fahrrad_ids": [
                    (0, 0, {"bezeichnung": "Stadtrad blau", "rahmennummer": "RN-K1"}),
                    (0, 0, {"bezeichnung": "eBike grau", "rahmennummer": "RN-K2"}),
                ],
            }
        )
        self.assertEqual(len(kunde.ebh_fahrrad_ids), 2)
        self.assertEqual(kunde.ebh_fahrrad_ids.partner_id, kunde)
        arch = etree.fromstring(
            self.env["sale.order"].get_view(view_type="form")["arch"]
        )
        feld = arch.xpath("//sheet//field[@name='partner_id']")[0]
        self.assertIn("no_quick_create", feld.get("options", ""))
        partner_arch = self.env["res.partner"].get_view(view_type="form")["arch"]
        self.assertIn("ebh_fahrrad_ids", partner_arch)

    def test_neues_rad_auf_der_kundenseite(self):
        marke = self.env["ebh.fahrrad.marke"].create({"name": "Test Marke Neu"})
        kunde = self.env["res.partner"].create(
            {
                "name": "Test Kunde Neues Rad",
                "ebh_neu_marke_id": marke.id,
                "ebh_neu_rahmennummer": "RN-NEU-1",
                "ebh_neu_farbe": "blau",
            }
        )
        self.assertEqual(len(kunde.ebh_fahrrad_ids), 1)
        self.assertEqual(kunde.ebh_fahrrad_ids.marke_id, marke)
        self.assertEqual(kunde.ebh_fahrrad_ids.rahmennummer, "RN-NEU-1")
        kunde.invalidate_recordset()
        self.assertFalse(kunde.ebh_neu_rahmennummer, "Formular ist danach wieder leer")
        kunde.write({"ebh_neu_bezeichnung": "Zweitrad"})
        self.assertEqual(len(kunde.ebh_fahrrad_ids), 2)
        kunde.write({"name": "Test Kunde Neues Rad 2"})
        self.assertEqual(len(kunde.ebh_fahrrad_ids), 2, "ohne Eingabe kein Rad")
