# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class EbhFahrradModell(models.Model):
    """Fahrradmodell (z. B. VanMoof S3), unabhängig vom Verkaufssortiment.

    Ein Modell kann auf einen Verkaufsartikel zeigen, wenn wir es führen.
    Es muss aber nicht: Die meisten Werkstatt-Räder haben keinen Artikel.
    """

    _name = "ebh.fahrrad.modell"
    _description = "Fahrradmodell"
    _order = "marke_id, ist_platzhalter desc, name"
    _rec_names_search = ["name", "marke_id.name"]

    name = fields.Char(string="Modell", required=True)
    marke_id = fields.Many2one(
        "ebh.fahrrad.marke", string="Marke", required=True, ondelete="cascade"
    )
    ist_platzhalter = fields.Boolean(
        string="Platzhalter „unbekannt“",
        readonly=True,
        help="Für Räder dieser Marke, deren Modell nicht feststeht.",
    )
    active = fields.Boolean(default=True)
    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Verkaufsartikel",
        help="Nur wenn wir das Modell verkaufen. Beim Verkauf übernimmt die "
        "Rad-Akte darüber Marke und Modell.",
    )
    ersatzteil_ids = fields.Many2many("product.product", string="Passende Ersatzteile")
    notiz = fields.Html(string="Notizen, Diagnosen, Hinweise")
    fahrrad_count = fields.Integer(
        string="Anzahl Räder", compute="_compute_fahrrad_count"
    )

    @api.depends("name", "marke_id.name")
    def _compute_display_name(self):
        for modell in self:
            modell.display_name = " ".join(
                t for t in (modell.marke_id.name, modell.name) if t
            )

    def _compute_fahrrad_count(self):
        for modell in self:
            modell.fahrrad_count = self.env["ebh.fahrrad"].search_count(
                [("modell_id", "=", modell.id)]
            )

    @api.constrains("name", "marke_id")
    def _check_name_eindeutig(self):
        for modell in self:
            doppelt = self.with_context(active_test=False).search_count(
                [
                    ("id", "!=", modell.id),
                    ("marke_id", "=", modell.marke_id.id),
                    ("name", "=ilike", modell.name.strip()),
                ]
            )
            if doppelt:
                raise ValidationError(
                    _(
                        "Das Modell „%(modell)s“ gibt es bei %(marke)s schon.",
                        modell=modell.name.strip(),
                        marke=modell.marke_id.name,
                    )
                )
