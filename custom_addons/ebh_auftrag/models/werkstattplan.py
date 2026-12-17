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

    # Die Spalten der Werkstatt-Tafel hängen an den Mechanikern: Bei Änderungen
    # den Ansichts-Zwischenspeicher leeren, sonst fehlen neue Spaltennamen.
    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        self.env.registry.clear_cache("templates")
        return res

    def write(self, vals):
        res = super().write(vals)
        if {"name", "active", "sequence"} & set(vals):
            self.env.registry.clear_cache("templates")
        return res

    def unlink(self):
        res = super().unlink()
        self.env.registry.clear_cache("templates")
        return res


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
    def ebh_tage(self, daten, mechaniker_id=False):
        """Belegung für einzelne Tage, z. B. für die Tagesköpfe der Tafel.

        :param daten: Liste von Tagen („JJJJ-MM-TT“)
        :return: {"JJJJ-MM-TT": {offen, belegt, kapazitaet, puffer}}
        """
        tage = sorted(fields.Date.to_date(d) for d in daten if d)
        if not tage:
            return {}
        spanne = (tage[-1] - tage[0]).days + 1
        alle = self.ebh_auslastung(tage[0], spanne, mechaniker_id)
        gesucht = {fields.Date.to_string(t) for t in tage}
        return {t.pop("datum"): t for t in alle if t["datum"] in gesucht}
