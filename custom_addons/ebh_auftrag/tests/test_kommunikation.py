# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo.tests.common import TransactionCase, tagged

from ..wizard.fertig_melden import ist_handy


@tagged("post_install", "-at_install")
class TestFertigMelden(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.write(
            {"phone": "0341 97854310", "website": "https://ebike-haus.de"}
        )
        cls.kunde = cls.env["res.partner"].create(
            {
                "name": "Test Fertigkunde",
                "phone": "0171 1234567",
                "email": "kunde@example.com",
            }
        )
        cls.auftrag = cls.env["sale.order"].create(
            {"partner_id": cls.kunde.id, "ebh_ist_werkstatt": True}
        )
        cls.env["ir.config_parameter"].sudo().set_str("ebh.kommunikation_live", "")

    def test_handynummer_und_standardkanal(self):
        self.assertTrue(ist_handy("+49 171 1234567"))
        self.assertTrue(ist_handy("0157-12345678"))
        self.assertFalse(ist_handy("0341 97854310"))
        aktion = self.auftrag.ebh_fertig_melden_dialog()
        assistent = self.env["ebh.fertig.melden"].browse(aktion["res_id"])
        self.assertEqual(assistent.kanal, "sms", "Handynummer → SMS vorgewählt")
        self.assertIn(self.auftrag.name, self.auftrag._ebh_fertig_text("mail"))
        sms = self.auftrag._ebh_fertig_text("sms")
        self.assertLessEqual(len(sms), 160, sms)
        self.assertNotIn("–", sms, "nur GSM-Zeichen")
        festnetz = self.env["res.partner"].create(
            {"name": "Nur Festnetz", "phone": "0341 123456", "email": "f@example.com"}
        )
        self.assertEqual(
            self.env["ebh.fertig.melden"].ebh_standard_kanal(
                self.auftrag.copy({"partner_id": festnetz.id})
            ),
            "mail",
        )

    def test_sms_im_testmodus_nur_vermerkt(self):
        self.auftrag.ebh_fertig_melden("sms", "Ihr Rad ist fertig")
        self.assertEqual(self.auftrag.ebh_fertig_gemeldet, "sms")
        self.assertTrue(self.auftrag.ebh_fertig_gemeldet_am)
        notiz = self.auftrag.message_ids.filtered(
            lambda m: "DEV-Test" in (m.body or "")
        )
        self.assertTrue(notiz, "SMS nur als Notiz vermerkt")
        self.assertFalse(
            self.env["sms.sms"].search([("partner_id", "=", self.kunde.id)])
        )

    def test_mail_wird_auf_dev_umgeleitet(self):
        self.auftrag.ebh_fertig_melden("mail", "Ihr Rad ist fertig.\n\nViele Grüße")
        mail = self.env["mail.mail"].search(
            [("model", "=", "sale.order"), ("res_id", "=", self.auftrag.id)], limit=1
        )
        self.assertTrue(mail, "Mail erzeugt")
        self.assertNotIn("Powered by", mail.body_html, "eigenes Layout")
        self.assertIn("#f2b705", mail.body_html, "eBH-Rahmen")
        self.assertNotIn("-- <br", mail.body_html, "keine Benutzer-Signatur")
        ausgehend = mail._prepare_outgoing_list()
        self.assertTrue(ausgehend)
        for m in ausgehend:
            self.assertEqual(m["email_to"], ["leipzig@ebike-haus.de"])
            self.assertTrue(m["subject"].startswith("[DEV-Test an "))
            self.assertNotIn("X-Msg-To-Add", m["headers"], "Kunde nicht im An-Feld")
        # live: an den Kunden
        self.env["ir.config_parameter"].sudo().set_str("ebh.kommunikation_live", "1")
        for m in mail._prepare_outgoing_list():
            self.assertNotIn("leipzig@ebike-haus.de", m["email_to"])

    def test_standardmails_im_ebh_layout(self):
        """Auch „Nachricht senden“ (Odoo-Standardlayout) kommt im eBH-Rahmen."""
        self.auftrag.message_post(
            body="Kurze Rückfrage",
            partner_ids=self.kunde.ids,
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
        )
        mail = self.env["mail.mail"].search(
            [("model", "=", "sale.order"), ("res_id", "=", self.auftrag.id)], limit=1
        )
        self.assertIn("#f2b705", mail.body_html)
        self.assertNotIn("Powered by", mail.body_html)

    def test_whatsapp_als_aktion_fuer_claudia(self):
        ki = self.env["res.users"].create(
            {"name": "ClaudIA Test", "login": "ki@eBike-Haus.de"}
        )
        self.auftrag.ebh_fertig_melden("whatsapp", "Ihr Rad ist fertig")
        aktivitaet = self.auftrag.activity_ids
        self.assertEqual(aktivitaet.user_id, ki)
        self.assertIn("WhatsApp", aktivitaet.summary)
        self.assertIn("0171 1234567", str(aktivitaet.note))
