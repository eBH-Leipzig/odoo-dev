# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
"""Eine Suche für alles (Agenda Punkt 14, „Suche wie in Cycly“).

Bruchstücke in beliebiger Reihenfolge („mar sch“ findet „Markus Schöneberger“),
Telefonnummern nach ein paar Ziffern (Leerzeichen, Striche, +49/0 egal), Umlaute
und Akzente egal. Ergebnis gemischt: Kunden mit ihren letzten Aufträgen darunter,
dann Aufträge (über Nummer, Referenz, Fallnummer, Rahmennummer), Räder, Artikel.
"""

import re
import unicodedata

from odoo import api, fields, models
from odoo.fields import Domain

UMLAUTE = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}


def text_vergleich(text):
    """Kleinbuchstaben ohne Akzente: „Schöneberger“ → „schoneberger“."""
    text = (text or "").lower().replace("ß", "ss")
    zerlegt = unicodedata.normalize("NFKD", text)
    return "".join(z for z in zerlegt if not unicodedata.combining(z))


def text_varianten(text):
    """Beide Schreibweisen, damit „scho“ und „schoe“ „Schöneberger“ finden."""
    text = (text or "").lower()
    ersetzt = text
    for umlaut, ersatz in UMLAUTE.items():
        ersetzt = ersetzt.replace(umlaut, ersatz)
    varianten = {text_vergleich(text), text_vergleich(ersetzt)}
    return " ".join(sorted(v for v in varianten if v))


def telefon_ziffern(text):
    """Nur Ziffern, deutsche Vorwahl als 0: „+49 176 1234“ → „01761234“."""
    text = (text or "").strip()
    ziffern = re.sub(r"\D", "", text)
    if ziffern.startswith("0049"):
        return "0" + ziffern[4:]
    if text.startswith("+49") or (text.startswith("49") and len(ziffern) > 9):
        return "0" + ziffern[2:]
    if text.startswith("+") or ziffern.startswith("00"):
        # Ausland: ohne führende Nullen, Ländervorwahl bleibt stehen
        return ziffern.lstrip("0")
    return ziffern


def euro(betrag):
    """1234.5 → „1.234,50 €“"""
    text = f"{betrag or 0:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} €"


def ist_telefon(text):
    """Sieht die Eingabe wie eine Telefonnummer (oder ein Teil davon) aus?"""
    rest = re.sub(r"[\s\-/().+]", "", text or "")
    return len(rest) >= 3 and rest.isdigit()


def bruchstuecke(text):
    """Eingabe in Suchstücke zerlegen. Eine ganze Telefonnummer mit Leerzeichen
    („0176 123 45“) bleibt ein Stück."""
    text = (text or "").strip()
    if not text:
        return []
    if ist_telefon(text):
        return [text]
    return [s for s in text.split() if s]


class ResPartner(models.Model):
    _inherit = "res.partner"

    ebh_suchtext = fields.Char(
        string="Suchtext",
        compute="_compute_ebh_suchtext",
        store=True,
        index="trigram",
        help="Name, Firma, Adresse, Mail, Telefon – vereinheitlicht für die Suche.",
    )

    @api.depends(
        "name",
        "parent_id.name",
        "street",
        "street2",
        "zip",
        "city",
        "email",
        "ref",
        "phone",
        "ebh_mobil",
    )
    def _compute_ebh_suchtext(self):
        for partner in self:
            teile = [
                partner.name,
                partner.parent_id.name,
                partner.street,
                partner.street2,
                partner.zip,
                partner.city,
                partner.email,
                partner.ref,
            ]
            text = text_varianten(" ".join(t for t in teile if t))
            nummern = [
                telefon_ziffern(n) for n in (partner.phone, partner.ebh_mobil) if n
            ]
            partner.ebh_suchtext = " ".join(t for t in [text, *nummern] if t) or False


