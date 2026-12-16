# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    ebh_fahrrad_ids = fields.One2many("ebh.fahrrad", "partner_id", string="Fahrräder")
    ebh_fahrrad_count = fields.Integer(
        string="Anzahl Fahrräder", compute="_compute_ebh_fahrrad_count"
    )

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
