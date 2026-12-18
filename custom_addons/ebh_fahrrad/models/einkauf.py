# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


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

    @api.depends("zeile_ids.menge", "zeile_ids.grund", "schwelle")
    def _compute_zusammenfassung(self):
        for v in self:
            bedarf = sum(
                z.menge
                for z in v.zeile_ids
                if z.grund in ("rueckstand", "grundsortiment")
            )
            gesamt = sum(v.zeile_ids.mapped("menge"))
            teile = [_("Bedarf %s", bedarf), _("Vorschlag %s", gesamt)]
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
        heute = fields.Date.context_today(self)
        werte = []
        for p in produkte:
            o = offen.get(p.id, {"menge": 0, "auftraege": [], "seit": False})
            frei = p.qty_available + p.incoming_qty - o["menge"]
            basis = {
                "product_id": p.id,
                "bestand": p.qty_available,
                "bestellt": p.incoming_qty,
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
            if rueckstand:
                tage = (heute - o["seit"]).days if o["seit"] else 0
                basis.update(
                    menge=rueckstand,
                    grund="rueckstand",
                    info=_(
                        "%(auftraege)s, wartet seit %(tage)s Tagen",
                        auftraege=", ".join(o["auftraege"]),
                        tage=tage,
                    ),
                )
            fehlt = max(0, basis["soll"] - max(frei, 0))
            if fehlt:
                basis["menge"] += fehlt
                if not rueckstand:
                    basis["grund"] = "grundsortiment"
            werte.append(basis)
        # Auffüllen bis zur Schwelle – nur wenn es überhaupt Bedarf gibt
        schwelle = partner.commercial_partner_id.ebh_bestell_schwelle
        summe = sum(w["menge"] for w in werte)
        if schwelle and 0 < summe < schwelle:
            reihenfolge = sorted(
                werte,
                key=lambda w: (
                    not w["grundsortiment"],
                    w["frei"] + w["menge"],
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
        if not zeilen:
            raise UserError(_("Im Vorschlag steht keine Menge."))
        bestellung = self.env["purchase.order"].create(
            {
                "partner_id": self.partner_id.id,
                "order_line": [
                    fields.Command.create(
                        {"product_id": z.product_id.id, "product_qty": z.menge}
                    )
                    for z in zeilen
                ],
            }
        )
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
    kunden = fields.Float(string="Für Kunden", digits=(16, 0))
    frei = fields.Float(string="Frei", digits=(16, 0))
    soll = fields.Integer(string="Soll")
    verkauft = fields.Float(string="Verkauft 12 Mon.", digits=(16, 0))
    menge = fields.Integer(string="Bestellen")
    info = fields.Char(string="Hinweis")
