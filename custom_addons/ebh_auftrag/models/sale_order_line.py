# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    ebh_rechnungsempfaenger_id = fields.Many2one(
        "res.partner",
        string="Rechnungsempfänger",
        compute="_compute_ebh_rechnungsempfaenger_id",
        store=True,
        readonly=False,
        precompute=True,
        index=True,
        help="Wer diese Position bezahlt. Vorgabe ist der Kunde.",
    )

    @api.depends("order_id.partner_invoice_id")
    def _compute_ebh_rechnungsempfaenger_id(self):
        for zeile in self:
            if not zeile.ebh_rechnungsempfaenger_id:
                zeile.ebh_rechnungsempfaenger_id = zeile.order_id.partner_invoice_id
