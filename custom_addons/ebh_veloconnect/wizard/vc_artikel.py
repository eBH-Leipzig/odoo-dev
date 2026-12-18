# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import UserError

FELDER = (
    "nummer",
    "bezeichnung",
    "ean",
    "herstellernummer",
    "ek",
    "uvp",
    "hersteller",
    "verfuegbarkeit",
    "menge_lieferbar",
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
    suche = fields.Char(
        string="Suche",
        help="Artikelnummer des Lieferanten, EAN, Herstellernummer oder Text "
        "(mehrere Wörter = alle müssen vorkommen).",
    )
    menge = fields.Float(string="Menge", default=1.0)
    geholt = fields.Boolean()
    treffer_ids = fields.One2many("ebh.vc.artikel.treffer", "dialog_id")
    treffer_gesamt = fields.Integer()
    treffer_hinweis = fields.Char(compute="_compute_treffer_hinweis")
    nummer = fields.Char(string="Artikelnr. Lieferant", readonly=True)
    bezeichnung = fields.Char(readonly=True)
    ean = fields.Char(string="EAN", readonly=True)
    herstellernummer = fields.Char(string="Herstellernr.", readonly=True)
    ek = fields.Float(string="EK", readonly=True)
    uvp = fields.Float(string="UVP", readonly=True)
    hersteller = fields.Char(readonly=True)
    verfuegbarkeit = fields.Char(string="Verfügbarkeit", readonly=True)
    menge_lieferbar = fields.Float(string="Menge lieferbar", readonly=True)
    lieferdatum = fields.Char(string="Lieferbar ab", readonly=True)
    vorhanden_id = fields.Many2one(
        "product.product", string="Schon vorhanden", readonly=True
    )
    kategorie_id = fields.Many2one(
        "product.category",
        string="Kategorie",
        help="Für neue Artikel: daran hängen Nachbestellen und bei Fahrrädern die "
        "EBH-Nummer.",
    )

    @api.depends("treffer_ids", "treffer_gesamt")
    def _compute_treffer_hinweis(self):
        for d in self:
            n = len(d.treffer_ids)
            if d.treffer_gesamt > n:
                d.treffer_hinweis = _(
                    "%(n)s von %(gesamt)s Treffern – bitte genauer suchen.",
                    n=n,
                    gesamt=d.treffer_gesamt,
                )
            else:
                d.treffer_hinweis = _("%s Treffer – bitte den richtigen nehmen.", n)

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

    def _daten_setzen(self, daten):
        vorhanden, _info = self.partner_id._ebh_vc_vorhanden(daten)
        self.write(
            dict(
                {k: daten.get(k) for k in FELDER},
                geholt=True,
                vorhanden_id=vorhanden.id,
            )
        )

    def ebh_holen(self):
        """Knopf „Suchen“: eine genaue Nummer → gleich übernehmen, sonst Liste."""
        self.ensure_one()
        if not (self.suche or "").strip():
            raise UserError(_("Bitte Artikelnummer, EAN, Herstellernummer oder Text."))
        ergebnis = self.partner_id.ebh_vc_finden(self.suche, self.menge)
        treffer = ergebnis["treffer"]
        self.treffer_ids = [(5, 0, 0)]
        self.write({"geholt": False, "treffer_gesamt": ergebnis["gesamt"]})
        if not treffer:
            raise UserError(
                _("%(lieferant)s hat zu „%(suche)s“ nichts gefunden.")
                % {"lieferant": self.partner_id.display_name, "suche": self.suche}
            )
        if len(treffer) == 1:
            self._daten_setzen(treffer[0])
        else:
            self.treffer_ids = [(0, 0, {k: t.get(k) for k in FELDER}) for t in treffer]
        return self._wieder_oeffnen()

    def ebh_uebernehmen(self):
        self.ensure_one()
        if not self.geholt:
            self.ebh_holen()
            if not self.geholt:
                raise UserError(_("Bitte erst einen Treffer auswählen."))
        if not self.vorhanden_id and not self.kategorie_id:
            raise UserError(_("Neuer Artikel: bitte eine Kategorie wählen."))
        daten = {k: self[k] for k in FELDER}
        produkt = self.partner_id.ebh_vc_artikel_anlegen(
            self.nummer, daten, self.kategorie_id.id
        )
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
                (
                    0,
                    0,
                    {
                        "product_id": produkt.id,
                        "product_uom_qty": self.menge,
                        # Nachbestellung dort, wo gesucht wurde
                        "ebh_lieferant_id": self.partner_id.commercial_partner_id.id,
                    },
                )
            ]
        return {"type": "ir.actions.act_window_close"}


class EbhVcArtikelTreffer(models.TransientModel):
    """Ein Suchtreffer im Veloconnect-Dialog."""

    _name = "ebh.vc.artikel.treffer"
    _description = "Veloconnect-Suchtreffer"

    dialog_id = fields.Many2one("ebh.vc.artikel", required=True, ondelete="cascade")
    nummer = fields.Char(string="Artikelnr.")
    bezeichnung = fields.Char()
    ean = fields.Char(string="EAN")
    herstellernummer = fields.Char(string="Herstellernr.")
    ek = fields.Float(string="EK")
    uvp = fields.Float(string="UVP")
    hersteller = fields.Char()
    verfuegbarkeit = fields.Char(string="Verfügbarkeit")
    menge_lieferbar = fields.Float(string="Menge")
    lieferdatum = fields.Char(string="Lieferbar ab")

    def ebh_nehmen(self):
        self.ensure_one()
        dialog = self.dialog_id
        dialog._daten_setzen({k: self[k] for k in FELDER})
        dialog.treffer_ids = [(5, 0, 0)]
        dialog.treffer_gesamt = 0
        return dialog._wieder_oeffnen()
