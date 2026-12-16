# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

PLATZHALTER_NAME = "unbekannt"


class EbhFahrradMarke(models.Model):
    """Fahrradmarke als gepflegte Liste.

    Marken werden nur bewusst angelegt (Admins), nicht per Schnellanlage beim
    Tippen. Jede Marke bekommt automatisch ein Platzhalter-Modell „unbekannt“
    für Räder, deren Modell nicht feststeht.
    """

    _name = "ebh.fahrrad.marke"
    _description = "Fahrradmarke"
    _order = "name"

    name = fields.Char(string="Marke", required=True)
    active = fields.Boolean(default=True)
    modell_ids = fields.One2many("ebh.fahrrad.modell", "marke_id", string="Modelle")
    modell_count = fields.Integer(string="Anzahl Modelle", compute="_compute_counts")
    fahrrad_count = fields.Integer(string="Anzahl Räder", compute="_compute_counts")
    notiz = fields.Html(string="Notiz")

    def _compute_counts(self):
        for marke in self:
            marke.modell_count = len(marke.modell_ids)
            marke.fahrrad_count = self.env["ebh.fahrrad"].search_count(
                [("marke_id", "=", marke.id)]
            )

    @api.constrains("name")
    def _check_name_eindeutig(self):
        for marke in self:
            doppelt = self.with_context(active_test=False).search_count(
                [("id", "!=", marke.id), ("name", "=ilike", marke.name.strip())]
            )
            if doppelt:
                raise ValidationError(
                    _("Die Marke „%s“ gibt es schon.", marke.name.strip())
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name"):
                vals["name"] = vals["name"].strip()
        marken = super().create(vals_list)
        self.env["ebh.fahrrad.modell"].create(
            [
                {"name": PLATZHALTER_NAME, "marke_id": m.id, "ist_platzhalter": True}
                for m in marken
            ]
        )
        return marken

    def platzhalter_modell(self):
        """Das Modell „unbekannt“ dieser Marke (öffentlich, auch per API)."""
        self.ensure_one()
        return self.modell_ids.filtered("ist_platzhalter")[:1]
