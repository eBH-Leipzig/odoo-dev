# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
"""Kundenkommunikation: Texte, Testmodus und Mail-Umleitung.

Solange der Systemparameter ``ebh.kommunikation_live`` nicht ``1`` ist (DEV),
gehen keine Nachrichten an Kunden: Mails werden an ``ebh.mail_umleitung``
(Standard leipzig@ebike-haus.de) umgeleitet und im Betreff als „[DEV-Test]“
markiert, SMS werden nur im Verlauf vermerkt. Auf PROD setzt das
Einrichtungs-Skript ``ebh.kommunikation_live = 1``.
"""

import imaplib
import logging
import time

from odoo import api, models

_logger = logging.getLogger(__name__)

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
        "Bei Fragen erreichen Sie uns unter {telefon}."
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
            # Odoo zeigt sonst alle Empfänger im An-Feld (X-Msg-To-Add)
            if isinstance(mail.get("headers"), dict):
                mail["headers"] = {
                    k: v
                    for k, v in mail["headers"].items()
                    if k.lower() != "x-msg-to-add"
                }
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


class IrMailServer(models.Model):
    _inherit = "ir.mail_server"

    def send_email(self, message, mail_server_id=None, *args, **kwargs):
        """Nach dem Versand eine Kopie in den Gesendet-Ordner des Postfachs legen
        (IMAP, gleicher Zugang wie der Postausgang), damit Odoo-Mails in
        Thunderbird unter „Gesendet“ stehen. Nur wenn live (nicht auf DEV)."""
        message_id = super().send_email(message, mail_server_id, *args, **kwargs)
        try:
            self._ebh_gesendet_kopie(message, mail_server_id)
        except Exception as fehler:  # Kopie darf den Versand nie stören
            _logger.warning("Gesendet-Kopie nicht abgelegt: %s", fehler)
        return message_id

    def _ebh_gesendet_kopie(self, message, mail_server_id):
        if not self.env["ebh.kommunikation"].ebh_ist_live():
            return False
        param = self.env["ir.config_parameter"].sudo()
        if (param.get_str("ebh.gesendet_kopie") or "1") != "1":
            return False
        server = (
            self.sudo().browse(mail_server_id)
            if mail_server_id
            else self.sudo().search([], order="sequence", limit=1)
        )
        if not server or not server.smtp_user or not server.smtp_pass:
            return False
        host = param.get_str("ebh.gesendet_imap_host") or server.smtp_host.replace(
            "smtp.", "imap.", 1
        )
        ordner = param.get_str("ebh.gesendet_ordner") or "Sent Items"
        with imaplib.IMAP4_SSL(host, 993, timeout=20) as imap:
            imap.login(server.smtp_user, server.smtp_pass)
            imap.append(
                '"%s"' % ordner,
                "\\Seen",
                imaplib.Time2Internaldate(time.time()),
                message.as_bytes(),
            )
        return True


class SaleOrderBetreff(models.Model):
    _inherit = "sale.order"

    def message_post(self, **kwargs):
        kwargs = _betreff_mit_nummer(self, kwargs)
        return super().message_post(**kwargs)


class AccountMoveBetreff(models.Model):
    _inherit = "account.move"

    def message_post(self, **kwargs):
        kwargs = _betreff_mit_nummer(self, kwargs)
        return super().message_post(**kwargs)


def _betreff_mit_nummer(datensatz, kwargs):
    """Auftrags-/Rechnungsnummer an einen selbst gesetzten Betreff anhängen, damit
    Antworten in Thunderbird dem Vorgang zugeordnet werden können."""
    betreff = kwargs.get("subject")
    # nur ausgehende Nachrichten von uns, nicht eingehende/zugeordnete Mails
    if kwargs.get("message_type", "notification") not in ("comment", "notification"):
        return kwargs
    if betreff and len(datensatz) == 1 and datensatz.name and datensatz.name != "/":
        if datensatz.name not in str(betreff):
            kwargs = dict(kwargs, subject="%s (%s)" % (betreff, datensatz.name))
    return kwargs
