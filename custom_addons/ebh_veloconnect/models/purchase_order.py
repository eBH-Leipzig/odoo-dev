# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .veloconnect import VeloconnectBestellung, VeloconnectFehler


class PurchaseOrder(models.Model):
    """Bestellung per Veloconnect übermitteln.

    „Veloconnect prüfen“ legt beim Lieferanten einen Warenkorb an, zeigt Preise
    und Verfügbarkeit und verwirft ihn wieder – es wird nichts bestellt.
    „Per Veloconnect bestellen“ bestellt verbindlich, nur auf Klick eines
    Mitarbeiters (nie automatisch).
    """

    _inherit = "purchase.order"

    ebh_vc_moeglich = fields.Boolean(compute="_compute_ebh_vc_moeglich")
    ebh_vc_bestellnummer = fields.Char(
        string="Veloconnect-Bestellnr.", copy=False, readonly=True, tracking=True
    )

    @api.depends("partner_id")
    def _compute_ebh_vc_moeglich(self):
        for bestellung in self:
            bestellung.ebh_vc_moeglich = (
                bestellung.partner_id.commercial_partner_id.ebh_vc_aktiv
            )

    def _ebh_vc_zeilen(self):
        """[(Artikelnummer beim Lieferanten, Menge)]; fehlende Nummern → Fehler."""
        self.ensure_one()
        lieferant = self.partner_id.commercial_partner_id
        zeilen, fehlt = [], []
        for zeile in self.order_line.filtered(
            lambda z: z.product_id and not z.display_type and z.product_qty > 0
        ):
            info = zeile.product_id._prepare_sellers().filtered(
                lambda s, p=lieferant: s.partner_id.commercial_partner_id == p
                and (s.product_code or "").strip()
            )[:1]
            nummer = (info.product_code or "").strip() if info else ""
            if not nummer:
                fehlt.append(zeile.product_id.display_name)
                continue
            if zeile.product_qty != int(zeile.product_qty):
                raise UserError(
                    _("%s: nur ganze Stückzahlen bestellbar.", zeile.product_id.name)
                )
            zeilen.append((nummer, int(zeile.product_qty)))
        if fehlt:
            raise UserError(
                _(
                    "Ohne Artikelnummer von %(lieferant)s – bitte am Artikel "
                    "eintragen oder über „Artikel über Veloconnect“ holen:\n%(liste)s",
                    lieferant=lieferant.display_name,
                    liste="\n".join(f"• {n}" for n in fehlt),
                )
            )
        if not zeilen:
            raise UserError(_("Die Bestellung hat keine Positionen."))
        return zeilen

    def _ebh_vc_bericht(self, titel, zeilen, unbekannt):
        reihen = Markup("").join(
            Markup(
                "<tr><td>%s</td><td>%s</td><td style='text-align:right'>%s</td>"
                "<td style='text-align:right'>%s</td><td>%s</td></tr>"
            )
            % (
                z["nummer"],
                z["bezeichnung"],
                f"{z['menge']:g}",
                f"{z['ek']:.2f}".replace(".", ","),
                z["verfuegbarkeit"]
                + (f" ({z['menge_lieferbar']:g})" if z["menge_lieferbar"] else "")
                + (f", ab {z['lieferdatum']}" if z["lieferdatum"] else ""),
            )
            for z in zeilen
        )
        text = Markup(
            "<p><b>%s</b></p><table class='table table-sm'><tr><th>Nr.</th>"
            "<th>Artikel</th><th>Menge</th><th>EK</th><th>Verfügbarkeit</th></tr>"
            "%s</table>"
        ) % (titel, reihen)
        if unbekannt:
            text += Markup("<p>Beim Lieferanten unbekannt: %s</p>") % escape(
                ", ".join(unbekannt)
            )
        return text

    def ebh_vc_pruefen(self):
        """Warenkorb beim Lieferanten anlegen, Ergebnis notieren, wieder verwerfen."""
        self.ensure_one()
        lieferant = self.partner_id.commercial_partner_id
        vc = VeloconnectBestellung(lieferant._ebh_vc_client())
        try:
            zeilen, unbekannt = vc.anlegen(self._ebh_vc_zeilen())
        except VeloconnectFehler as e:
            raise UserError(_("Veloconnect: %s", e)) from e
        try:
            vc.verwerfen()
            verworfen = True
        except VeloconnectFehler:
            verworfen = False
        titel = _("Veloconnect-Prüfung bei %s – nichts bestellt", lieferant.name)
        if not verworfen:
            titel += _(" (Warenkorb %s konnte nicht gelöscht werden)", vc.transaktion)
        self.message_post(body=self._ebh_vc_bericht(titel, zeilen, unbekannt))
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Veloconnect geprüft – nichts bestellt"),
                "message": _(
                    "%(n)s Positionen beim Lieferanten bekannt%(u)s. Details im "
                    "Verlauf rechts.",
                    n=len(zeilen),
                    u=_(", %s unbekannt", len(unbekannt)) if unbekannt else "",
                ),
                "type": "warning" if unbekannt else "success",
                "sticky": False,
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    def ebh_vc_bestellen(self):
        """Verbindlich per Veloconnect bestellen (Klick eines Mitarbeiters)."""
        self.ensure_one()
        if self.ebh_vc_bestellnummer:
            raise UserError(
                _("Schon per Veloconnect bestellt (%s).", self.ebh_vc_bestellnummer)
            )
        lieferant = self.partner_id.commercial_partner_id
        test = lieferant.sudo().ebh_vc_testmodus
        vc = VeloconnectBestellung(lieferant._ebh_vc_client())
        try:
            zeilen, unbekannt = vc.anlegen(self._ebh_vc_zeilen())
            if unbekannt:
                vc.verwerfen()
                raise UserError(
                    _(
                        "Nicht bestellt – beim Lieferanten unbekannt: %s",
                        ", ".join(unbekannt),
                    )
                )
            nummer = vc.abschliessen()
        except VeloconnectFehler as e:
            raise UserError(_("Veloconnect: %s", e)) from e
        titel = (
            _("TEST-Bestellung per Veloconnect (nicht ausgeliefert): %s", nummer)
            if test
            else _("Per Veloconnect bestellt: %s", nummer)
        )
        self.message_post(body=self._ebh_vc_bericht(titel, zeilen, []))
        if not test:
            self.ebh_vc_bestellnummer = nummer
            if self.state in ("draft", "sent"):
                self.button_confirm()
        return True
