# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import api, fields, models

# Felder des Formulars „Neues Rad“ auf der Kundenseite → Feld am Fahrrad
NEUES_RAD = {
    "ebh_neu_marke_id": "marke_id",
    "ebh_neu_modell_id": "modell_id",
    "ebh_neu_bezeichnung": "bezeichnung",
    "ebh_neu_farbe": "farbe",
    "ebh_neu_rahmengroesse": "rahmengroesse",
    "ebh_neu_rahmennummer": "rahmennummer",
    "ebh_neu_zusatznummer": "zusatznummer",
    "ebh_neu_kaufdatum": "kaufdatum",
    "ebh_neu_leasing_partner_id": "leasing_partner_id",
    "ebh_neu_leasing_vertrag": "leasing_vertrag",
    "ebh_neu_versicherung_partner_id": "versicherung_partner_id",
    "ebh_neu_versicherung_nummer": "versicherung_nummer",
}


class ResPartner(models.Model):
    _inherit = "res.partner"

    ebh_fahrrad_ids = fields.One2many("ebh.fahrrad", "partner_id", string="Fahrräder")
    ebh_fahrrad_count = fields.Integer(
        string="Anzahl Fahrräder", compute="_compute_ebh_fahrrad_count"
    )

    # Formular „Neues Rad“ direkt auf der Kundenseite (nicht gespeichert; beim
    # Speichern des Kunden wird daraus ein Fahrrad)
    ebh_neu_marke_id = fields.Many2one(
        "ebh.fahrrad.marke",
        string="Marke",
        compute="_compute_ebh_neu",
        inverse="_inverse_ebh_neu",
    )
    ebh_neu_modell_id = fields.Many2one(
        "ebh.fahrrad.modell",
        string="Modell",
        compute="_compute_ebh_neu",
        inverse="_inverse_ebh_neu",
    )
    ebh_neu_bezeichnung = fields.Char(
        string="Bezeichnung", compute="_compute_ebh_neu", inverse="_inverse_ebh_neu"
    )
    ebh_neu_farbe = fields.Char(
        string="Farbe", compute="_compute_ebh_neu", inverse="_inverse_ebh_neu"
    )
    ebh_neu_rahmengroesse = fields.Char(
        string="Rahmengröße", compute="_compute_ebh_neu", inverse="_inverse_ebh_neu"
    )
    ebh_neu_rahmennummer = fields.Char(
        string="Rahmennummer", compute="_compute_ebh_neu", inverse="_inverse_ebh_neu"
    )
    ebh_neu_zusatznummer = fields.Char(
        string="Zusatznummer", compute="_compute_ebh_neu", inverse="_inverse_ebh_neu"
    )
    ebh_neu_kaufdatum = fields.Date(
        string="Kaufdatum", compute="_compute_ebh_neu", inverse="_inverse_ebh_neu"
    )
    ebh_neu_leasing_partner_id = fields.Many2one(
        "res.partner",
        string="Leasinggesellschaft",
        compute="_compute_ebh_neu",
        inverse="_inverse_ebh_neu",
        domain="[('is_company', '=', True), "
        "('category_id.name', '=', 'Leasinggesellschaft')]",
    )
    ebh_neu_leasing_vertrag = fields.Char(
        string="Leasingvertrag Nr.",
        compute="_compute_ebh_neu",
        inverse="_inverse_ebh_neu",
    )
    ebh_neu_versicherung_partner_id = fields.Many2one(
        "res.partner",
        string="Versicherung",
        compute="_compute_ebh_neu",
        inverse="_inverse_ebh_neu",
        domain="[('is_company', '=', True), ('category_id.name', '=', 'Versicherer')]",
    )
    ebh_neu_versicherung_nummer = fields.Char(
        string="Versicherungsnummer",
        compute="_compute_ebh_neu",
        inverse="_inverse_ebh_neu",
    )

    def _compute_ebh_neu(self):
        for partner in self:
            for feld in NEUES_RAD:
                partner[feld] = False

    def _inverse_ebh_neu(self):
        for partner in self:
            werte = {
                ziel: partner[feld] for feld, ziel in NEUES_RAD.items() if partner[feld]
            }
            if not werte:
                continue
            werte = {
                k: (v.id if isinstance(v, models.BaseModel) else v)
                for k, v in werte.items()
            }
            werte["partner_id"] = partner.id
            self.env["ebh.fahrrad"].create(werte)

    @api.onchange("ebh_neu_modell_id")
    def _onchange_ebh_neu_modell_id(self):
        if self.ebh_neu_modell_id and not self.ebh_neu_marke_id:
            self.ebh_neu_marke_id = self.ebh_neu_modell_id.marke_id

    def ebh_neues_rad_speichern(self):
        """Knopf „Rad hinzufügen“: das Formular speichert den Kunden, dabei
        entsteht das Rad (siehe _inverse_ebh_neu)."""
        return True

    def _compute_ebh_fahrrad_count(self):
        daten = self.env["ebh.fahrrad"]._read_group(
            [("partner_id", "in", self.ids)], ["partner_id"], ["__count"]
        )
        anzahl = {partner.id: count for partner, count in daten}
        for partner in self:
            partner.ebh_fahrrad_count = anzahl.get(partner.id, 0)

    def action_ebh_fahrraeder(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.display_name,
            "res_model": "ebh.fahrrad",
            "view_mode": "list,form",
            "domain": [("partner_id", "=", self.id)],
            "context": {"default_partner_id": self.id},
        }
