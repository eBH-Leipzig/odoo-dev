# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class SaleOrderLine(models.Model):
    """Welches Rad aus dem Lager der Kunde bekommt.

    Angebot und Auftrag kommen ohne Nummer aus (nur das Modell). Beim Aufbau
    wählt der Mechaniker das Rad (EBH-Nummer) und trägt die Rahmennummer ein;
    die Auslieferung nimmt dann genau dieses Rad.
    """

    _inherit = "sale.order.line"

    ebh_ist_fahrrad = fields.Boolean(compute="_compute_ebh_ist_fahrrad")
    ebh_lot_id = fields.Many2one(
        "stock.lot",
        string="Rad (EBH-Nr.)",
        copy=False,
        index="btree_not_null",
        domain="[('product_id', '=', product_id), ('product_qty', '>', 0)]",
        help="Das Rad aus dem Lager, das der Kunde bekommt. Kann bis zur "
        "Auslieferung oder Kasse leer bleiben.",
    )
    ebh_rahmennummer = fields.Char(
        string="Rahmennummer",
        compute="_compute_ebh_rahmennummer",
        inverse="_inverse_ebh_rahmennummer",
        help="Wird beim gewählten Rad gespeichert (Aufbau).",
    )

    @api.depends("product_id.categ_id")
    def _compute_ebh_ist_fahrrad(self):
        for zeile in self:
            kategorie = zeile.product_id.categ_id
            zeile.ebh_ist_fahrrad = (
                bool(kategorie)
                and zeile.product_id.tracking == "serial"
                and kategorie.ebh_ist_fahrrad()
            )

    @api.depends("ebh_lot_id.ref")
    def _compute_ebh_rahmennummer(self):
        for zeile in self:
            zeile.ebh_rahmennummer = zeile.ebh_lot_id.ref

    def _inverse_ebh_rahmennummer(self):
        for zeile in self:
            if zeile.ebh_lot_id and zeile.ebh_rahmennummer != zeile.ebh_lot_id.ref:
                zeile.ebh_lot_id.ebh_rahmennummer_setzen(zeile.ebh_rahmennummer)

    @api.onchange("product_id")
    def _onchange_product_id_ebh_lot(self):
        if self.ebh_lot_id and self.ebh_lot_id.product_id != self.product_id:
            self.ebh_lot_id = False

    @api.constrains("ebh_lot_id", "product_id", "product_uom_qty")
    def _check_ebh_lot(self):
        for zeile in self.filtered("ebh_lot_id"):
            if zeile.ebh_lot_id.product_id != zeile.product_id:
                raise ValidationError(
                    _(
                        "%(nr)s ist kein %(artikel)s.",
                        nr=zeile.ebh_lot_id.name,
                        artikel=zeile.product_id.display_name,
                    )
                )
            if zeile.product_uom_qty != 1:
                raise ValidationError(
                    _(
                        "Ein Rad (EBH-Nr.) gehört zu einer Position mit Menge 1. "
                        "Für mehrere Räder bitte je Rad eine Position."
                    )
                )
            andere = self.search(
                [
                    ("id", "!=", zeile.id),
                    ("ebh_lot_id", "=", zeile.ebh_lot_id.id),
                    ("state", "!=", "cancel"),
                    ("qty_delivered", "=", 0),
                ],
                limit=1,
            )
            if andere:
                raise ValidationError(
                    _(
                        "%(nr)s ist schon für Auftrag %(auftrag)s vorgesehen.",
                        nr=zeile.ebh_lot_id.name,
                        auftrag=andere.order_id.name,
                    )
                )
