# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
"""Kundenkommunikation: Texte, Testmodus und Mail-Umleitung.

Solange der Systemparameter ``ebh.kommunikation_live`` nicht ``1`` ist (DEV),
gehen keine Nachrichten an Kunden: Mails werden an ``ebh.mail_umleitung``
(Standard leipzig@ebike-haus.de) umgeleitet und im Betreff als „[DEV-Test]“
markiert, SMS werden nur im Verlauf vermerkt. Auf PROD setzt das
Einrichtungs-Skript ``ebh.kommunikation_live = 1``.
"""

from odoo import api, models

# Odoo-Standardlayouts → eBH-Layouts (views/mail_layout.xml)
EBH_LAYOUTS = {
    "mail.mail_notification_layout": "ebh_auftrag.mail_layout_standard",
    "mail.mail_notification_layout_with_responsible_signature": (
        "ebh_auftrag.mail_layout_verantwortlich"
    ),
    "mail.mail_notification_light": "ebh_auftrag.mail_layout_light",
}

UMLEITUNG_STANDARD = "leipzig@ebike-haus.de"

TEXT_STANDARD = {
    # SMS: unter 160 Zeichen bleiben und nur GSM-Zeichen (kein „–“), sonst 2 SMS
    "fertig_sms": (
        "Hallo {anrede}, Ihr Fahrrad ist fertig und kann abgeholt werden. "
        "Infos: {website}, Tel. {telefon}. eBike-Haus Leipzig"
    ),
    "fertig_mail": (
        "Hallo {anrede},\n\n"
        "Ihr Fahrrad ist fertig und kann bei uns abgeholt werden.\n\n"
        "Auftragsnummer: {auftrag}\n\n"
        "Unsere aktuellen Öffnungszeiten finden Sie auf {website}.\n"
        "Bei Fragen erreichen Sie uns unter {telefon}.\n\n"
        "Viele Grüße\nIhr Team vom eBike-Haus Leipzig"
    ),
    "fertig_whatsapp": (
        "Hallo {anrede}, Ihr Fahrrad ist fertig und kann abgeholt werden "
        "(Auftrag {auftrag}). Öffnungszeiten: {website}. "
        "Viele Grüße, eBike-Haus Leipzig"
    ),
}


class EbhKommunikation(models.AbstractModel):
    _name = "ebh.kommunikation"
    _description = "eBH Kundenkommunikation (Texte, Testmodus)"

    @api.model
    def ebh_ist_live(self):
        param = self.env["ir.config_parameter"].sudo()
        return (param.get_str("ebh.kommunikation_live") or "") == "1"

    @api.model
    def ebh_umleitung(self):
        param = self.env["ir.config_parameter"].sudo()
        return param.get_str("ebh.mail_umleitung") or UMLEITUNG_STANDARD

    @api.model
    def ebh_text(self, schluessel, werte):
        """Text aus Systemparameter ``ebh.text.<schluessel>`` (in der Datenbank
        anpassbar) oder Standardtext, Platzhalter {anrede}, {auftrag}, {fahrrad},
        {telefon}, {website}."""
        param = self.env["ir.config_parameter"].sudo()
        vorlage = param.get_str("ebh.text.%s" % schluessel) or TEXT_STANDARD[schluessel]
        try:
            return vorlage.format(**werte)
        except (KeyError, IndexError, ValueError):
            return TEXT_STANDARD[schluessel].format(**werte)


class MailMail(models.Model):
    _inherit = "mail.mail"

    def _prepare_outgoing_list(self, mail_server=False, doc_to_followers=None):
        liste = super()._prepare_outgoing_list(
            mail_server=mail_server, doc_to_followers=doc_to_followers
        )
        komm = self.env["ebh.kommunikation"]
        if komm.ebh_ist_live():
            return liste
        ziel = komm.ebh_umleitung()
        for mail in liste:
            original = ", ".join(mail.get("email_to") or []) or "-"
            mail["email_to"] = [ziel]
            mail["email_to_normalized"] = [ziel.lower()]
            mail["email_to_raw"] = ziel
            mail["email_cc"] = []
            mail["subject"] = "[DEV-Test an %s] %s" % (
                original,
                mail.get("subject") or "",
            )
        return liste


class MailThread(models.AbstractModel):
    _inherit = "mail.thread"

    def _notify_by_email_render_layout(
        self, message, recipients_group, render_values=None
    ):
        """Odoo-Standardlayouts durch das eBH-Layout ersetzen (ohne „Powered by
        Odoo“); eigene Layouts anderer Module bleiben unberührt."""
        ersatz = EBH_LAYOUTS.get(
            message.email_layout_xmlid or "mail.mail_notification_layout"
        )
        if not ersatz or not self.env.ref(ersatz, raise_if_not_found=False):
            return super()._notify_by_email_render_layout(
                message, recipients_group, render_values=render_values
            )
        render_values = dict(render_values or {})
        if "subtitles" in render_values:
            render_values["subtitles"] = [
                str(sub) for sub in render_values["subtitles"]
            ]
        render_values = {**render_values, **recipients_group}
        mail_body = self.env["ir.qweb"]._render(
            ersatz,
            render_values,
            minimal_qcontext=True,
            raise_if_not_found=False,
            lang=render_values.get("lang", self.env.lang),
        )
        if not mail_body:
            return super()._notify_by_email_render_layout(
                message, recipients_group, render_values=render_values
            )
        return self.env["mail.render.mixin"]._replace_local_links(
            mail_body, self.get_base_url()
        )
