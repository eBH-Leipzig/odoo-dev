# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import UserError

FELDER = (
    "bezeichnung",
    "ean",
    "ek",
    "uvp",
    "hersteller",
    "verfuegbarkeit",
    "lieferdatum",
)


class EbhVcArtikel(models.TransientModel):
    """Dialog „Artikel über Veloconnect“ im Auftrag und in der Bestellung."""

    _name = "ebh.vc.artikel"
    _description = "Artikel über Veloconnect"

    auftrag_id = fields.Many2one("sale.order", string="Auftrag")
    bestellung_id = fields.Many2one("purchase.order", string="Bestellung")
    partner_id = fields.Many2one(
        "res.partner",
        string="Lieferant",
        required=True,
        domain="[('ebh_vc_aktiv', '=', True)]",
    )
    nummer = fields.Char(string="Artikelnummer beim Lieferanten", required=True)
    menge = fields.Float(string="Menge", default=1.0)
    geholt = fields.Boolean()
    bezeichnung = fields.Char(readonly=True)
    ean = fields.Char(string="EAN", readonly=True)
    ek = fields.Float(string="EK", readonly=True)
    uvp = fields.Float(string="UVP", readonly=True)
    hersteller = fields.Char(readonly=True)
    verfuegbarkeit = fields.Char(string="Verfügbarkeit", readonly=True)
    lieferdatum = fields.Char(string="Lieferbar ab", readonly=True)

    @api.model
    def default_get(self, fields_list):
        werte = super().default_get(fields_list)
        if werte.get("bestellung_id") and not werte.get("partner_id"):
            bestellung = self.env["purchase.order"].browse(werte["bestellung_id"])
            if bestellung.partner_id.commercial_partner_id.ebh_vc_aktiv:
                werte["partner_id"] = bestellung.partner_id.commercial_partner_id.id
        return werte

    def _wieder_oeffnen(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "views": [[False, "form"]],
            "target": "new",
        }

    def ebh_holen(self):
        self.ensure_one()
        daten = self.partner_id.ebh_vc_artikel(self.nummer, self.menge)
        self.write(
            dict({k: daten.get(k) for k in FELDER}, geholt=True, nummer=daten["nummer"])
        )
        return self._wieder_oeffnen()

    def ebh_uebernehmen(self):
        self.ensure_one()
        if not self.geholt:
            self.ebh_holen()
        daten = {k: self[k] for k in FELDER}
        daten["nummer"] = self.nummer
        produkt = self.partner_id.ebh_vc_artikel_anlegen(self.nummer, daten)
        if self.bestellung_id:
            if (
                self.bestellung_id.partner_id.commercial_partner_id
                != self.partner_id.commercial_partner_id
            ):
                raise UserError(
                    _("Diese Bestellung geht an %s, der Artikel kommt von %s.")
                    % (
                        self.bestellung_id.partner_id.display_name,
                        self.partner_id.display_name,
                    )
                )
            self.bestellung_id.order_line = [
                (0, 0, {"product_id": produkt.id, "product_qty": self.menge})
            ]
        if self.auftrag_id:
            self.auftrag_id.order_line = [
                (0, 0, {"product_id": produkt.id, "product_uom_qty": self.menge})
            ]
        return {"type": "ir.actions.act_window_close"}
