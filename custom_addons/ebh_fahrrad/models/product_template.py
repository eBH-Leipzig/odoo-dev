# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import api, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.model_create_multi
    def create(self, vals_list):
        vorlagen = super().create(vals_list)
        vorlagen._ebh_fahrrad_einstellen()
        return vorlagen

    def write(self, vals):
        res = super().write(vals)
        if "categ_id" in vals:
            self._ebh_fahrrad_einstellen()
        return res

    def _ebh_fahrrad_einstellen(self):
        """Fahrrad-Artikel: Lagerbestand, Seriennummer und Nummernkreis EBH-.

        Gilt für Artikel in einer Kategorie mit „Rad-Akte beim Verkauf“ (auch
        Unterkategorien). Die EBH-Nummer kommt beim Wareneingang auf den Karton.
        """
        nummernkreis = (
            self.env["ir.sequence"]
            .sudo()
            .search([("code", "=", "ebh.fahrrad")], limit=1)
        )
        for vorlage in self:
            if not vorlage.categ_id or not vorlage.categ_id.ebh_ist_fahrrad():
                continue
            werte = {}
            if vorlage.type == "consu" and not vorlage.is_storable:
                werte["is_storable"] = True
            if vorlage.tracking != "serial":
                werte["tracking"] = "serial"
            if nummernkreis and vorlage.lot_sequence_id != nummernkreis:
                werte["lot_sequence_id"] = nummernkreis.id
            if werte:
                super(ProductTemplate, vorlage).write(werte)
                # Varianten lesen is_storable/tracking über den Cache mit
                vorlage.product_variant_ids.invalidate_recordset()


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.model_create_multi
    def create(self, vals_list):
        varianten = super().create(vals_list)
        # Die Vorlage wurde ggf. auf Fahrrad umgestellt (siehe oben); der Cache
        # der neuen Variante kennt das noch nicht.
        varianten.invalidate_recordset()
        return varianten
