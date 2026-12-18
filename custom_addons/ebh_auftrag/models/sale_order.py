# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .werkstattplan import GROESSEN, PUNKTE

WERKSTATT_STATUS = [
    ("angekuendigt", "Angekündigt"),
    ("angenommen", "Angenommen"),
    ("in_arbeit", "In Arbeit"),
    ("pausiert", "Pausiert"),
    ("abholbereit", "Abholbereit"),
    ("erledigt", "Erledigt"),
]


class SaleOrder(models.Model):
    _inherit = "sale.order"

    # --- Werkstatt ---------------------------------------------------------
    ebh_ist_werkstatt = fields.Boolean(string="Werkstattauftrag", tracking=True)
    ebh_werkstatt_status = fields.Selection(
        WERKSTATT_STATUS,
        string="Werkstatt-Status",
        tracking=True,
        index=True,
        group_expand=True,
    )
    ebh_pausengrund_id = fields.Many2one(
        "ebh.pausengrund", string="Pausengrund", tracking=True, index=True
    )
    ebh_pausiert_seit = fields.Datetime(string="Pausiert seit", readonly=True)

    # --- Planung -----------------------------------------------------------
    ebh_auftragsart = fields.Selection(
        [
            ("reparatur", "Reparatur"),
            ("montage", "Neuradmontage"),
            ("intern", "Intern"),
        ],
        string="Auftragsart",
        default="reparatur",
        tracking=True,
    )
    ebh_werkstatt_tag = fields.Date(
        string="Werkstatttermin", tracking=True, index=True, copy=False
    )
    ebh_ohne_termin = fields.Boolean(
        compute="_compute_ebh_ohne_termin",
        store=True,
        help="Zum Sortieren: Aufträge ohne Termin stehen in der Spalte oben.",
    )
    ebh_mechaniker_id = fields.Many2one(
        "ebh.mechaniker",
        string="Mechaniker",
        tracking=True,
        index=True,
        default=lambda self: self._ebh_standard_mechaniker(),
    )
    ebh_kunde_wartet = fields.Boolean(string="Kunde wartet", tracking=True)
    ebh_eskalation = fields.Boolean(
        string="Eskalation",
        tracking=True,
        help="Auftrag brennt: wird in allen Übersichten rot markiert.",
    )
    # Von ClaudIA geschrieben (MCP), siehe ebh_zusammenfassung_setzen()
    ebh_was_steht_an = fields.Text(
        string="Was steht an (KI)", copy=False, readonly=True
    )
    ebh_was_steht_an_zeit = fields.Datetime(
        string="Stand (KI)", copy=False, readonly=True
    )
    ebh_naechster_schritt = fields.Char(
        string="Nächster Schritt (KI)", copy=False, readonly=True
    )
    ebh_kann_weiter = fields.Boolean(
        string="Kann weiter",
        copy=False,
        help="Pause ist vorbei, der Auftrag braucht wieder einen Werkstatttermin.",
    )
    ebh_groesse_hand = fields.Selection(
        GROESSEN,
        string="Größe (von Hand)",
        help="Leer lassen: Die Größe ergibt sich aus den Arbeitswerten.",
    )
    ebh_groesse = fields.Selection(
        GROESSEN, string="Größe", compute="_compute_ebh_groesse", store=True
    )
    ebh_punkte = fields.Integer(
        string="Punkte", compute="_compute_ebh_groesse", store=True, aggregator="sum"
    )
    ebh_spalte = fields.Selection(
        selection="_ebh_spalten",
        string="Spalte",
        compute="_compute_ebh_spalte",
        inverse="_inverse_ebh_spalte",
        store=True,
        index=True,
        group_expand="_ebh_spalten_aufklappen",
        help="Spalte auf der Werkstatt-Tafel: Status, bei „Angenommen“ je Mechaniker.",
    )

    ebh_fahrrad_id = fields.Many2one(
        "ebh.fahrrad",
        string="Fahrrad",
        index=True,
        tracking=True,
        domain="['|', ('partner_id', '=', partner_id), "
        "('partner_id', '=', partner_shipping_id)]",
    )
    ebh_empfaenger_rollen = fields.Char(
        compute="_compute_ebh_empfaenger_rollen",
        help="Vorgeschlagene Rechnungsempfänger als „ID:Rolle|ID:Rolle“.",
    )
    ebh_mehrere_empfaenger = fields.Boolean(
        string="Mehrere Rechnungsempfänger",
        compute="_compute_ebh_mehrere_empfaenger",
    )
    ebh_fremdzahler = fields.Boolean(
        string="Abrechnung über Dritte",
        compute="_compute_ebh_mehrere_empfaenger",
        help="Mindestens eine Position zahlt nicht der Kunde (Leasing, "
        "Versicherung, Hersteller).",
    )

    # --- Kilometerstand ------------------------------------------------------
    ebh_km = fields.Integer(
        string="Kilometerstand",
        copy=False,
        help="Wird mit Datum in der Rad-Akte gespeichert. Kein Pflichtfeld.",
    )
    ebh_km_letzter = fields.Integer(
        string="Letzter Kilometerstand", compute="_compute_ebh_km_letzter"
    )
    ebh_km_letzter_datum = fields.Date(compute="_compute_ebh_km_letzter")

    # --- Leasing, Versicherung, Garantie ------------------------------------
    ebh_fallnummer = fields.Char(
        string="Fall-/Schadennummer",
        copy=False,
        tracking=True,
        help="Case-Nummer beim Hersteller, Schadennummer der Versicherung oder "
        "Ticket der Leasinggesellschaft. Steht auf der Rechnung.",
    )
    ebh_schadenart = fields.Selection(
        [
            ("inspektion", "Inspektion"),
            ("verschleiss", "Verschleiß"),
            ("elektronik", "Elektronik"),
            ("unfall", "Unfall / Sturz"),
            ("vandalismus", "Vandalismus"),
            ("diebstahl", "Diebstahl"),
            ("garantie", "Garantie"),
            ("kulanz", "Kulanz"),
        ],
        string="Schadenart",
        copy=False,
        tracking=True,
    )
    ebh_freigabecode = fields.Char(
        string="Freigabe-Code",
        copy=False,
        help="Übergabetoken, Service-ID o. ä., das der Kunde mitbringt und das im "
        "Portal der Leasinggesellschaft eingegeben wird. Nicht auf der Rechnung.",
    )
    # Angaben am Rad (direkt in der Rad-Akte gespeichert)
    ebh_rahmennummer = fields.Char(
        related="ebh_fahrrad_id.rahmennummer", readonly=False, string="Rahmennummer"
    )
    ebh_zusatznummer = fields.Char(
        related="ebh_fahrrad_id.zusatznummer", readonly=False
    )
    ebh_kaufdatum = fields.Date(related="ebh_fahrrad_id.kaufdatum", readonly=False)
    ebh_hersteller_artikelnummer = fields.Char(
        related="ebh_fahrrad_id.hersteller_artikelnummer", readonly=False
    )
    ebh_leasing_partner_id = fields.Many2one(
        related="ebh_fahrrad_id.leasing_partner_id", readonly=False
    )
    ebh_leasing_paket = fields.Char(
        related="ebh_fahrrad_id.leasing_paket", readonly=False
    )
    ebh_leasing_vertrag = fields.Char(
        related="ebh_fahrrad_id.leasing_vertrag", readonly=False
    )
    ebh_versicherung_partner_id = fields.Many2one(
        related="ebh_fahrrad_id.versicherung_partner_id", readonly=False
    )
    ebh_versicherung_nummer = fields.Char(
        related="ebh_fahrrad_id.versicherung_nummer", readonly=False
    )

    @api.depends("ebh_werkstatt_tag")
    def _compute_ebh_ohne_termin(self):
        for order in self:
            order.ebh_ohne_termin = not order.ebh_werkstatt_tag

    @api.model
    def _ebh_spalten(self):
        spalten = []
        for status, text in WERKSTATT_STATUS:
            if status == "angenommen":
                spalten += [
                    (f"angenommen_{m.id}", f"Angenommen · {m.name}")
                    for m in self.env["ebh.mechaniker"]
                    .sudo()
                    .with_context(active_test=False)
                    .search([])
                ]
                spalten.append(("angenommen", "Angenommen · ohne Mechaniker"))
            else:
                spalten.append((status, text))
        return spalten

    def _ebh_spalten_aufklappen(self, werte, domain):
        aktive = {
            f"angenommen_{m.id}" for m in self.env["ebh.mechaniker"].sudo().search([])
        }
        return [
            key
            for key, _text in self._ebh_spalten()
            if key in werte or not key.startswith("angenommen") or key in aktive
        ]

    @api.depends("ebh_werkstatt_status", "ebh_mechaniker_id")
    def _compute_ebh_spalte(self):
        for order in self:
            status = order.ebh_werkstatt_status
            if status == "angenommen" and order.ebh_mechaniker_id:
                status = f"angenommen_{order.ebh_mechaniker_id.id}"
            order.ebh_spalte = status or False

    def _inverse_ebh_spalte(self):
        for order in self:
            if not order.ebh_spalte:
                continue
            status, _sep, mechaniker = order.ebh_spalte.partition("_")
            if order.ebh_spalte == "in_arbeit":
                status, mechaniker = "in_arbeit", ""
            werte = {}
            if order.ebh_werkstatt_status != status:
                werte["ebh_werkstatt_status"] = status
            if mechaniker:
                werte["ebh_mechaniker_id"] = int(mechaniker)
            elif status == "angenommen":
                werte["ebh_mechaniker_id"] = False
            if werte:
                order.write(werte)

    @api.model
    def _ebh_standard_mechaniker(self):
        """Der als „vorbelegt“ markierte Mechaniker, sonst der einzige."""
        Mechaniker = self.env["ebh.mechaniker"]
        vorbelegt = Mechaniker.search([("vorbelegt", "=", True)], limit=1)
        if vorbelegt:
            return vorbelegt
        mechaniker = Mechaniker.search([], limit=2)
        return mechaniker if len(mechaniker) == 1 else False

    @api.depends(
        "ebh_groesse_hand",
        "order_line.product_id.product_tmpl_id.ebh_werkstatt_groesse",
    )
    def _compute_ebh_groesse(self):
        for order in self:
            groesse = order.ebh_groesse_hand
            if not groesse:
                groessen = order.order_line.product_id.product_tmpl_id.mapped(
                    "ebh_werkstatt_groesse"
                )
                groesse = "gross" if "gross" in groessen else "klein"
            order.ebh_groesse = groesse
            order.ebh_punkte = PUNKTE[groesse]

    @api.depends(
        "partner_invoice_id",
        "ebh_fahrrad_id.leasing_partner_id",
        "ebh_fahrrad_id.versicherung_partner_id",
        "ebh_fahrrad_id.marke_id.hersteller_id",
    )
    def _compute_ebh_empfaenger_rollen(self):
        for order in self:
            order.ebh_empfaenger_rollen = "|".join(
                f"{pid}:{rolle}"
                for pid, rolle in order.ebh_empfaenger_vorschlaege().items()
            )

    def ebh_empfaenger_vorschlaege(self):
        """Passende Rechnungsempfänger zum Auftrag, in dieser Reihenfolge.

        Kunde, Leasinggesellschaft, Versicherung und Hersteller aus dem Rad.
        Hat ein Partner „Rechnungen gehen an“, wird diese Firma vorgeschlagen.
        Ergebnis: {"<Partner-ID>": "<Rolle>"} (öffentlich, auch per API).
        """
        self.ensure_one()
        rad = self.ebh_fahrrad_id
        kandidaten = [
            (self.partner_invoice_id, "Kunde"),
            (rad.leasing_partner_id, "Leasing"),
            (rad.versicherung_partner_id, "Versicherung"),
            (rad.marke_id.hersteller_id, "Hersteller"),
        ]
        rollen = {}
        for partner, rolle in kandidaten:
            if not partner:
                continue
            partner = partner.ebh_rechnung_an_id or partner
            rollen.setdefault(str(partner.id), rolle)
        return rollen

    @api.depends("order_line.ebh_rechnungsempfaenger_id", "partner_invoice_id")
    def _compute_ebh_mehrere_empfaenger(self):
        for order in self:
            empfaenger = order._ebh_empfaenger()
            order.ebh_mehrere_empfaenger = len(empfaenger) > 1
            order.ebh_fremdzahler = bool(empfaenger - order.partner_invoice_id)

    def _ebh_empfaenger(self):
        """Alle Rechnungsempfänger der Produktpositionen."""
        self.ensure_one()
        zeilen = self.order_line.filtered(lambda z: not z.display_type)
        return zeilen.mapped(
            lambda z: z.ebh_rechnungsempfaenger_id or self.partner_invoice_id
        )

    @api.constrains("ebh_werkstatt_status", "ebh_pausengrund_id")
    def _check_pausengrund(self):
        for order in self:
            if (
                order.ebh_werkstatt_status == "pausiert"
                and not order.ebh_pausengrund_id
            ):
                raise ValidationError(
                    _("Bitte einen Pausengrund wählen (%s).", order.name)
                )

    @api.onchange("ebh_ist_werkstatt")
    def _onchange_ebh_ist_werkstatt(self):
        if self.ebh_ist_werkstatt and not self.ebh_werkstatt_status:
            self.ebh_werkstatt_status = "angekuendigt"
        elif not self.ebh_ist_werkstatt:
            self.ebh_werkstatt_status = False

    @api.model
    def _ebh_status_werte(self, vals, order=None):
        """Pausengrund/„pausiert seit“ passend zum Status setzen."""
        if vals.get("ebh_ist_werkstatt") and not vals.get("ebh_werkstatt_status"):
            if not order or not order.ebh_werkstatt_status:
                vals["ebh_werkstatt_status"] = "angekuendigt"
        if "ebh_werkstatt_status" in vals:
            if vals["ebh_werkstatt_status"] == "pausiert":
                if not order or order.ebh_werkstatt_status != "pausiert":
                    vals["ebh_pausiert_seit"] = fields.Datetime.now()
                # Pausiert belegt keinen Tag, sonst stimmt die Auslastung nicht
                vals["ebh_werkstatt_tag"] = False
                vals["ebh_kann_weiter"] = False
            else:
                vals["ebh_pausengrund_id"] = False
                vals["ebh_pausiert_seit"] = False
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create([self._ebh_status_werte(dict(v)) for v in vals_list])
        orders.filtered("ebh_km")._ebh_km_speichern()
        # Wer einen Auftrag hat, ist Kunde (Häkchen „Kunde“, Liste „Kunden“)
        neue_kunden = orders.partner_id.commercial_partner_id.filtered(
            lambda p: not p.customer_rank and p not in self.env.companies.partner_id
        )
        if neue_kunden:
            neue_kunden.sudo().customer_rank = 1
        return orders

    def ebh_status_setzen(self, status, pausengrund_id=False):
        """Werkstatt-Status setzen (öffentlich, z. B. für Claude per API)."""
        werte = {"ebh_werkstatt_status": status}
        if status == "pausiert":
            werte["ebh_pausengrund_id"] = pausengrund_id
        self.write(werte)
        return True

    def ebh_weiter(self):
        """Pause beenden: Auftrag wartet wieder auf einen Werkstatttermin."""
        self.write({"ebh_werkstatt_status": "angenommen"})
        self.write({"ebh_kann_weiter": True})
        return True

    def ebh_einplanen(self, datum, mechaniker_id=None):
        """Werkstatttermin (und ggf. Mechaniker) setzen, z. B. aus dem Board."""
        werte = {"ebh_werkstatt_tag": datum}
        if mechaniker_id is not None:
            werte["ebh_mechaniker_id"] = mechaniker_id
        if self.filtered(lambda a: a.ebh_werkstatt_status == "pausiert"):
            werte["ebh_werkstatt_status"] = "angenommen"
        self.write(werte)
        return True

    @api.onchange("ebh_auftragsart")
    def _onchange_ebh_auftragsart(self):
        if self.ebh_auftragsart in ("montage", "intern") and not self.partner_id:
            self.partner_id = self.company_id.partner_id or self.env.company.partner_id

    @api.onchange("partner_id")
    def _onchange_partner_id_ebh_fahrrad(self):
        if self.ebh_fahrrad_id and self.ebh_fahrrad_id.partner_id not in (
            self.partner_id | self.partner_shipping_id
        ):
            self.ebh_fahrrad_id = False

    def write(self, vals):
        if vals.get("ebh_werkstatt_tag"):
            vals = dict(vals, ebh_kann_weiter=False)
        if "ebh_werkstatt_status" in vals or vals.get("ebh_ist_werkstatt"):
            if len(self) > 1:
                return all(order.write(dict(vals)) for order in self)
            vals = self._ebh_status_werte(dict(vals), self)
        alte = {}
        if "partner_invoice_id" in vals:
            alte = {order: order.partner_invoice_id for order in self}
        res = super().write(vals)
        if {"ebh_km", "ebh_fahrrad_id", "ebh_werkstatt_tag"} & set(vals):
            self._ebh_km_speichern()
        for order, alt in alte.items():
            # Positionen, die beim alten Kunden-Rechnungsempfänger standen, mitziehen
            order.order_line.filtered(
                lambda z, alt=alt: z.ebh_rechnungsempfaenger_id == alt
            ).ebh_rechnungsempfaenger_id = order.partner_invoice_id
        return res

    # --- Abrechnung je Rechnungsempfänger -----------------------------------

    def _ebh_kunde_zahlt_an_kasse(self):
        """Bei mehreren Empfängern zahlt der Kunde seinen Teil an der Kasse."""
        self.ensure_one()
        return self.ebh_mehrere_empfaenger

    def _get_invoiceable_lines(self, final=False):
        zeilen = super()._get_invoiceable_lines(final=final)
        empfaenger_id = self.env.context.get("ebh_empfaenger_id")
        if not empfaenger_id:
            return zeilen
        return self._ebh_zeilen_fuer(zeilen, empfaenger_id)

    def _ebh_zeilen_fuer(self, zeilen, empfaenger_id):
        """Nur Positionen dieses Empfängers; leere Abschnitte fallen weg."""
        ergebnis = self.env["sale.order.line"]
        offen = self.env["sale.order.line"]  # Abschnitte/Notizen ohne Position
        for zeile in zeilen:
            if zeile.display_type in ("line_section", "line_subsection"):
                offen = zeile
                continue
            if zeile.display_type:
                offen |= zeile
                continue
            empf = zeile.ebh_rechnungsempfaenger_id or self.partner_invoice_id
            if empf.id == empfaenger_id or zeile.is_downpayment:
                ergebnis |= offen | zeile
                offen = self.env["sale.order.line"]
        return ergebnis

    @api.depends("ebh_fahrrad_id.km_ids.km", "ebh_fahrrad_id.km_ids.datum")
    def _compute_ebh_km_letzter(self):
        """Letzter Stand aus der Rad-Akte, ohne den dieses Auftrags."""
        for order in self:
            fruehere = order.ebh_fahrrad_id.km_ids.filtered(
                lambda k, order=order: k.auftrag_id.id != order._origin.id
            ).sorted(lambda k: (k.datum, k.id))[-1:]
            order.ebh_km_letzter = fruehere.km
            order.ebh_km_letzter_datum = fruehere.datum

    def _ebh_km_speichern(self):
        """Kilometerstand des Auftrags in der Rad-Akte festhalten (ein Eintrag je
        Auftrag, wird bei Änderung angepasst, bei leerem Feld entfernt)."""
        Km = self.env["ebh.fahrrad.km"]
        for order in self:
            eintrag = Km.search([("auftrag_id", "=", order.id)], limit=1)
            if not order.ebh_km or not order.ebh_fahrrad_id:
                eintrag.unlink()
                continue
            werte = {
                "fahrrad_id": order.ebh_fahrrad_id.id,
                "km": order.ebh_km,
                "datum": order.ebh_werkstatt_tag or fields.Date.context_today(order),
            }
            if eintrag:
                eintrag.write(werte)
            else:
                Km.create(dict(werte, auftrag_id=order.id))

    def _prepare_invoice(self):
        vals = super()._prepare_invoice()
        rad = self.ebh_fahrrad_id
        rahmennummer = rad.rahmennummer
        if not rad:
            # Radverkauf: das Rad steht an der Position bzw. in der Lieferung
            lots = self.order_line.ebh_lot_id or self.picking_ids.filtered(
                lambda p: p.state == "done"
            ).move_line_ids.lot_id.filtered("ebh_ist_fahrrad")
            if len(lots) == 1:
                rad = self.env["ebh.fahrrad"].search(
                    [("lot_id", "=", lots.id)], limit=1
                )
                rahmennummer = rad.rahmennummer or lots.ref
        vals.update(
            {
                "ebh_fahrrad_id": rad.id,
                "ebh_rahmennummer": rahmennummer,
                "ebh_fallnummer": self.ebh_fallnummer,
                "ebh_schadenart": self.ebh_schadenart,
                "ebh_leasing_vertrag": rad.leasing_vertrag,
                "ebh_versicherung_nummer": rad.versicherung_nummer,
                "ebh_km": self.ebh_km,
            }
        )
        empfaenger_id = self.env.context.get("ebh_empfaenger_id")
        if empfaenger_id and empfaenger_id != self.partner_invoice_id.id:
            empf = self.env["res.partner"].browse(empfaenger_id)
            vals["partner_id"] = empf.id
            zahlungsbedingung = empf.with_company(
                self.company_id
            ).property_payment_term_id
            if zahlungsbedingung:
                vals["invoice_payment_term_id"] = zahlungsbedingung.id
        return vals

    def _create_invoices(self, final=False, grouped=False):
        # Aufteilen, sobald eine Position nicht vom Kunden bezahlt wird – auch wenn
        # ein Dritter (z. B. JobRad) alles zahlt
        if self.env.context.get("ebh_empfaenger_id") or all(
            not order.ebh_fremdzahler for order in self
        ):
            return super()._create_invoices(final=final, grouped=grouped)
        rechnungen = self.env["account.move"]
        for order in self:
            if not order.ebh_fremdzahler:
                rechnungen |= super(SaleOrder, order)._create_invoices(
                    final=final, grouped=grouped
                )
                continue
            for empf in order._ebh_empfaenger():
                if (
                    empf == order.partner_invoice_id
                    and order._ebh_kunde_zahlt_an_kasse()
                ):
                    continue  # Kundenanteil wird an der Kasse kassiert
                mit_empf = order.with_context(ebh_empfaenger_id=empf.id)
                if not mit_empf._get_invoiceable_lines(final=final).filtered(
                    lambda z: not z.display_type
                ):
                    continue
                rechnungen |= super(SaleOrder, mit_empf)._create_invoices(
                    final=final, grouped=grouped
                )
        return rechnungen

    # --- Kasse: nur der Kundenanteil ----------------------------------------

    def load_sale_order_from_pos(self, config_id):
        daten = super().load_sale_order_from_pos(config_id)
        kunden_zeilen = set()
        for order in self:
            for zeile in order.order_line:
                empf = zeile.ebh_rechnungsempfaenger_id or order.partner_invoice_id
                if zeile.display_type or empf == order.partner_invoice_id:
                    kunden_zeilen.add(zeile.id)
        daten["sale.order.line"] = [
            z for z in daten["sale.order.line"] if z["id"] in kunden_zeilen
        ]
        for auftrag in daten["sale.order"]:
            if "order_line" in auftrag:
                auftrag["order_line"] = [
                    i for i in auftrag["order_line"] if i in kunden_zeilen
                ]
        return daten

    # --- KI-Zusammenfassung (geschrieben von ClaudIA über die Odoo-Anbindung) ---
    EBH_MIN_EINTRAEGE = 3

    def _ebh_eintraege(self):
        """Notizen und Nachrichten ohne Feldänderungen, älteste zuerst"""
        self.ensure_one()
        return self.message_ids.filtered(
            lambda m: m.message_type in ("comment", "email", "email_outgoing")
        ).sorted(lambda m: (m.date, m.id))

    def _ebh_braucht_zusammenfassung(self):
        self.ensure_one()
        if not self.ebh_ist_werkstatt or self.ebh_werkstatt_status == "erledigt":
            return False
        eintraege = self._ebh_eintraege()
        if len(eintraege) + len(self.activity_ids) < self.EBH_MIN_EINTRAEGE:
            return False
        if not self.ebh_was_steht_an_zeit:
            return True
        # Alle Nachrichten inkl. Feldänderungen (Status, Termin …) und Aktivitäten;
        # nicht write_date, das ändert sich auch durch die Zusammenfassung selbst
        zuletzt = max(
            [self.ebh_was_steht_an_zeit]
            + self.message_ids.mapped("date")
            + self.activity_ids.mapped("write_date")
        )
        return zuletzt > self.ebh_was_steht_an_zeit

    @api.model
    def ebh_zusammenfassung_offen(self, limit=30):
        """Werkstattaufträge, deren KI-Zusammenfassung fehlt oder veraltet ist,
        mit allem, was ClaudIA zum Zusammenfassen braucht (für die geplante Aufgabe).

        :return: Liste von dicts (id, name, kunde, fahrrad, status, pausengrund,
            termin, mechaniker, kunde_wartet, eskalation, positionen, eintraege,
            aktivitaeten, bisher)
        """
        auftraege = self.search(
            [
                ("ebh_ist_werkstatt", "=", True),
                ("ebh_werkstatt_status", "!=", "erledigt"),
            ],
            order="write_date desc",
        )
        status = dict(
            self._fields["ebh_werkstatt_status"]._description_selection(self.env)
        )
        ergebnis = []
        for a in auftraege:
            if len(ergebnis) >= limit:
                break
            if not a._ebh_braucht_zusammenfassung():
                continue
            ergebnis.append(
                {
                    "id": a.id,
                    "name": a.name,
                    "kunde": a.partner_id.display_name,
                    "fahrrad": a.ebh_fahrrad_id.display_name or "",
                    "status": status.get(a.ebh_werkstatt_status, ""),
                    "pausengrund": a.ebh_pausengrund_id.name or "",
                    "termin": a.ebh_werkstatt_tag and str(a.ebh_werkstatt_tag) or "",
                    "mechaniker": a.ebh_mechaniker_id.name or "",
                    "kunde_wartet": a.ebh_kunde_wartet,
                    "eskalation": a.ebh_eskalation,
                    "positionen": [
                        (z.name or "").strip().split("\n")[0]
                        or z.product_id.display_name
                        for z in a.order_line
                        if not z.display_type
                    ],
                    "eintraege": [
                        {
                            "datum": str(m.date),
                            "von": m.author_id.name or "",
                            "an_kunde": not m.subtype_id.internal,
                            "text": m.preview or "",
                        }
                        for m in a._ebh_eintraege()
                    ],
                    "aktivitaeten": [
                        {
                            "was": act.summary or act.activity_type_id.name or "",
                            "wer": act.user_id.name or "",
                            "faellig": str(act.date_deadline),
                            "notiz": act.note and str(act.note) or "",
                        }
                        for act in a.activity_ids
                    ],
                    "bisher": a.ebh_was_steht_an or "",
                }
            )
        return ergebnis

    def ebh_zusammenfassung_setzen(self, text, naechster_schritt=""):
        """KI-Zusammenfassung „Was steht an“ und „Nächster Schritt“ setzen.

        Ohne Feldänderungs-Protokoll, damit die Zusammenfassung nicht selbst als
        neue Änderung zählt.
        """
        self.ensure_one()
        self.with_context(mail_notrack=True).sudo().write(
            {
                "ebh_was_steht_an": (text or "").strip(),
                "ebh_naechster_schritt": (naechster_schritt or "").strip()[:120],
                "ebh_was_steht_an_zeit": fields.Datetime.now(),
            }
        )
        return True
