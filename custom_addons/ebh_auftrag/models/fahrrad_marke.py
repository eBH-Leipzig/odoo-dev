# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields, models


class EbhFahrradMarke(models.Model):
    _inherit = "ebh.fahrrad.marke"

    hersteller_id = fields.Many2one(
        "res.partner",
        string="Hersteller (Garantie)",
        help="Wird bei Rädern dieser Marke als Rechnungsempfänger vorgeschlagen.",
    )
