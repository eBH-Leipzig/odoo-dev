# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _action_done(self):
        res = super()._action_done()
        self._ebh_fahrraeder_anlegen()
        return res

    def _ebh_fahrraeder_anlegen(self):
        """Rad-Akte für jedes an einen Kunden gelieferte Fahrrad anlegen.

        Greift bei Lieferungen und Kassenverkäufen (beide erzeugen eine
        Lieferung an den Kundenlagerort). Ohne Kunde wird nichts angelegt.
        """
        fahrrad = self.env["ebh.fahrrad"].sudo()
        for picking in self:
            if not picking.partner_id or picking.location_dest_id.usage != "customer":
                continue
            for zeile in picking.move_line_ids:
                if not zeile.lot_id or not zeile.quantity:
                    continue
                if not zeile.product_id.categ_id.ebh_ist_fahrrad():
                    continue
                fahrrad.ebh_aus_seriennummer(zeile.lot_id, picking.partner_id, picking)
