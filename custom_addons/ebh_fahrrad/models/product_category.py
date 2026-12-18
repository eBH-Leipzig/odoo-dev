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

    ebh_neue_artikel = fields.Boolean(
        string="Ablage für neue Artikel",
        help="Hier landen Artikel, die schnell angelegt werden (z. B. über "
        "Veloconnect): Bezeichnung und Preise ungeprüft, oft nur für einen Auftrag. "
        "Soll ein Artikel ins Sortiment, bekommt er eine echte Kategorie.",
    )
    ebh_in_suche_ausblenden = fields.Boolean(
        string="In der Artikelauswahl ausblenden",
        help="Artikel dieser Kategorie (und Unterkategorien) erscheinen nicht in "
        "den Auswahllisten von Auftrag, Bestellung usw. Im Katalog bleiben sie "
        "auffindbar (Filter nach Kategorie).",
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
