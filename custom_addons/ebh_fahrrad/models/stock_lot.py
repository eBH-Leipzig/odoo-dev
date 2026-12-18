# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .fahrrad import rahmennummer_normalisieren


class StockLot(models.Model):
    """Seriennummer = EBH-Nummer (Aufkleber am Rad), Interne Referenz = Rahmennummer.

    Die EBH-Nummer entsteht beim Wareneingang, die Rahmennummer wird erst beim
    Aufbau eingetragen.
    """

    _inherit = "stock.lot"

    ebh_ist_fahrrad = fields.Boolean(
        compute="_compute_ebh_ist_fahrrad", search="_search_ebh_ist_fahrrad"
    )
    ebh_aufgebaut = fields.Boolean(
        string="Aufgebaut",
        compute="_compute_ebh_aufgebaut",
        store=True,
        help="Aufgebaut heißt: Die Rahmennummer ist eingetragen.",
    )

    @api.depends("product_id.categ_id")
    def _compute_ebh_ist_fahrrad(self):
        for lot in self:
            kategorie = lot.product_id.categ_id
            lot.ebh_ist_fahrrad = bool(kategorie) and kategorie.ebh_ist_fahrrad()

    def _search_ebh_ist_fahrrad(self, operator, value):
        if operator not in ("=", "!=") or not isinstance(value, bool):
            return NotImplemented
        markiert = self.env["product.category"].search([("ebh_fahrrad", "=", True)])
        kategorien = self.env["product.category"].search(
            [("id", "child_of", markiert.ids)]
        )
        positiv = (operator == "=") == value
        return [("product_id.categ_id", "in" if positiv else "not in", kategorien.ids)]

    @api.depends("ref")
    def _compute_ebh_aufgebaut(self):
        for lot in self:
            lot.ebh_aufgebaut = bool((lot.ref or "").strip())

    @api.constrains("ref", "product_id")
    def _check_ebh_rahmennummer_eindeutig(self):
        for lot in self.filtered(lambda x: x.ref and x.ebh_ist_fahrrad):
            vergleich = rahmennummer_normalisieren(lot.ref)
            andere = self.search(
                [
                    ("id", "!=", lot.id),
                    ("ref", "!=", False),
                    ("ebh_ist_fahrrad", "=", True),
                ]
            )
            doppelt = andere.filtered(
                lambda x, v=vergleich: rahmennummer_normalisieren(x.ref) == v
            )
            if doppelt:
                raise ValidationError(
                    _(
                        "Die Rahmennummer %(rn)s ist schon bei %(nr)s eingetragen.",
                        rn=lot.ref,
                        nr=doppelt[0].name,
                    )
                )

    def write(self, vals):
        res = super().write(vals)
        if "ref" in vals:
            akten = (
                self.env["ebh.fahrrad"]
                .sudo()
                .with_context(active_test=False)
                .search([("lot_id", "in", self.ids)])
            )
            for akte in akten:
                if akte.rahmennummer != akte.lot_id.ref:
                    akte.rahmennummer = akte.lot_id.ref
        return res

    def ebh_rahmennummer_setzen(self, rahmennummer):
        """Rahmennummer beim Aufbau eintragen (auch per JSON-RPC nutzbar)."""
        self.ensure_one()
        self.sudo().ref = (rahmennummer or "").strip() or False
        return True
