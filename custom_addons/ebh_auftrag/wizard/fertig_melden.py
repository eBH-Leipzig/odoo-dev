# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import re

from odoo import api, fields, models
from odoo.exceptions import UserError

KANAELE = [
    ("sms", "SMS"),
    ("mail", "Mail"),
    ("whatsapp", "WhatsApp (ClaudIA)"),
    ("keine", "Nicht jetzt"),
]
KI_LOGIN = "ki@ebike-haus.de"


def ist_handy(nummer):
    """Deutsche Handynummer (015x/016x/017x bzw. +49 15/16/17)?"""
    ziffern = re.sub(r"[^\d+]", "", nummer or "")
    ziffern = re.sub(r"^(\+|00)49", "0", ziffern)
    return bool(re.match(r"^01[567]\d{7,}$", ziffern))


def handy_von(partner):
    """Mobilnummer des Kunden: Feld „Mobil“, sonst eine Handynummer im Telefonfeld."""
    if partner.ebh_mobil:
        return partner.ebh_mobil
    return partner.phone if ist_handy(partner.phone) else False


class EbhFertigMelden(models.TransientModel):
    _name = "ebh.fertig.melden"
    _description = "Kunde informieren: Fahrrad abholbereit"

    auftrag_id = fields.Many2one("sale.order", required=True, ondelete="cascade")
    partner_id = fields.Many2one(related="auftrag_id.partner_id")
    telefon = fields.Char(compute="_compute_telefon")
    email = fields.Char(related="auftrag_id.partner_id.email", readonly=True)
    kanal = fields.Selection(KANAELE, required=True, default="sms")
    text = fields.Text(string="Nachricht")
    testmodus = fields.Boolean(compute="_compute_testmodus")

    def _compute_testmodus(self):
        live = self.env["ebh.kommunikation"].ebh_ist_live()
        for rec in self:
            rec.testmodus = not live

    @api.depends("auftrag_id.partner_id.ebh_mobil", "auftrag_id.partner_id.phone")
    def _compute_telefon(self):
        for rec in self:
            rec.telefon = (
                handy_von(rec.auftrag_id.partner_id) or rec.auftrag_id.partner_id.phone
            )

    @api.model
    def ebh_standard_kanal(self, auftrag):
        partner = auftrag.partner_id
        if handy_von(partner):
            return "sms"
        if partner.email:
            return "mail"
        return "whatsapp" if handy_von(partner) or partner.phone else "keine"

    @api.onchange("kanal")
    def _onchange_kanal(self):
        if self.auftrag_id and self.kanal != "keine":
            self.text = self.auftrag_id._ebh_fertig_text(self.kanal)

    def action_senden(self):
        self.ensure_one()
        self.auftrag_id.ebh_fertig_melden(self.kanal, self.text)
        return {"type": "ir.actions.act_window_close"}


class SaleOrder(models.Model):
    _inherit = "sale.order"

    ebh_fertig_gemeldet = fields.Selection(
        KANAELE, string="Fertig gemeldet per", copy=False, readonly=True
    )
    ebh_fertig_gemeldet_am = fields.Datetime(
        string="Fertig gemeldet am", copy=False, readonly=True
    )

    def _ebh_fertig_text(self, kanal):
        self.ensure_one()
        firma = self.company_id
        partner = self.partner_id
        anrede = partner.name or ""
        if not partner.is_company and partner.name:
            anrede = partner.name
        werte = {
            "anrede": anrede,
            "auftrag": self.name,
            "fahrrad": self.ebh_fahrrad_id.display_name or "-",
            "telefon": firma.phone or "",
            "website": (firma.website or "")
            .replace("https://", "")
            .replace("http://", ""),
        }
        return self.env["ebh.kommunikation"].ebh_text("fertig_%s" % kanal, werte)

    def ebh_fertig_melden_dialog(self):
        """Dialog „Kunde informieren?“ (wird beim Wechsel auf Abholbereit geöffnet)."""
        self.ensure_one()
        assistent = self.env["ebh.fertig.melden"]
        kanal = assistent.ebh_standard_kanal(self)
        neu = assistent.create(
            {
                "auftrag_id": self.id,
                "kanal": kanal,
                "text": self._ebh_fertig_text(kanal) if kanal != "keine" else "",
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": "Kunde informieren?",
            "res_model": "ebh.fertig.melden",
            "res_id": neu.id,
            "view_mode": "form",
            "views": [[False, "form"]],
            "target": "new",
        }

    def ebh_fertig_melden(self, kanal, text=None):
        """Kunden informieren, dass das Fahrrad abholbereit ist.

        :param kanal: ``sms``, ``mail``, ``whatsapp`` oder ``keine``
        :param text: Nachricht; leer = Standardtext
        """
        self.ensure_one()
        if kanal == "keine":
            return True
        text = (text or "").strip() or self._ebh_fertig_text(kanal)
        partner = self.partner_id
        komm = self.env["ebh.kommunikation"]
        if kanal == "sms":
            if not handy_von(partner):
                raise UserError("Der Kunde hat keine Mobilnummer.")
            if komm.ebh_ist_live():
                self._message_sms(text, partner_ids=partner.ids)
            else:
                self.message_post(
                    body="SMS (DEV-Test, nicht verschickt) an %s: %s"
                    % (handy_von(partner), text),
                    subtype_xmlid="mail.mt_note",
                )
        elif kanal == "mail":
            if not partner.email:
                raise UserError("Der Kunde hat keine Mailadresse.")
            self.message_post(
                body=self._ebh_text_als_html(text),
                subject="Ihr Fahrrad ist abholbereit (%s)" % self.name,
                partner_ids=partner.ids,
                subtype_xmlid="mail.mt_comment",
                message_type="comment",
                email_layout_xmlid="ebh_auftrag.mail_layout_kunde",
            )
        elif kanal == "whatsapp":
            ki = (
                self.env["res.users"]
                .sudo()
                .search([("login", "=ilike", KI_LOGIN)], limit=1)
            )
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                summary="WhatsApp: Fahrrad abholbereit",
                note=self._ebh_text_als_html(
                    "An: %s (%s)\n\n%s"
                    % (
                        partner.name,
                        handy_von(partner) or partner.phone or "keine Nummer",
                        text,
                    )
                ),
                user_id=(ki or self.env.user).id,
            )
        self.sudo().write(
            {
                "ebh_fertig_gemeldet": kanal,
                "ebh_fertig_gemeldet_am": fields.Datetime.now(),
            }
        )
        return True

    def _ebh_text_als_html(self, text):
        from markupsafe import Markup, escape

        absaetze = [
            escape(a).replace("\n", Markup("<br/>")) for a in text.split("\n\n")
        ]
        return Markup("").join(Markup("<p>%s</p>") % a for a in absaetze)