class EbhSuche(models.AbstractModel):
    _name = "ebh.suche"
    _description = "Suche für alles"

    # --- Bedingungen je Suchstück -----------------------------------------

    @api.model
    def _ebh_partner_bedingung(self, stueck, feld="ebh_suchtext"):
        bedingung = Domain(feld, "ilike", text_vergleich(stueck))
        if ist_telefon(stueck):
            ziffern = telefon_ziffern(stueck)
            bedingung |= Domain(feld, "ilike", ziffern)
            # „176 123“ ohne 0 findet auch „0176 123…“
            roh = re.sub(r"\D", "", stueck)
            if roh != ziffern:
                bedingung |= Domain(feld, "ilike", roh)
        return bedingung

    @api.model
    def _ebh_alle(self, stuecke, bedingung_je_stueck):
        """Jedes Stück muss passen (UND), jedes Stück auf irgendein Feld (ODER)."""
        return Domain.AND([bedingung_je_stueck(s) for s in stuecke])

    @api.model
    def _ebh_auftrag_bedingung(self, stueck):
        bedingung = Domain.OR(
            [
                Domain("name", "ilike", stueck),
                Domain("client_order_ref", "ilike", stueck),
                Domain("ebh_fallnummer", "ilike", stueck),
                Domain(
                    "ebh_fahrrad_id.rahmennummer_vergleich",
                    "ilike",
                    re.sub(r"[\W_]", "", stueck).upper() or stueck,
                ),
            ]
        )
        return bedingung

    @api.model
    def _ebh_rad_bedingung(self, stueck):
        return Domain.OR(
            [
                Domain(
                    "rahmennummer_vergleich",
                    "ilike",
                    re.sub(r"[\W_]", "", stueck).upper() or stueck,
                ),
                Domain("zusatznummer", "ilike", stueck),
                Domain("ebh_nummer", "ilike", stueck),
                Domain("bezeichnung", "ilike", stueck),
                Domain("modell_id.name", "ilike", stueck),
                Domain("marke_id.name", "ilike", stueck),
            ]
        )

    @api.model
    def _ebh_artikel_bedingung(self, stueck):
        return Domain.OR(
            [
                Domain("name", "ilike", stueck),
                Domain("default_code", "ilike", stueck),
                Domain("barcode", "ilike", stueck),
            ]
        )

    # --- Darstellung --------------------------------------------------------

    @api.model
    def _ebh_auftrag_zeile(self, auftrag):
        status = ""
        if auftrag.ebh_ist_werkstatt and auftrag.ebh_werkstatt_status:
            status = dict(
                auftrag._fields["ebh_werkstatt_status"]._description_selection(self.env)
            )[auftrag.ebh_werkstatt_status]
        else:
            status = dict(auftrag._fields["state"]._description_selection(self.env))[
                auftrag.state
            ]
        datum = fields.Date.to_date(auftrag.date_order)
        teile = [
            datum.strftime("%d.%m.%Y") if datum else "",
            status,
            euro(auftrag.amount_total),
            auftrag.ebh_fahrrad_id.display_name or "",
        ]
        return {
            "id": auftrag.id,
            "name": auftrag.name,
            "zeile": " · ".join(t for t in teile if t),
            "kunde": auftrag.partner_id.display_name,
        }

    @api.model
    def _ebh_kunde_zeile(self, partner):
        adresse = ", ".join(
            t
            for t in [
                partner.street,
                " ".join(filter(None, [partner.zip, partner.city])),
            ]
            if t
        )
        telefon = " / ".join(t for t in [partner.ebh_mobil, partner.phone] if t)
        art = dict(partner._fields["ebh_kontaktart"]._description_selection(self.env))
        return {
            "id": partner.id,
            "name": partner.display_name,
            "zeile": " · ".join(t for t in [adresse, telefon, partner.email] if t),
            "art": art.get(partner.ebh_kontaktart, ""),
            "lieferant": partner.ebh_kontaktart != "kunde",
        }

    # --- Öffentliche Methode -----------------------------------------------

    @api.model
    def ebh_suchen(self, text, limit=8, auftraege_je_kunde=3):
        """Eine Suche für alles. Öffentlich (Suchfeld oben, ClaudIA per JSON-RPC).

        :param text: Eingabe, Bruchstücke in beliebiger Reihenfolge
        :return: dict mit ``kunden`` (je mit ``auftraege`` und ``weitere``),
            ``auftraege``, ``raeder``, ``artikel``; jede Zeile mit ``id``,
            ``name``, ``zeile``.
        """
        leer = {"kunden": [], "auftraege": [], "raeder": [], "artikel": []}
        stuecke = bruchstuecke(text)
        # Ein einzelnes Zeichen bringt nur Rauschen
        if not stuecke or sum(len(s) for s in stuecke) < 2:
            return leer

        Partner = self.env["res.partner"]
        Auftrag = self.env["sale.order"]

        kunden = Partner.search(
            self._ebh_alle(stuecke, self._ebh_partner_bedingung),
            limit=limit,
            order="ebh_kontaktart, name",
        )
        ergebnis = dict(leer)
        gezeigt = Auftrag
        for kunde in kunden:
            zeile = self._ebh_kunde_zeile(kunde)
            firma = kunde.commercial_partner_id
            seine = Domain("partner_id", "child_of", firma.id)
            # Offene zuerst, dann die neuesten
            offen = Auftrag.search(
                seine
                & Domain("state", "!=", "cancel")
                & Domain("ebh_werkstatt_status", "not in", ["erledigt"])
                & Domain("invoice_status", "!=", "invoiced"),
                order="date_order desc",
                limit=auftraege_je_kunde,
            )
            rest = auftraege_je_kunde - len(offen)
            neueste = (
                Auftrag.search(
                    seine & Domain("id", "not in", offen.ids),
                    order="date_order desc",
                    limit=rest,
                )
                if rest > 0
                else Auftrag
            )
            liste = offen | neueste
            gezeigt |= liste
            zeile["auftraege"] = [self._ebh_auftrag_zeile(a) for a in liste]
            zeile["weitere"] = max(0, Auftrag.search_count(seine) - len(liste))
            ergebnis["kunden"].append(zeile)

        auftraege = Auftrag.search(
            self._ebh_alle(stuecke, self._ebh_auftrag_bedingung)
            & Domain("id", "not in", gezeigt.ids),
            order="date_order desc",
            limit=limit,
        )
        ergebnis["auftraege"] = [self._ebh_auftrag_zeile(a) for a in auftraege]

        raeder = self.env["ebh.fahrrad"].search(
            self._ebh_alle(stuecke, self._ebh_rad_bedingung), limit=limit
        )
        ergebnis["raeder"] = [
            {
                "id": rad.id,
                "name": rad.display_name,
                "zeile": " · ".join(
                    t
                    for t in [
                        rad.rahmennummer,
                        rad.ebh_nummer,
                        rad.partner_id.display_name,
                    ]
                    if t
                ),
            }
            for rad in raeder
        ]

        artikel = self.env["product.product"].search(
            self._ebh_alle(stuecke, self._ebh_artikel_bedingung), limit=limit
        )
        ergebnis["artikel"] = [
            {
                "id": a.id,
                "name": a.display_name,
                "zeile": " · ".join(
                    t
                    for t in [
                        a.categ_id.display_name,
                        euro(a.lst_price) if a.lst_price else "",
                    ]
                    if t
                ),
            }
            for a in artikel
        ]
        return ergebnis
