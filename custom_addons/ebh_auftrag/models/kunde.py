# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
"""Kunden und Lieferanten: schlankes Formular, Werbung mit Protokoll."""

from odoo import _, api, fields, models

WERBE_KANAELE = ("mail", "whatsapp", "brief")


class ResPartner(models.Model):
    _inherit = "res.partner"

    # Kontaktart statt „Ist Firma“: welche Rolle hat der Kontakt für uns?
    ebh_kontaktart = fields.Selection(
        [
            ("kunde", "Kunde"),
            ("partner", "Partner & Lieferant"),
            ("sonstige", "Sonstige"),
        ],
        string="Kontaktart",
        default="kunde",
        required=True,
        index=True,
        tracking=True,
        help="Kunde: kauft oder lässt reparieren (Privat oder Firma). "
        "Partner & Lieferant: Hersteller, Versicherungen, Leasinggesellschaften, "
        "Großhändler. Sonstige: Dienstleister, Tourismus, IT …",
    )
    ebh_mobil = fields.Char(string="Mobil", tracking=True)
    ebh_kundengruppe = fields.Selection(
        [
            ("privat", "Privat"),
            ("geschaeft", "Geschäft"),
            ("igl", "Innergemeinschaftl. Lieferung (§13b)"),
        ],
        string="Kundengruppe",
        default="privat",
        tracking=True,
        help="Geschäft: Firma. Innergemeinschaftlich: Firma im EU-Ausland mit "
        "USt-IdNr., Rechnung ohne deutsche Umsatzsteuer.",
    )

    # Werbung
    ebh_keine_werbung = fields.Boolean(
        string="Keine Werbung",
        tracking=True,
        help="Sperre: Dieser Kontakt bekommt keine Werbung, egal welche "
        "Einwilligung vorliegt.",
    )
    ebh_keine_werbung_grund = fields.Selection(
        [("kunde", "Widerspruch des Kunden"), ("intern", "Interne Entscheidung")],
        string="Grund der Sperre",
        tracking=True,
    )
    ebh_werbung_mail = fields.Boolean(string="Werbung per Mail", tracking=True)
    ebh_werbung_whatsapp = fields.Boolean(string="Werbung per WhatsApp", tracking=True)
    ebh_werbung_brief = fields.Boolean(string="Werbung per Brief", tracking=True)
    ebh_werbung_mail_am = fields.Date(string="Mail erlaubt seit", tracking=True)
    ebh_werbung_whatsapp_am = fields.Date(string="WhatsApp erlaubt seit", tracking=True)
    ebh_werbung_brief_am = fields.Date(string="Brief erlaubt seit", tracking=True)
    ebh_werbung_quelle = fields.Selection(
        [
            ("laden", "Im Laden (mündlich/Unterschrift)"),
            ("telefon", "Telefon"),
            ("formular", "Formular / Onlinebuchung"),
            ("webshop", "Webshop"),
            ("mail", "Per Mail"),
            ("whatsapp", "Per WhatsApp"),
        ],
        string="Einwilligung erhalten",
        tracking=True,
        help="Wie die (letzte) Einwilligung kam. Wer und wann steht im Verlauf.",
    )

    ebh_fremd_auftrag_ids = fields.Many2many(
        "sale.order",
        string="Abgerechnet für Kunden",
        compute="_compute_ebh_fremd_auftrag_ids",
        help="Aufträge anderer Kunden, die (ganz oder teilweise) an diesen "
        "Partner abgerechnet werden, z. B. bei JobRad.",
    )

    def _compute_ebh_fremd_auftrag_ids(self):
        for p in self:
            if not p.id:
                p.ebh_fremd_auftrag_ids = False
                continue
            p.ebh_fremd_auftrag_ids = self.env["sale.order"].search(
                [
                    ("partner_id", "!=", p.id),
                    "|",
                    ("partner_invoice_id", "=", p.id),
                    ("order_line.ebh_rechnungsempfaenger_id", "=", p.id),
                ],
                order="date_order desc",
                limit=200,
            )

    # ---------------------------------------------------------- Kundengruppe
    @api.onchange("ebh_kundengruppe")
    def _onchange_ebh_kundengruppe(self):
        self._ebh_kundengruppe_anwenden()

    def _ebh_kundengruppe_anwenden(self):
        eu = self.env["account.fiscal.position"].search(
            [
                ("company_id", "in", (self.env.company.id, False)),
                ("vat_required", "=", True),
            ],
            limit=1,
        )
        for p in self:
            if p.ebh_kundengruppe == "igl" and eu:
                p.property_account_position_id = eu
            elif p.property_account_position_id == eu and eu:
                p.property_account_position_id = False

    # ---------------------------------------------------------------- Werbung
    @api.model_create_multi
    def create(self, vals_list):
        nummern = (
            self.env["ir.sequence"]
            .sudo()
            .search([("code", "=", "ebh.partner")], limit=1)
        )
        for vals in vals_list:
            self._ebh_werbung_datum(vals)
            # Partnernummer für neue Firmen/Personen (nicht für Ansprechpartner)
            if nummern and not vals.get("ref") and not vals.get("parent_id"):
                vals["ref"] = nummern.next_by_id()
        partner = super().create(vals_list)
        if any("ebh_kundengruppe" in v for v in vals_list):
            partner._ebh_kundengruppe_anwenden()
        return partner

    def write(self, vals):
        self._ebh_werbung_datum(vals)
        res = super().write(vals)
        if "ebh_kundengruppe" in vals:
            self._ebh_kundengruppe_anwenden()
        return res

    @api.model
    def _ebh_werbung_datum(self, vals):
        """Einwilligung erteilt → Datum setzen; entzogen → Datum leeren."""
        heute = fields.Date.context_today(self)
        for kanal in WERBE_KANAELE:
            feld = f"ebh_werbung_{kanal}"
            if feld in vals and f"{feld}_am" not in vals:
                vals[f"{feld}_am"] = heute if vals[feld] else False

    def ebh_werbung_erlaubt(self, kanal):
        """Darf dieser Kontakt Werbung über ``kanal`` (mail/whatsapp/brief) bekommen?

        Öffentlich für Marketing und ClaudIA (JSON-RPC). Die Sperre „Keine
        Werbung“ schlägt jede Einwilligung.
        """
        self.ensure_one()
        if kanal not in WERBE_KANAELE:
            raise ValueError(_("Unbekannter Werbekanal: %s", kanal))
        return not self.ebh_keine_werbung and bool(self[f"ebh_werbung_{kanal}"])

    @api.model
    def _phone_get_number_fields(self):
        """SMS gehen zuerst an „Mobil“, dann an das Telefonfeld."""
        return ["ebh_mobil"] + [
            f for f in super()._phone_get_number_fields() if f != "ebh_mobil"
        ]


class EbhFahrrad(models.Model):
    _inherit = "ebh.fahrrad"

    def ebh_auftrag_anlegen(self):
        """Neuen Auftrag für den Kunden mit diesem Rad öffnen (Knopf beim Kunden)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "views": [[False, "form"]],
            "target": "current",
            "context": {
                "default_partner_id": self.partner_id.id,
                "default_ebh_fahrrad_id": self.id,
                "default_ebh_ist_werkstatt": True,
            },
        }
