# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Domain


class ProductProduct(models.Model):
    _inherit = "product.product"

    ebh_grundsortiment = fields.Boolean(
        string="Grundsortiment",
        help="Soll immer im Laden/Außenlager stehen. Fehlt es, kommt es in den "
        "Bestellvorschlag.",
    )
    ebh_sollmenge = fields.Integer(
        string="Sollmenge",
        default=1,
        help="So viele Räder dieser Variante sollen da sein (Grundsortiment).",
    )

    @api.model
    def _ebh_ohne_versteckte(self, domain):
        """Auswahllisten ohne Artikel aus ausgeblendeten Kategorien."""
        if self.env.context.get("ebh_alle_artikel"):
            return domain
        Kategorie = self.env["product.category"]
        versteckt = Kategorie.search([("ebh_in_suche_ausblenden", "=", True)])
        if not versteckt:
            return domain
        versteckt = Kategorie.search([("id", "child_of", versteckt.ids)])
        return Domain(domain or Domain.TRUE) & (
            Domain("categ_id", "=", False) | Domain("categ_id", "not in", versteckt.ids)
        )

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        return super().name_search(
            name, self._ebh_ohne_versteckte(domain), operator, limit
        )

    def _ebh_billiger_bei(self, partner, preis, menge=1.0, waehrung=None):
        """Günstigerer Lieferant als `partner` zum Preis `preis`? → Text oder "".

        Nur ein Hinweis, keine EK-Optimierung: gültige Lieferanten-Einträge
        (Datum, Mindestmenge), Preis nach Rabatt, in der Währung der Bestellung.
        """
        self.ensure_one()
        firma = self.env.company
        waehrung = waehrung or firma.currency_id
        heute = fields.Date.context_today(self)
        eigener = partner.commercial_partner_id if partner else partner
        bester = None
        for info in self._prepare_sellers():
            if eigener and info.partner_id.commercial_partner_id == eigener:
                continue
            if info.date_start and info.date_start > heute:
                continue
            if info.date_end and info.date_end < heute:
                continue
            if info.min_qty and info.min_qty > menge:
                continue
            ek = info.currency_id._convert(
                info.price_discounted, waehrung, firma, heute
            )
            if not ek:
                continue
            if bester is None or ek < bester[1]:
                bester = (info.partner_id, ek)
        if bester and bester[1] < preis - 0.005:
            return _(
                "Billiger bei %(lieferant)s: %(preis)s",
                lieferant=bester[0].commercial_partner_id.display_name,
                preis=f"{bester[1]:.2f} {waehrung.symbol}".replace(".", ","),
            )
        return ""


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        return super().name_search(
            name,
            self.env["product.product"]._ebh_ohne_versteckte(domain),
            operator,
            limit,
        )


class ResPartner(models.Model):
    _inherit = "res.partner"

    ebh_bestell_schwelle = fields.Integer(
        string="Räder pro Bestellung",
        help="Ab so vielen Rädern lohnt eine Bestellung (Versandkosten, Rabatt). "
        "Der Bestellvorschlag füllt bis dahin auf. 0 = keine Schwelle.",
    )
    ebh_bestell_hinweis = fields.Char(
        string="Bestellhinweis",
        help="Kurz, z. B. „Versandkosten bis 4 Räder“ oder „Rabatt ab 10“.",
    )
    # Nachbestellen bei Auftrag: alles für einen Lieferanten sammelt sich in
    # EINER offenen Anfrage, bis jemand bestellt (statt je Kundenauftrag eine).
    group_rfq = fields.Selection(default="all")


GRUENDE = [
    ("rueckstand", "Kunde wartet"),
    ("grundsortiment", "Grundsortiment fehlt"),
    ("auffuellen", "Auffüllen bis Schwelle"),
    ("kein", "–"),
]


