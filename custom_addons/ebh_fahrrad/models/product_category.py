# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields, models


class ProductCategory(models.Model):
    _inherit = "product.category"

    ebh_fahrrad = fields.Boolean(
        string="Fahrräder: Rad-Akte beim Verkauf anlegen",
        help="Gilt auch für alle Unterkategorien. Wird ein Artikel aus dieser "
        "Kategorie mit Seriennummer an einen Kunden geliefert, legt Odoo "
        "automatisch eine Rad-Akte beim Kunden an.",
    )

    def ebh_ist_fahrrad(self):
        """True, wenn diese Kategorie oder eine Oberkategorie markiert ist."""
        self.ensure_one()
        kategorie = self
        while kategorie:
            if kategorie.ebh_fahrrad:
                return True
            kategorie = kategorie.parent_id
        return False
