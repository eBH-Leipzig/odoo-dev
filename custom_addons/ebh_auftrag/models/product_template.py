# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields, models

from .werkstattplan import GROESSEN


class ProductTemplate(models.Model):
    _inherit = "product.template"

    ebh_werkstatt_groesse = fields.Selection(
        GROESSEN,
        string="Werkstatt-Größe",
        help="Wie groß ein Werkstattauftrag mit diesem Arbeitswert ist "
        "(klein z. B. Schlauchwechsel, groß z. B. Inspektion, Fehleranalyse).",
    )