class EbhBestellvorschlag(models.TransientModel):
    """Bestellvorschlag Räder je Lieferant.

    Reihenfolge: Kunde wartet → Grundsortiment fehlt → Auffüllen bis zur
    Schwelle des Lieferanten (Grundsortiment zuerst, dann was sich gut
    verkauft). Entscheidung und Mengen bleiben beim Menschen.
    """

    _name = "ebh.bestellvorschlag"
    _description = "Bestellvorschlag Räder"

    partner_id = fields.Many2one(
        "res.partner", string="Lieferant", required=True, ondelete="cascade"
    )
    schwelle = fields.Integer(related="partner_id.ebh_bestell_schwelle")
    hinweis = fields.Char(related="partner_id.ebh_bestell_hinweis")
    zeile_ids = fields.One2many(
        "ebh.bestellvorschlag.zeile", "vorschlag_id", string="Vorschlag"
    )
    zusammenfassung = fields.Char(compute="_compute_zusammenfassung")
    anfrage_id = fields.Many2one(
        "purchase.order",
        string="Offene Anfrage",
        compute="_compute_anfrage_id",
        help="Hierhin sammelt Odoo Räder aus Kundenaufträgen. „Bestellung "
        "anlegen“ ergänzt diese Anfrage.",
    )

    @api.depends("partner_id")
    def _compute_display_name(self):
        for v in self:
            v.display_name = _("Bestellvorschlag")

    @api.depends("partner_id")
    def _compute_anfrage_id(self):
        for v in self:
            v.anfrage_id = self._ebh_offene_anfrage(v.partner_id)

    @api.model
    def _ebh_offene_anfrage(self, partner):
        if not partner:
            return self.env["purchase.order"]
        return self.env["purchase.order"].search(
            [
                ("partner_id", "=", partner.commercial_partner_id.id),
                ("state", "in", ("draft", "sent")),
                ("company_id", "=", self.env.company.id),
            ],
            order="id desc",
            limit=1,
        )

    @api.depends("zeile_ids.menge", "zeile_ids.anfrage", "schwelle")
    def _compute_zusammenfassung(self):
        for v in self:
            in_anfrage = sum(v.zeile_ids.mapped("anfrage"))
            dazu = sum(v.zeile_ids.mapped("menge"))
            teile = [
                _("In Anfrage %s", int(in_anfrage)),
                _("Dazu %s", dazu),
                _("Zusammen %s", int(in_anfrage) + dazu),
            ]
            if v.schwelle:
                teile.append(_("Schwelle %s", v.schwelle))
            v.zusammenfassung = " · ".join(teile)

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        self.zeile_ids = [fields.Command.clear()] + [
            fields.Command.create(werte)
            for werte in self._ebh_vorschlag_berechnen(self.partner_id)
        ]

    @api.model
    def _ebh_raeder_des_lieferanten(self, partner):
        infos = self.env["product.supplierinfo"].search(
            [("partner_id", "=", partner.commercial_partner_id.id)]
        )
        produkte = (
            infos.product_id
            | infos.filtered(
                lambda i: not i.product_id
            ).product_tmpl_id.product_variant_ids
        )
        return produkte.filtered(
            lambda p: p.active
            and p.is_storable
            and p.categ_id
            and p.categ_id.ebh_ist_fahrrad()
        )

    @api.model
    def _ebh_vorschlag_berechnen(self, partner):
        """Liste von Zeilen-Werten (auch für ClaudIA per JSON-RPC nutzbar)."""
        if not partner:
            return []
        produkte = self._ebh_raeder_des_lieferanten(partner)
        if not produkte:
            return []
        # offene Kundenaufträge je Variante
        offen = {}
        zeilen = self.env["sale.order.line"].search(
            [("product_id", "in", produkte.ids), ("state", "=", "sale")]
        )
        for z in zeilen:
            rest = z.product_uom_qty - z.qty_delivered
            if rest <= 0:
                continue
            eintrag = offen.setdefault(
                z.product_id.id, {"menge": 0, "auftraege": [], "seit": False}
            )
            eintrag["menge"] += rest
            eintrag["auftraege"].append(z.order_id.name)
            datum = z.order_id.date_order.date()
            if not eintrag["seit"] or datum < eintrag["seit"]:
                eintrag["seit"] = datum
        # Verkäufe der letzten 12 Monate (zum Auffüllen)
        seit = fields.Datetime.now() - timedelta(days=365)
        verkauf = {
            produkt.id: menge
            for produkt, menge in self.env["sale.order.line"]._read_group(
                [
                    ("product_id", "in", produkte.ids),
                    ("state", "=", "sale"),
                    ("order_id.date_order", ">=", seit),
                ],
                ["product_id"],
                ["qty_delivered:sum"],
            )
        }
        # Offene Anfragen (Entwürfe) beim Lieferanten – dort sammelt Odoo
        # Räder aus Kundenaufträgen (Nachbestellen bei Auftrag)
        anfrage = {}
        for z in self.env["purchase.order.line"].search(
            [
                ("product_id", "in", produkte.ids),
                ("order_id.state", "in", ("draft", "sent")),
                ("order_id.partner_id", "=", partner.commercial_partner_id.id),
            ]
        ):
            anfrage[z.product_id.id] = anfrage.get(z.product_id.id, 0) + z.product_qty
        heute = fields.Date.context_today(self)
        werte = []
        for p in produkte:
            o = offen.get(p.id, {"menge": 0, "auftraege": [], "seit": False})
            in_anfrage = anfrage.get(p.id, 0)
            frei = p.qty_available + p.incoming_qty + in_anfrage - o["menge"]
            basis = {
                "product_id": p.id,
                "bestand": p.qty_available,
                "bestellt": p.incoming_qty,
                "anfrage": in_anfrage,
                "kunden": o["menge"],
                "frei": frei,
                "soll": p.ebh_sollmenge if p.ebh_grundsortiment else 0,
                "grundsortiment": p.ebh_grundsortiment,
                "verkauft": verkauf.get(p.id, 0),
                "menge": 0,
                "grund": "kein",
                "info": "",
            }
            rueckstand = max(0, -frei)
            if o["menge"] > p.qty_available + p.incoming_qty:
                # Kunde wartet auf ein Rad, das noch nicht bestellt ist
                tage = (heute - o["seit"]).days if o["seit"] else 0
                wartet = (
                    _("wartet seit heute")
                    if tage == 0
                    else _("wartet seit %s Tagen", tage)
                )
                basis.update(
                    menge=rueckstand,
                    grund="rueckstand",
                    info=", ".join(o["auftraege"])
                    + " "
                    + wartet
                    + (_(" (in der Anfrage)") if in_anfrage else ""),
                )
            fehlt = max(0, basis["soll"] - max(frei, 0))
            if fehlt:
                basis["menge"] += fehlt
                if basis["grund"] == "kein":
                    basis["grund"] = "grundsortiment"
            eigen = p._select_seller(partner_id=partner.commercial_partner_id)
            billiger = (
                p._ebh_billiger_bei(partner, eigen.price_discounted) if eigen else ""
            )
            if billiger:
                basis["info"] = " · ".join(t for t in (basis["info"], billiger) if t)
            werte.append(basis)
        # Auffüllen bis zur Schwelle – nur wenn es überhaupt etwas zu bestellen gibt
        schwelle = partner.commercial_partner_id.ebh_bestell_schwelle
        summe = sum(w["menge"] + w["anfrage"] for w in werte)
        if schwelle and 0 < summe < schwelle:
            reihenfolge = sorted(
                werte,
                key=lambda w: (
                    not w["grundsortiment"],
                    w["frei"] + w["menge"],  # wovon am wenigsten da ist
                    -w["verkauft"],
                ),
            )
            i = 0
            while summe < schwelle and reihenfolge:
                w = reihenfolge[i % len(reihenfolge)]
                w["menge"] += 1
                if w["grund"] == "kein":
                    w["grund"] = "auffuellen"
                summe += 1
                i += 1
        reihen = {"rueckstand": 0, "grundsortiment": 1, "auffuellen": 2, "kein": 3}
        werte.sort(key=lambda w: (reihen[w["grund"]], -w["verkauft"]))
        return werte

    @api.model
    def ebh_bestellvorschlag(self, partner_id):
        """Für ClaudIA: Vorschlag eines Lieferanten als Liste (nur lesen)."""
        partner = self.env["res.partner"].browse(partner_id).exists()
        ergebnis = []
        for w in self._ebh_vorschlag_berechnen(partner):
            produkt = self.env["product.product"].browse(w["product_id"])
            ergebnis.append(dict(w, artikel=produkt.display_name))
        return {
            "lieferant": partner.display_name,
            "schwelle": partner.ebh_bestell_schwelle,
            "hinweis": partner.ebh_bestell_hinweis or "",
            "zeilen": ergebnis,
        }

    def ebh_bestellung_anlegen(self):
        self.ensure_one()
        zeilen = self.zeile_ids.filtered(lambda z: z.menge > 0)
        bestellung = self._ebh_offene_anfrage(self.partner_id)
        if not zeilen and not bestellung:
            raise UserError(_("Im Vorschlag steht keine Menge."))
        if not bestellung:
            bestellung = self.env["purchase.order"].create(
                {"partner_id": self.partner_id.commercial_partner_id.id}
            )
        for z in zeilen:
            vorhanden = bestellung.order_line.filtered(
                lambda x, p=z.product_id: x.product_id == p and not x.display_type
            )[:1]
            if vorhanden:
                vorhanden.product_qty += z.menge
            else:
                bestellung.order_line = [
                    fields.Command.create(
                        {"product_id": z.product_id.id, "product_qty": z.menge}
                    )
                ]
        return {
            "type": "ir.actions.act_window",
            "res_model": "purchase.order",
            "res_id": bestellung.id,
            "views": [[False, "form"]],
            "target": "current",
        }


