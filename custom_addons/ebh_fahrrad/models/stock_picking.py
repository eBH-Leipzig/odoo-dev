# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def action_assign(self):
        res = super().action_assign()
        self._ebh_raeder_aus_auftrag()
        return res

    def button_validate(self):
        self._ebh_raeder_aus_auftrag()
        return super().button_validate()

    def _ebh_raeder_aus_auftrag(self):
        """Im Auftrag gewähltes Rad (EBH-Nr.) in die Lieferung übernehmen.

        Dann muss niemand in der Lieferung unter „Details“ suchen. Steht das Rad
        noch im Außenlager, kommt ein Hinweis statt einer falschen Buchung.
        """
        for move in self.move_ids:
            lot = move.sale_line_id.ebh_lot_id
            if not lot or move.state in ("done", "cancel"):
                continue
            if move.move_line_ids.lot_id == lot:
                continue
            quant = self.env["stock.quant"].search(
                [
                    ("lot_id", "=", lot.id),
                    ("quantity", ">", 0),
                    ("location_id.usage", "=", "internal"),
                ],
                limit=1,
            )
            if not quant or not quant.location_id._child_of(move.location_id):
                raise UserError(
                    _(
                        "%(nr)s steht nicht in %(lager)s (sondern: %(ort)s). "
                        "Bitte erst umlagern.",
                        nr=lot.name,
                        lager=move.location_id.display_name,
                        ort=quant.location_id.display_name or _("nicht im Bestand"),
                    )
                )
            move.move_line_ids.unlink()
            self.env["stock.move.line"].create(
                {
                    "move_id": move.id,
                    "picking_id": move.picking_id.id,
                    "product_id": move.product_id.id,
                    "uom_id": move.uom_id.id,
                    "lot_id": lot.id,
                    "quantity": 1,
                    "location_id": quant.location_id.id,
                    "location_dest_id": move.location_dest_id.id,
                }
            )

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
