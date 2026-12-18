# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools.safe_eval import safe_eval


@tagged("post_install", "-at_install")
class TestKunde(TransactionCase):
    def test_kunde_und_lieferant(self):
        """Happy Path: als Kunde angelegt, später auch Lieferant → beide Listen."""
        kunde = (
            self.env["res.partner"]
            .with_context(default_customer_rank=1)
            .create({"name": "Test Kunde Rolle"})
        )
        self.assertTrue(kunde.ebh_ist_kunde)
        self.assertFalse(kunde.ebh_ist_lieferant)
        kunde.ebh_ist_lieferant = True
        self.assertEqual(kunde.supplier_rank, 1)
        lieferanten = self.env.ref("ebh_auftrag.ebh_lieferanten_action")
        kunden = self.env.ref("ebh_auftrag.ebh_kunden_action")
        self.assertIn(
            kunde, self.env["res.partner"].search(safe_eval(lieferanten.domain))
        )
        self.assertIn(kunde, self.env["res.partner"].search(safe_eval(kunden.domain)))
        self.assertIn(
            kunde, self.env["res.partner"].search([("ebh_ist_lieferant", "=", True)])
        )
        kunde.ebh_ist_kunde = False
        self.assertEqual(kunde.customer_rank, 0)

    def test_werbung_mit_protokoll_und_sperre(self):
        p = self.env["res.partner"].create({"name": "Test Werbung"})
        self.env.flush_all()
        self.env.cr.flush()
        self.assertFalse(p.ebh_werbung_erlaubt("mail"))
        p.write({"ebh_werbung_mail": True, "ebh_werbung_quelle": "laden"})
        self.env.flush_all()
        self.env.cr.flush()
        self.assertEqual(p.ebh_werbung_mail_am, fields.Date.context_today(p))
        self.assertTrue(p.ebh_werbung_erlaubt("mail"))
        self.assertFalse(p.ebh_werbung_erlaubt("whatsapp"))
        # Sperre schlägt jede Einwilligung
        p.write({"ebh_keine_werbung": True, "ebh_keine_werbung_grund": "intern"})
        self.assertFalse(p.ebh_werbung_erlaubt("mail"))
        # Entzug leert das Datum; Änderungen stehen im Verlauf
        p.write({"ebh_keine_werbung": False, "ebh_werbung_mail": False})
        self.assertFalse(p.ebh_werbung_mail_am)
        self.env.flush_all()
        self.env.cr.flush()
        p.invalidate_recordset()
        self.assertTrue(
            p.message_ids.filtered(lambda m: m.message_type == "tracking"),
            "Änderungen stehen im Verlauf",
        )
        with self.assertRaises(ValueError):
            p.ebh_werbung_erlaubt("fax")

    def test_kundengruppe_igl(self):
        """Edge Case: innergemeinschaftlich → Firma + EU-Steuerposition."""
        eu = self.env["account.fiscal.position"].create(
            {"name": "Test EU igL", "vat_required": True}
        )
        p = self.env["res.partner"].create(
            {"name": "Test Firma AT", "ebh_kundengruppe": "igl"}
        )
        self.assertTrue(p.is_company)
        self.assertEqual(p.property_account_position_id.vat_required, True)
        p.ebh_kundengruppe = "geschaeft"
        self.assertNotEqual(p.property_account_position_id, eu)
        self.assertTrue(p.is_company)

    def test_mobil_fuer_sms(self):
        p = self.env["res.partner"].create(
            {"name": "Test Mobil", "phone": "0341 123456", "ebh_mobil": "0171 7654321"}
        )
        self.assertEqual(p._phone_get_number_fields()[0], "ebh_mobil")
        auftrag = self.env["sale.order"].create({"partner_id": p.id})
        self.assertTrue(p.ebh_ist_kunde, "mit Auftrag ist man Kunde")
        self.assertEqual(
            self.env["ebh.fertig.melden"].ebh_standard_kanal(auftrag), "sms"
        )

    def test_auftrag_aus_rad_beim_kunden(self):
        kunde = self.env["res.partner"].create({"name": "Test Rad Auftrag"})
        rad = self.env["ebh.fahrrad"].create(
            {"partner_id": kunde.id, "rahmennummer": "RN-AUFTRAG-1"}
        )
        aktion = rad.ebh_auftrag_anlegen()
        auftrag = self.env["sale.order"].with_context(**aktion["context"]).create({})
        self.assertEqual(auftrag.partner_id, kunde)
        self.assertEqual(auftrag.ebh_fahrrad_id, rad)
        self.assertTrue(auftrag.ebh_ist_werkstatt)

    def test_jobrad_rechnung_mit_rad_und_endkunde(self):
        """Radverkauf über JobRad: Rad-Akte beim Kunden, Rechnung an JobRad mit
        Rahmennummer, bei JobRad unter „Abgerechnet für Kunden“ zu finden."""
        self.env["ir.sequence"].create(
            {"name": "Test Partnernr", "code": "ebh.partner", "number_next": 10000}
        )
        jobrad = self.env["res.partner"].create(
            {"name": "Test JobRad", "is_company": True}
        )
        kunde = self.env["res.partner"].create({"name": "Test Dienstradler"})
        self.assertTrue(kunde.ref, "neue Kontakte bekommen eine Partnernummer")
        kat = self.env["product.category"].create(
            {"name": "Test Räder JR", "ebh_fahrrad": True}
        )
        rad = self.env["product.product"].create(
            {
                "name": "Test Rad JR",
                "type": "consu",
                "categ_id": kat.id,
                "list_price": 3000,
            }
        )
        lager = (
            self.env["stock.warehouse"]
            .search([("company_id", "=", self.env.company.id)], limit=1)
            .lot_stock_id
        )
        lot = self.env["stock.lot"].create({"name": "EBH-JR1", "product_id": rad.id})
        self.env["stock.quant"]._update_available_quantity(rad, lager, 1, lot_id=lot)
        auftrag = self.env["sale.order"].create(
            {
                "partner_id": kunde.id,
                "partner_invoice_id": jobrad.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": rad.id,
                            "product_uom_qty": 1,
                            "ebh_lot_id": lot.id,
                        },
                    )
                ],
            }
        )
        auftrag.order_line.ebh_rahmennummer = "JR-RN-1"
        auftrag.action_confirm()
        lieferung = auftrag.picking_ids
        lieferung.action_assign()
        lieferung.move_ids.picked = True
        lieferung._action_done()
        rechnung = auftrag._create_invoices()
        self.assertEqual(rechnung.partner_id, jobrad)
        self.assertEqual(rechnung.partner_shipping_id, kunde)
        self.assertEqual(rechnung.ebh_rahmennummer, "JR-RN-1")
        self.assertEqual(rechnung.ebh_fahrrad_id.partner_id, kunde)
        self.assertIn(auftrag, jobrad.ebh_fremd_auftrag_ids)
        gefunden = self.env["account.move"].search(
            [
                (
                    "invoice_line_ids.sale_line_ids.order_id.partner_id",
                    "child_of",
                    kunde.id,
                )
            ]
        )
        self.assertIn(rechnung, gefunden)