class EbhBestellvorschlagZeile(models.TransientModel):
    _name = "ebh.bestellvorschlag.zeile"
    _description = "Bestellvorschlag Räder – Zeile"
    _order = "id"

    vorschlag_id = fields.Many2one(
        "ebh.bestellvorschlag", required=True, ondelete="cascade"
    )
    product_id = fields.Many2one("product.product", string="Rad", required=True)
    grund = fields.Selection(GRUENDE, string="Grund", default="kein")
    grundsortiment = fields.Boolean(string="Grundsort.")
    bestand = fields.Float(string="Im Lager", digits=(16, 0))
    bestellt = fields.Float(string="Unterwegs", digits=(16, 0))
    anfrage = fields.Float(string="In Anfrage", digits=(16, 0))
    kunden = fields.Float(string="Für Kunden", digits=(16, 0))
    frei = fields.Float(string="Frei", digits=(16, 0))
    soll = fields.Integer(string="Soll")
    verkauft = fields.Float(string="Verkauft 12 Mon.", digits=(16, 0))
    menge = fields.Integer(string="Bestellen")
    info = fields.Char(string="Hinweis")


class StockMove(models.Model):
    _inherit = "stock.move"

    def _prepare_procurement_values(self):
        """Lieferant aus der Auftragsposition (z. B. Veloconnect-Suche) mitgeben."""
        werte = super()._prepare_procurement_values()
        lieferant = self.sale_line_id.ebh_lieferant_id
        if lieferant:
            werte["procurement_partner"] = lieferant.commercial_partner_id
        return werte

    def _prepare_procurement_qty(self):
        """Nachbestellen bei Auftrag: auch das Außenlager zählt als „da“.

        Odoo schaut nur in den Lagerort der Lieferung (Laden). Steht das Rad im
        Außenlager, wird nichts bestellt – es wird umgelagert. Artikel ohne
        Lieferant werden nicht nachbestellt (sonst bricht der Auftrag ab).
        """
        mengen = super()._prepare_procurement_qty()
        verbraucht = {}
        ergebnis = []
        for move, menge in zip(self, mengen):
            mtso = menge > 0 and move.rule_id.procure_method == "mts_else_mto"
            if mtso and move.sale_line_id:
                # Schon von Hand für diesen Auftrag bestellt (Bestellung mit
                # „Für Auftrag“) → nicht noch einmal anfragen
                schon = sum(
                    self.env["purchase.order.line"]
                    .search(
                        [
                            ("sale_line_id", "=", move.sale_line_id.id),
                            ("state", "!=", "cancel"),
                        ]
                    )
                    .mapped("product_qty")
                )
                menge = max(0, menge - schon)
                mtso = menge > 0
            if mtso and not (
                move.product_id.seller_ids or move.product_id._has_confirmed_purchase()
            ):
                menge = 0
            elif mtso and move.product_id.is_storable:
                andere = (
                    self.env["stock.warehouse"]
                    .search([("company_id", "=", move.company_id.id)])
                    .lot_stock_id.filtered(
                        lambda loc, m=move: not loc._child_of(m.location_id)
                        and not m.location_id._child_of(loc)
                    )
                )
                frei = sum(
                    move.product_id.with_context(location=loc.id).free_qty
                    for loc in andere
                ) - verbraucht.get(move.product_id.id, 0)
                nehmen = min(menge, max(frei, 0))
                verbraucht[move.product_id.id] = (
                    verbraucht.get(move.product_id.id, 0) + nehmen
                )
                menge -= nehmen
            ergebnis.append(menge)
        return ergebnis


