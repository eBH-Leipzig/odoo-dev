# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, fields, models
from odoo.exceptions import UserError

from .veloconnect import VeloconnectClient, VeloconnectFehler


class ResPartner(models.Model):
    _inherit = "res.partner"

    ebh_vc_aktiv = fields.Boolean(string="Veloconnect")
    ebh_vc_url = fields.Char(
        string="Veloconnect-Adresse",
        groups="base.group_system",
        help="Adresse des Veloconnect-Servers des Lieferanten (bekommt man mit den "
        "Zugangsdaten vom Lieferanten).",
    )
    ebh_vc_benutzer = fields.Char(
        string="Veloconnect-Benutzer", groups="base.group_system"
    )
    ebh_vc_passwort = fields.Char(
        string="Veloconnect-Passwort", groups="base.group_system"
    )
    ebh_vc_testmodus = fields.Boolean(
        string="Testmodus",
        default=True,
        groups="base.group_system",
        help="Anfragen als Test kennzeichnen (IsTest). Für Artikelabfragen egal, "
        "für Bestellungen wichtig: Test-Bestellungen werden nicht ausgeliefert.",
    )

    def _ebh_vc_client(self):
        self.ensure_one()
        p = self.commercial_partner_id.sudo()
        if not p.ebh_vc_aktiv:
            raise UserError(
                _("%s ist nicht für Veloconnect eingerichtet.", p.display_name)
            )
        try:
            return VeloconnectClient(
                p.ebh_vc_url,
                p.ebh_vc_benutzer,
                p.ebh_vc_passwort,
                test=p.ebh_vc_testmodus,
            )
        except VeloconnectFehler as e:
            raise UserError(str(e)) from e

    def ebh_vc_verbindung_pruefen(self):
        """Knopf „Verbindung prüfen“: GetProfile beim Lieferanten."""
        self.ensure_one()
        try:
            profil = self._ebh_vc_client().profil()
        except VeloconnectFehler as e:
            raise UserError(_("Veloconnect: %s", e)) from e
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Veloconnect verbunden"),
                "message": ", ".join(profil["funktionen"]) or _("Verbindung steht."),
                "type": "success",
                "sticky": False,
            },
        }

    def ebh_vc_artikel(self, nummer, menge=1):
        """Artikeldaten per Veloconnect (öffentlich, z. B. für ClaudIA)."""
        self.ensure_one()
        try:
            return self._ebh_vc_client().artikel(nummer, menge)
        except VeloconnectFehler as e:
            raise UserError(_("Veloconnect: %s", e)) from e

    def ebh_vc_finden(self, eingabe, menge=1):
        """Artikel finden über Artikelnummer, EAN, Herstellernummer oder Text.

        Öffentlich (z. B. für ClaudIA). Gibt {"gesamt": n, "treffer": [dict, …]}.
        """
        self.ensure_one()
        try:
            gesamt, treffer = self._ebh_vc_client().finden(eingabe, menge)
        except VeloconnectFehler as e:
            raise UserError(_("Veloconnect: %s", e)) from e
        return {"gesamt": gesamt, "treffer": treffer}

    def _ebh_vc_vorhanden(self, daten):
        """Vorhandenen Artikel finden: Lieferanten-Artikelnummer oder EAN."""
        self.ensure_one()
        lieferant = self.commercial_partner_id
        info = self.env["product.supplierinfo"].search(
            [("partner_id", "=", lieferant.id), ("product_code", "=", daten["nummer"])],
            limit=1,
        )
        produkt = info.product_id or info.product_tmpl_id.product_variant_id
        if not produkt and daten.get("ean"):
            produkt = self.env["product.product"].search(
                [("barcode", "=", daten["ean"])], limit=1
            )
        return produkt, info

    def ebh_vc_artikel_anlegen(self, nummer, daten=None, kategorie_id=False):
        """Artikel aus Veloconnect anlegen oder vorhandenen finden (product.product).

        Vorhanden = gleiche Lieferanten-Artikelnummer bei diesem Lieferanten oder
        gleiche EAN. EK am Lieferanten wird aktualisiert. Neue Artikel brauchen
        eine Kategorie (daran hängen Nachbestellen und Fahrrad-Nummern); ohne
        Angabe „Zubehör“.
        """
        self.ensure_one()
        lieferant = self.commercial_partner_id
        daten = daten or self.ebh_vc_artikel(nummer)
        Info = self.env["product.supplierinfo"]
        produkt, info = self._ebh_vc_vorhanden(daten)
        if produkt:
            if info:
                info.price = daten["ek"] or info.price
            else:
                Info.create(
                    {
                        "partner_id": lieferant.id,
                        "product_tmpl_id": produkt.product_tmpl_id.id,
                        "product_code": daten["nummer"],
                        "product_name": daten["bezeichnung"],
                        "price": daten["ek"],
                    }
                )
            return produkt
        kategorie = self.env["product.category"].browse(kategorie_id).exists()
        if not kategorie:
            kategorie = self.env["product.category"].search(
                [("name", "=", "Zubehör"), ("parent_id", "=", False)], limit=1
            )
        if not kategorie:
            raise UserError(_("Bitte eine Kategorie für den neuen Artikel wählen."))
        return self.env["product.product"].create(
            {
                "name": daten["bezeichnung"],
                "categ_id": kategorie.id,
                "type": "consu",
                "is_storable": True,
                "barcode": daten.get("ean") or False,
                "list_price": daten["uvp"] or daten["ek"],
                "standard_price": daten["ek"],
                "purchase_ok": True,
                "sale_ok": True,
                "seller_ids": [
                    (
                        0,
                        0,
                        {
                            "partner_id": lieferant.id,
                            "product_code": daten["nummer"],
                            "product_name": daten["bezeichnung"],
                            "price": daten["ek"],
                        },
                    )
                ],
            }
        )
