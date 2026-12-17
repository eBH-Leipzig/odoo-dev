# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import api, fields, models

GROESSEN = [("klein", "klein"), ("gross", "groß")]
PUNKTE = {"klein": 1, "gross": 2}


class EbhMechaniker(models.Model):
    """Wer in der Werkstatt arbeitet und wie viel an einem Tag reinpasst."""

    _name = "ebh.mechaniker"
    _description = "Mechaniker"
    _order = "sequence, name"

    name = fields.Char(required=True)
    user_id = fields.Many2one("res.users", string="Benutzer")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    punkte_pro_tag = fields.Integer(
        string="Punkte pro Tag",
        default=10,
        help="So viel schafft der Mechaniker an einem normalen Tag. "
        "Kleiner Auftrag = 1 Punkt, großer Auftrag = 2 Punkte.",
    )
    puffer_punkte = fields.Integer(
        string="Puffer",
        default=2,
        help="Punkte pro Tag, die bei der normalen Terminvergabe als voll gelten. "
        "Sie bleiben frei für „Kunde wartet“ und Aufträge, die nach einer "
        "Pause weiterlaufen.",
    )


class EbhWerkstattplan(models.AbstractModel):
    """Auslastung und Plan der Werkstatt (öffentlich, auch per API)."""

    _name = "ebh.werkstattplan"
    _description = "Werkstattplan"

    @api.model
    def _offene_tage(self, von, bis):
        """Tage, an denen laut Firmenkalender gearbeitet wird (ohne Betriebsferien)."""
        kalender = self.env.company.resource_calendar_id
        if not kalender:
            return {von + timedelta(days=i) for i in range((bis - von).days + 1)}
        tz = ZoneInfo(self.env.user.tz or "Europe/Berlin")
        start = datetime.combine(von, time.min, tzinfo=tz)
        ende = datetime.combine(bis + timedelta(days=1), time.min, tzinfo=tz)
        intervalle = kalender._work_intervals_batch(start, ende)[False]
        return {anfang.date() for anfang, _ende, _att in intervalle}

    @api.model
    def _auftraege_domain(self):
        return [("ebh_ist_werkstatt", "=", True), ("state", "!=", "cancel")]

    @api.model
    def ebh_auslastung(self, datum_von, tage=14, mechaniker_id=False, ohne_id=False):
        """Belegung je Tag.

        :param datum_von: erster Tag (Datum oder „JJJJ-MM-TT“)
        :param mechaniker_id: nur dieser Mechaniker, sonst alle zusammen
        :param ohne_id: Auftrag, der nicht mitgezählt wird (der gerade bearbeitete)
        :return: Liste von {datum, offen, belegt, kapazitaet, puffer}
        """
        von = fields.Date.to_date(datum_von)
        bis = von + timedelta(days=tage - 1)
        mechaniker = self.env["ebh.mechaniker"].search([])
        if mechaniker_id:
            mechaniker = mechaniker.filtered(lambda m: m.id == mechaniker_id)
        domain = self._auftraege_domain() + [
            ("ebh_werkstatt_tag", ">=", von),
            ("ebh_werkstatt_tag", "<=", bis),
        ]
        if mechaniker_id:
            domain.append(("ebh_mechaniker_id", "=", mechaniker_id))
        if ohne_id:
            domain.append(("id", "!=", ohne_id))
        belegt = {}
        for auftrag in self.env["sale.order"].search(domain):
            tag = auftrag.ebh_werkstatt_tag
            belegt[tag] = belegt.get(tag, 0) + auftrag.ebh_punkte
        offen = self._offene_tage(von, bis)
        kapazitaet = sum(mechaniker.mapped("punkte_pro_tag"))
        puffer = sum(mechaniker.mapped("puffer_punkte"))
        ergebnis = []
        for i in range(tage):
            tag = von + timedelta(days=i)
            ist_offen = tag in offen
            ergebnis.append(
                {
                    "datum": fields.Date.to_string(tag),
                    "offen": ist_offen,
                    "belegt": belegt.get(tag, 0),
                    "kapazitaet": kapazitaet if ist_offen else 0,
                    "puffer": puffer if ist_offen else 0,
                }
            )
        return ergebnis

    @api.model
    def _karte(self, auftrag):
        rad = auftrag.ebh_fahrrad_id
        return {
            "id": auftrag.id,
            "name": auftrag.name,
            "kunde": auftrag.partner_id.display_name or "",
            "rad": rad.display_name if rad else "",
            "groesse": auftrag.ebh_groesse,
            "punkte": auftrag.ebh_punkte,
            "art": auftrag.ebh_auftragsart,
            "status": auftrag.ebh_werkstatt_status or "",
            "status_text": dict(
                auftrag._fields["ebh_werkstatt_status"]._description_selection(self.env)
            ).get(auftrag.ebh_werkstatt_status, ""),
            "kunde_wartet": auftrag.ebh_kunde_wartet,
            "kann_weiter": auftrag.ebh_kann_weiter,
            "pausengrund": auftrag.ebh_pausengrund_id.name or "",
            "pausiert_tage": (
                (fields.Datetime.now() - auftrag.ebh_pausiert_seit).days
                if auftrag.ebh_pausiert_seit
                else False
            ),
            "mechaniker_id": auftrag.ebh_mechaniker_id.id,
            "positionen": ", ".join(
                auftrag.order_line.filtered(
                    lambda z: not z.display_type and z.product_id.type != "consu"
                ).mapped(lambda z: (z.name or z.product_id.name or "").split("\n")[0])
            )[:120],
        }

    @api.model
    def _sortieren(self, auftraege):
        return auftraege.sorted(
            lambda a: (not a.ebh_kann_weiter, not a.ebh_kunde_wartet, a.id)
        )

    @api.model
    def ebh_plan(self, datum_von, tage=7):
        """Daten für das Board: Block „Einplanen“ und Tage mit Mechaniker-Spalten."""
        von = fields.Date.to_date(datum_von)
        bis = von + timedelta(days=tage - 1)
        Auftrag = self.env["sale.order"]
        mechaniker = self.env["ebh.mechaniker"].search([])
        einplanen = Auftrag.search(
            self._auftraege_domain()
            + [
                ("ebh_werkstatt_tag", "=", False),
                ("ebh_werkstatt_status", "not in", ("abholbereit", "erledigt")),
            ]
        )
        geplant = Auftrag.search(
            self._auftraege_domain()
            + [
                ("ebh_werkstatt_tag", ">=", von),
                ("ebh_werkstatt_tag", "<=", bis),
            ]
        )
        offen = self._offene_tage(von, bis)
        spalten = [{"id": m.id, "name": m.name} for m in mechaniker]
        if geplant.filtered(lambda a: not a.ebh_mechaniker_id):
            spalten.append({"id": False, "name": "Ohne Mechaniker"})
        tage_daten = []
        for i in range(tage):
            tag = von + timedelta(days=i)
            am_tag = geplant.filtered(lambda a, tag=tag: a.ebh_werkstatt_tag == tag)
            zellen = []
            for spalte in spalten:
                m = mechaniker.filtered(lambda x, s=spalte: x.id == s["id"])
                auftraege = am_tag.filtered(
                    lambda a, s=spalte: a.ebh_mechaniker_id.id == s["id"]
                )
                zellen.append(
                    {
                        "mechaniker_id": spalte["id"],
                        "belegt": sum(auftraege.mapped("ebh_punkte")),
                        "kapazitaet": m.punkte_pro_tag if tag in offen else 0,
                        "puffer": m.puffer_punkte if tag in offen else 0,
                        "auftraege": [
                            self._karte(a) for a in self._sortieren(auftraege)
                        ],
                    }
                )
            tage_daten.append(
                {
                    "datum": fields.Date.to_string(tag),
                    "offen": tag in offen,
                    "belegt": sum(am_tag.mapped("ebh_punkte")),
                    "kapazitaet": (
                        sum(mechaniker.mapped("punkte_pro_tag")) if tag in offen else 0
                    ),
                    "zellen": zellen,
                }
            )
        return {
            "spalten": spalten,
            "einplanen": [self._karte(a) for a in self._sortieren(einplanen)],
            "tage": tage_daten,
        }