class PurchaseOrderLine(models.Model):
    """Bestellposition „Für Auftrag“: Teil für einen (Werkstatt-)Auftrag bestellen.

    Steht der Artikel im Auftrag schon, wird die Position damit verknüpft;
    sonst wird er im Auftrag nachgetragen. Beim Einbuchen wird er dann für
    den Kunden reserviert.
    """

    _inherit = "purchase.order.line"

    ebh_billiger = fields.Char(
        string="Billiger bei",
        compute="_compute_ebh_billiger",
        help="Hinweis, wenn ein anderer Lieferant den Artikel günstiger führt "
        "(laut Lieferanten-Einträgen am Artikel).",
    )
    ebh_auftrag_id = fields.Many2one(
        "sale.order",
        string="Für Auftrag",
        compute="_compute_ebh_auftrag_id",
        store=True,
        readonly=False,
        index="btree_not_null",
        domain="[('state', '!=', 'cancel'), ('invoice_status', '!=', 'invoiced')]"
        " + ([('partner_id', 'child_of', ebh_kunde_id)] if ebh_kunde_id else [])",
        help="Kundenauftrag, für den das Teil bestellt wird. Fehlt der Artikel "
        "dort, trägt Odoo ihn nach. Suche auch nach Kundenname.",
    )
    ebh_kunde_id = fields.Many2one(
        "res.partner",
        string="Kunde",
        compute="_compute_ebh_kunde_id",
        store=True,
        readonly=False,
        help="Erst den Kunden wählen – dann zeigt „Für Auftrag“ nur seine "
        "offenen Aufträge (ohne Rechnung).",
    )

    @api.depends("sale_line_id")
    @api.depends("product_id", "price_unit", "discount", "product_qty", "partner_id")
    def _compute_ebh_billiger(self):
        for zeile in self:
            if not zeile.product_id or zeile.display_type:
                zeile.ebh_billiger = False
                continue
            netto = zeile.price_unit * (1 - (zeile.discount or 0) / 100)
            zeile.ebh_billiger = (
                zeile.product_id._ebh_billiger_bei(
                    zeile.order_id.partner_id,
                    netto,
                    zeile.product_qty or 1,
                    zeile.order_id.currency_id,
                )
                or False
            )

    def _compute_ebh_auftrag_id(self):
        for zeile in self:
            if zeile.sale_line_id:
                zeile.ebh_auftrag_id = zeile.sale_line_id.order_id

    @api.depends("ebh_auftrag_id")
    def _compute_ebh_kunde_id(self):
        for zeile in self:
            if zeile.ebh_auftrag_id:
                zeile.ebh_kunde_id = zeile.ebh_auftrag_id.partner_id

    @api.onchange("ebh_kunde_id")
    def _onchange_ebh_kunde_id(self):
        """Kunde gewählt: hat er genau einen offenen Auftrag, gleich nehmen."""
        if not self.ebh_kunde_id:
            return
        if self.ebh_auftrag_id.partner_id.commercial_partner_id == (
            self.ebh_kunde_id.commercial_partner_id
        ):
            return
        offen = self.env["sale.order"].search(
            [
                ("partner_id", "child_of", self.ebh_kunde_id.commercial_partner_id.id),
                ("state", "!=", "cancel"),
                ("invoice_status", "!=", "invoiced"),
            ],
            limit=2,
        )
        self.ebh_auftrag_id = offen if len(offen) == 1 else False

    @api.model_create_multi
    def create(self, vals_list):
        zeilen = super().create(vals_list)
        zeilen._ebh_mit_auftrag_verbinden()
        return zeilen

    def write(self, vals):
        res = super().write(vals)
        if "ebh_auftrag_id" in vals or "product_id" in vals:
            self._ebh_mit_auftrag_verbinden()
        return res

    def _ebh_mit_auftrag_verbinden(self):
        for zeile in self:
            auftrag = zeile.ebh_auftrag_id
            if (
                not auftrag
                or not zeile.product_id
                or zeile.display_type
                or zeile.sale_line_id.order_id == auftrag
            ):
                continue
            schon_verknuepft = self.search(
                [("sale_line_id.order_id", "=", auftrag.id), ("id", "!=", zeile.id)]
            ).sale_line_id
            passend = auftrag.order_line.filtered(
                lambda z, p=zeile.product_id: z.product_id == p and not z.display_type
            )
            kunden_zeile = (passend - schon_verknuepft)[:1] or passend[:1]
            neu = not kunden_zeile
            if neu:
                kunden_zeile = (
                    self.env["sale.order.line"]
                    .with_context(skip_procurement=True)
                    .create(
                        {
                            "order_id": auftrag.id,
                            "product_id": zeile.product_id.id,
                            "product_uom_qty": zeile.product_qty,
                        }
                    )
                    .with_context(skip_procurement=False)
                )
            zeile.sale_line_id = kunden_zeile
            if neu and auftrag.state == "sale":
                # Lieferung für den Kunden anlegen; nachbestellt wird nichts,
                # weil diese Position schon bestellt ist (siehe StockMove)
                kunden_zeile._action_launch_stock_rule()
            auftrag.message_post(
                body=_(
                    "%(artikel)s wird bestellt mit %(bestellung)s%(neu)s.",
                    artikel=zeile.product_id.display_name,
                    bestellung=zeile.order_id.name,
                    neu=_(" (im Auftrag nachgetragen)") if neu else "",
                ),
                message_type="comment",
                subtype_xmlid="mail.mt_note",
            )


