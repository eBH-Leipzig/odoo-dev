# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from email.message import EmailMessage
from unittest.mock import MagicMock, patch

from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestBelege(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.write(
            {
                "external_report_layout_id": cls.env.ref(
                    "ebh_auftrag.external_layout_ebh"
                ).id,
                "report_footer": "<p>GF<br/>S. Selle &amp; W. Schlicht</p>",
            }
        )
        cls.kunde = cls.env["res.partner"].create({"name": "Belegkunde"})
        steuer = cls.env["account.tax"].create(
            {
                "name": "USt 19 % test",
                "amount": 19,
                "type_tax_use": "sale",
                "price_include_override": "tax_included",
            }
        )
        cls.produkt = cls.env["product.product"].create(
            {
                "name": "Inspektion Beleg",
                "list_price": 119.0,
                "taxes_id": [(6, 0, steuer.ids)],
            }
        )
        cls.auftrag = cls.env["sale.order"].create(
            {
                "partner_id": cls.kunde.id,
                "ebh_ist_werkstatt": True,
                "ebh_km": 4312,
                "order_line": [
                    (0, 0, {"product_id": cls.produkt.id, "price_unit": 119.0})
                ],
            }
        )

    def _html(self, report, ids):
        return self.env["ir.actions.report"]._render_qweb_html(report, ids)[0].decode()

    def test_auftrag_brutto_ohne_steuerspalte(self):
        html = self._html("sale.report_saleorder", self.auftrag.ids)
        self.assertIn("Gesamtbetrag", html)
        self.assertIn("darin enthalten", html)
        self.assertNotIn('name="th_taxes"', html, "keine Steuerspalte")
        self.assertIn("4.312 km", html, "Fahrrad-Kasten mit Kilometerstand")
        self.assertIn("S. Selle", html, "Fußzeile aus Firmendaten")
        self.assertIn("o_ebh_absender", html)

    def test_rechnung_im_ebh_layout(self):
        self.auftrag.action_confirm()
        rechnung = self.auftrag._create_invoices()
        rechnung.action_post()
        html = self._html("account.report_invoice", rechnung.ids)
        self.assertIn("Gesamtbetrag", html)
        self.assertIn("darin enthalten", html)
        self.assertNotIn('name="th_taxes"', html)

    def test_betreff_mit_auftragsnummer(self):
        nachricht = self.auftrag.message_post(
            body="Hallo", subject="Frage zu Ihrem Rad"
        )
        self.assertEqual(
            nachricht.subject, "Frage zu Ihrem Rad (%s)" % self.auftrag.name
        )
        nachricht = self.auftrag.message_post(
            body="x", subject="Re: %s" % self.auftrag.name
        )
        self.assertEqual(
            nachricht.subject, "Re: %s" % self.auftrag.name, "nicht doppelt"
        )

    def test_gesendet_kopie_nur_live(self):
        server = self.env["ir.mail_server"].create(
            {
                "name": "Test",
                "smtp_host": "smtp.strato.de",
                "smtp_user": "leipzig@ebike-haus.de",
                "smtp_pass": "geheim",
                "smtp_port": 465,
                "smtp_encryption": "ssl",
            }
        )
        nachricht = EmailMessage()
        nachricht["Subject"] = "Test"
        param = self.env["ir.config_parameter"].sudo()
        imap = MagicMock()
        with patch("imaplib.IMAP4_SSL", return_value=imap) as imap_klasse:
            param.set_str("ebh.kommunikation_live", "")
            self.assertFalse(server._ebh_gesendet_kopie(nachricht, server.id))
            imap_klasse.assert_not_called()
            param.set_str("ebh.kommunikation_live", "1")
            self.assertTrue(server._ebh_gesendet_kopie(nachricht, server.id))
            imap_klasse.assert_called_with("imap.strato.de", 993, timeout=20)
            imap.__enter__.return_value.append.assert_called_once()
