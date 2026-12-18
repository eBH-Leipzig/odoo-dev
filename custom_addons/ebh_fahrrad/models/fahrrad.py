# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


def rahmennummer_normalisieren(wert):
    """Nur zum Vergleichen und Suchen: Großbuchstaben, ohne Leer-/Trennzeichen.

    Gespeichert und angezeigt wird die Rahmennummer so, wie sie eingegeben
    wurde (Hersteller schreiben sie unterschiedlich).
    """
    if not wert:
        return False
    return re.sub(r"[\s\-_./]", "", wert).upper() or False


class EbhFahrrad(models.Model):
    """Rad-Akte: ein konkretes Fahrrad bei einem Kunden.

    Gilt für eigene verkaufte Räder ebenso wie für Räder, die Kunden in die
    Werkstatt bringen. Beim Verkauf werden die Daten aus Artikel und
    Seriennummer kopiert; danach hängt die Akte nicht mehr am Sortiment.
    Siehe docs/adr/0002-rad-akte-getrennt-vom-sortiment.md.
    """

    _name = "ebh.fahrrad"
    _description = "Fahrrad (Rad-Akte)"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc, id desc"
    _rec_names_search = [
        "rahmennummer",
        "rahmennummer_vergleich",
        "zusatznummer",
        "ebh_nummer",
        "bezeichnung",
        "modell_id.name",
        "marke_id.name",
    ]

    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company, required=True
    )
    partner_id = fields.Many2one(
        "res.partner", string="Kunde", required=True, index=True, tracking=True
    )

    # Was für ein Rad
    marke_id = fields.Many2one(
        "ebh.fahrrad.marke", string="Marke", tracking=True, index=True
    )
    modell_name = fields.Char(related="modell_id.name", string="Modellname")
    modell_id = fields.Many2one(
        "ebh.fahrrad.modell",
        string="Modell",
        tracking=True,
        index=True,
        domain="[('marke_id', '=?', marke_id)]",
    )
    bezeichnung = fields.Char(
        string="Bezeichnung",
        help="Freitext, z. B. wie das Rad in Cycly hieß oder was der Kunde sagt.",
    )
    farbe = fields.Char(string="Farbe")
    rahmengroesse = fields.Char(string="Rahmengröße")
    baujahr = fields.Char(string="Baujahr")

    # Identifikation
    rahmennummer = fields.Char(
        string="Rahmennummer",
        tracking=True,
        index=True,
        help="So eintragen, wie sie am Rahmen steht.",
    )
    rahmennummer_vergleich = fields.Char(
        string="Rahmennummer (zum Suchen)",
        compute="_compute_rahmennummer_vergleich",
        store=True,
        index=True,
        help="Ohne Leer- und Trennzeichen, Großbuchstaben. Findet die Nummer "
        "auch, wenn sie anders getippt wird.",
    )
    zusatznummer = fields.Char(
        string="Weitere Nummer",
        tracking=True,
        index=True,
        help="BikeID, Seriennummer des Herstellers, Akkunummer o. ä.",
    )
    ebh_nummer = fields.Char(
        string="EBH-Nummer",
        readonly=True,
        help="Unsere Nummer aus dem Wareneingang, nur bei Rädern von uns.",
    )

    # Herkunft: nur bei Rädern, die wir verkauft haben
    lot_id = fields.Many2one(
        "stock.lot", string="Seriennummer (Verkauf)", readonly=True, index=True
    )
    verkauf_picking_id = fields.Many2one(
        "stock.picking", string="Verkauft mit Lieferung", readonly=True
    )
    product_id = fields.Many2one(
        "product.product", string="Verkaufter Artikel", readonly=True
    )
    kaufdatum = fields.Date(string="Kaufdatum")
    hersteller_artikelnummer = fields.Char(
        string="Artikelnr. Hersteller",
        tracking=True,
        help="Artikelnummer des Rads beim Hersteller (z. B. HAN bei Prophete), "
        "für Garantiefälle.",
    )
    km_ids = fields.One2many("ebh.fahrrad.km", "fahrrad_id", string="Kilometerstände")
    km_letzter = fields.Integer(
        string="Letzter Kilometerstand", compute="_compute_km_letzter"
    )
    km_letzter_datum = fields.Date(
        string="Kilometerstand vom", compute="_compute_km_letzter"
    )
    von_uns = fields.Boolean(
        string="Bei uns gekauft",
        compute="_compute_von_uns",
        store=True,
    )

    # Leasing und Versicherung
    leasing_partner_id = fields.Many2one(
        "res.partner",
        string="Leasinggesellschaft",
        tracking=True,
        domain="[('is_company', '=', True), "
        "('category_id.name', '=', 'Leasinggesellschaft')]",
    )
    leasing_paket = fields.Char(string="Servicepaket", tracking=True)
    leasing_vertrag = fields.Char(string="Leasingvertrag Nr.", tracking=True)
    versicherung_partner_id = fields.Many2one(
        "res.partner",
        string="Versicherung",
        tracking=True,
        domain="[('is_company', '=', True), ('category_id.name', '=', 'Versicherer')]",
    )
    versicherung_nummer = fields.Char(string="Versicherungsnummer", tracking=True)

    notiz = fields.Html(string="Notizen")

    @api.depends("km_ids.km", "km_ids.datum")
    def _compute_km_letzter(self):
        for rad in self:
            letzter = rad.km_ids.sorted(lambda k: (k.datum, k.id))[-1:]
            rad.km_letzter = letzter.km
            rad.km_letzter_datum = letzter.datum

    @api.depends("rahmennummer")
    def _compute_rahmennummer_vergleich(self):
        for rad in self:
            rad.rahmennummer_vergleich = rahmennummer_normalisieren(rad.rahmennummer)

    @api.depends("lot_id")
    def _compute_von_uns(self):
        for rad in self:
            rad.von_uns = bool(rad.lot_id)

    @api.depends(
        "marke_id.name", "modell_id.name", "modell_id.ist_platzhalter", "bezeichnung"
    )
    def _compute_display_name(self):
        for rad in self:
            teile = []
            if rad.marke_id:
                teile.append(rad.marke_id.name)
            if rad.modell_id and not rad.modell_id.ist_platzhalter:
                teile.append(rad.modell_id.name)
            if rad.bezeichnung and len(teile) < 2:
                teile.append(rad.bezeichnung)
            name = " ".join(teile) or _("Fahrrad")
            if rad.rahmennummer:
                name = f"{name} · {rad.rahmennummer}"
            rad.display_name = name

    @api.onchange("modell_id")
    def _onchange_modell_id(self):
        if self.modell_id:
            self.marke_id = self.modell_id.marke_id

    @api.onchange("marke_id")
    def _onchange_marke_id(self):
        if self.marke_id and self.modell_id.marke_id != self.marke_id:
            self.modell_id = self.marke_id.platzhalter_modell()

    @api.constrains("marke_id", "modell_id")
    def _check_modell_passt_zur_marke(self):
        for rad in self:
            if rad.modell_id and rad.modell_id.marke_id != rad.marke_id:
                raise ValidationError(
                    _(
                        "Das Modell „%(modell)s“ gehört nicht zur Marke "
                        "„%(marke)s“.",
                        modell=rad.modell_id.display_name,
                        marke=rad.marke_id.name or "-",
                    )
                )

    @api.constrains("rahmennummer_vergleich", "active")
    def _check_rahmennummer_eindeutig(self):
        for rad in self.filtered(lambda r: r.rahmennummer_vergleich and r.active):
            doppelt = self.search(
                [
                    ("id", "!=", rad.id),
                    ("rahmennummer_vergleich", "=", rad.rahmennummer_vergleich),
                ],
                limit=1,
            )
            if doppelt:
                raise ValidationError(
                    _(
                        "Die Rahmennummer %(nr)s gehört schon zu %(rad)s "
                        "(Kunde %(kunde)s). Bei Besitzerwechsel bitte dort den "
                        "Kunden ändern.",
                        nr=rad.rahmennummer,
                        rad=doppelt.display_name,
                        kunde=doppelt.partner_id.display_name,
                    )
                )

    @api.model
    def _werte_vorbereiten(self, vals):
        for feld in ("rahmennummer", "zusatznummer"):
            if isinstance(vals.get(feld), str):
                vals[feld] = vals[feld].strip() or False
        if vals.get("modell_id") and not vals.get("marke_id"):
            modell = self.env["ebh.fahrrad.modell"].browse(vals["modell_id"])
            vals["marke_id"] = modell.marke_id.id
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([self._werte_vorbereiten(v) for v in vals_list])

    def write(self, vals):
        return super().write(self._werte_vorbereiten(vals))

    @api.model
    def ebh_aus_seriennummer(self, lot, partner, picking=False):
        """Rad-Akte aus einer verkauften Seriennummer anlegen.

        Kopiert Marke/Modell (über den Verkaufsartikel), EBH-Nummer
        (Seriennummer) und Rahmennummer (Interne Referenz der Seriennummer).
        Gibt die vorhandene Akte zurück, wenn es zu der Seriennummer schon eine
        gibt. Öffentlich, damit auch die Datenübernahme sie nutzen kann.
        """
        vorhanden = self.with_context(active_test=False).search(
            [("lot_id", "=", lot.id)], limit=1
        )
        if vorhanden:
            return vorhanden
        product = lot.product_id
        modell = self.env["ebh.fahrrad.modell"].search(
            [("product_tmpl_id", "=", product.product_tmpl_id.id)], limit=1
        )
        datum = picking.date_done if picking and picking.date_done else False
        leasing = self._ebh_leasing_aus_verkauf(picking)
        return self.create(
            {
                "partner_id": partner.id,
                "company_id": (picking.company_id if picking else lot.company_id).id
                or self.env.company.id,
                "marke_id": modell.marke_id.id,
                "modell_id": modell.id,
                "bezeichnung": False if modell else product.display_name,
                "rahmennummer": lot.ref,
                "ebh_nummer": lot.name,
                "lot_id": lot.id,
                "product_id": product.id,
                "verkauf_picking_id": picking.id if picking else False,
                "leasing_partner_id": leasing.id,
                "kaufdatum": (
                    fields.Date.context_today(self, timestamp=datum) if datum else False
                ),
            }
        )

    @api.model
    def _ebh_leasing_aus_verkauf(self, picking):
        """Leasinggesellschaft, wenn der Verkauf an eine ging.

        Erkannt am Stichwort „Leasinggesellschaft“ beim Rechnungsempfänger oder
        Kunden des Verkaufsauftrags. Servicepaket und Vertrag bleiben leer.
        """
        auftrag = picking.sale_id if picking else False
        if not auftrag:
            return self.env["res.partner"]
        for partner in (auftrag.partner_invoice_id, auftrag.partner_id):
            firma = partner.commercial_partner_id
            if "Leasinggesellschaft" in firma.category_id.mapped("name"):
                return firma
        return self.env["res.partner"]


class EbhFahrradKm(models.Model):
    """Kilometerstand eines Rads zu einem Datum, meist aus einem Werkstattauftrag."""

    _name = "ebh.fahrrad.km"
    _description = "Kilometerstand"
    _order = "datum desc, id desc"

    fahrrad_id = fields.Many2one(
        "ebh.fahrrad", required=True, ondelete="cascade", index=True
    )
    datum = fields.Date(required=True, default=fields.Date.context_today)
    km = fields.Integer(string="Kilometerstand", required=True)
    auftrag_id = fields.Many2one("sale.order", string="Auftrag", ondelete="set null")

    _km_nicht_negativ = models.Constraint(
        "CHECK(km >= 0)", "Der Kilometerstand kann nicht negativ sein."
    )