class SaleOrderLineLieferant(models.Model):
    """Lieferant je Auftragsposition: wohin die Nachbestellung geht.

    Leer = Odoo wählt selbst (günstigster EK, dann Reihenfolge am Artikel).
    Gesetzt z. B. vom Veloconnect-Dialog: der Lieferant, bei dem gesucht wurde.
    """

    _inherit = "sale.order.line"

    ebh_lieferant_auswahl_ids = fields.Many2many(
        "res.partner", compute="_compute_ebh_lieferant_auswahl_ids"
    )
    ebh_lieferant_id = fields.Many2one(
        "res.partner",
        string="Lieferant",
        copy=False,
        domain="[('id', 'in', ebh_lieferant_auswahl_ids)]",
        help="Bei wem nachbestellt wird, wenn der Artikel fehlt. Leer = der "
        "günstigste Lieferant am Artikel.",
    )

    @api.depends("product_id")
    def _compute_ebh_lieferant_auswahl_ids(self):
        for zeile in self:
            zeile.ebh_lieferant_auswahl_ids = (
                zeile.product_id.seller_ids.partner_id.commercial_partner_id
            )

    @api.onchange("product_id")
    def _onchange_product_id_ebh_lieferant(self):
        if (
            self.ebh_lieferant_id
            and self.ebh_lieferant_id not in self.ebh_lieferant_auswahl_ids
        ):
            self.ebh_lieferant_id = False
