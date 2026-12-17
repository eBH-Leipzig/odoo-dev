# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields, models


class AccountMove(models.Model):
    """Angaben zum Rad und zum Fall auf der Rechnung (Stand bei Rechnungsstellung)."""

    _inherit = "account.move"

    ebh_fahrrad_id = fields.Many2one("ebh.fahrrad", string="Fahrrad", copy=False)
    ebh_rahmennummer = fields.Char(string="Rahmennummer", copy=False)
    ebh_fallnummer = fields.Char(string="Fall-/Schadennummer", copy=False)
    ebh_schadenart = fields.Selection(
        selection=lambda self: self.env["sale.order"]
        ._fields["ebh_schadenart"]
        .selection,
        string="Schadenart",
        copy=False,
    )
    ebh_leasing_vertrag = fields.Char(string="Leasingvertrag Nr.", copy=False)
    ebh_versicherung_nummer = fields.Char(string="Versicherungsnummer", copy=False)
    ebh_km = fields.Integer(string="Kilometerstand", copy=False)
