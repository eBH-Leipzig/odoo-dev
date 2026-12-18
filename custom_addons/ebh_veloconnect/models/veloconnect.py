# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
"""Veloconnect-Client (XML-POST, Veloconnect 1.x).

Nur das, was wir brauchen: GetProfile (Verbindung prüfen), GetItemDetails
(Artikel per Artikelnummer des Lieferanten) und TextSearch (Suche über EAN,
Herstellernummer, Bezeichnung …). Bestellen folgt später.

Antworten werden über lokale Elementnamen gelesen: Lieferanten nutzen
verschiedene Versionen der Namensräume (profile-1.1 … 1.6, catalog-1.5 …).
"""

import logging
from decimal import Decimal, InvalidOperation

import requests
from lxml import etree
from lxml.builder import ElementMaker

_logger = logging.getLogger(__name__)

NS = {
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-1.0",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-1.0",
    "vco": "urn:veloconnect:order-1.1",
    "vcp": "urn:veloconnect:profile-1.1",
    "vct": "urn:veloconnect:transaction-1.0",
    "vcc": "urn:veloconnect:catalog-1.5",
}
VCO = ElementMaker(namespace=NS["vco"], nsmap=NS)
VCC = ElementMaker(namespace=NS["vcc"], nsmap=NS)
VCT = ElementMaker(namespace=NS["vct"], nsmap=NS)
CAC = ElementMaker(namespace=NS["cac"])
CBC = ElementMaker(namespace=NS["cbc"])

FEHLER = {
    "404": "Anfrage wird vom Lieferanten nicht unterstützt",
    "405": "Falsche Anfrage",
    "410": "Benutzer unbekannt",
    "411": "Anmeldung fehlgeschlagen (Benutzer/Passwort)",
    "415": "Artikelnummer unbekannt",
    "500": "Interner Fehler beim Lieferanten",
}

VERFUEGBARKEIT = {
    "available": "lieferbar",
    "partially_available": "teilweise lieferbar",
    "expecting_delivery": "im Zulauf",
    "not_available": "nicht lieferbar",
}

# Mehr Treffer zeigen wir nicht: dann lieber genauer suchen.
MAX_TREFFER = 20


class VeloconnectFehler(Exception):
    """Fehler mit lesbarem deutschem Text."""

    def __init__(self, text, code=""):
        super().__init__(text)
        self.code = code


class ArtikelUnbekannt(VeloconnectFehler):
    """Die Eingabe ist beim Lieferanten keine Artikelnummer (dann wird gesucht)."""


def _dezimal(text):
    try:
        return float(Decimal((text or "").strip())) if text else 0.0
    except InvalidOperation:
        return 0.0


def _name(knoten):
    return etree.QName(knoten).localname if isinstance(knoten.tag, str) else ""


def _kinder(knoten, name):
    return [k for k in (knoten if knoten is not None else []) if _name(k) == name]


def _kind(knoten, name):
    gefunden = _kinder(knoten, name)
    return gefunden[0] if gefunden else None


def _pfad(knoten, *namen):
    """Text entlang lokaler Namen: _pfad(item, "BasePrice", "PriceAmount")."""
    for name in namen:
        knoten = _kind(knoten, name)
    return ((knoten.text if knoten is not None else "") or "").strip()


def _alle(knoten, name):
    return knoten.xpath(f".//*[local-name()='{name}']")


def _erster_text(knoten, name):
    gefunden = _alle(knoten, name)
    return ((gefunden[0].text or "").strip()) if gefunden else ""


def normalisieren(nummer):
    """Für den Vergleich von Nummern: nur Buchstaben/Ziffern, groß."""
    return "".join(z for z in (nummer or "").upper() if z.isalnum())


def artikel_aus_xml(item, verfuegbar=None, nummer=""):
    """cac:Item (+ vco:Availability) → dict mit unseren Feldern."""
    ean = ""
    for kennung in _kinder(item, "StandardItemIdentification"):
        id_ = _kind(kennung, "ID")
        if id_ is not None and "13" in (id_.get("identificationSchemeID") or "13"):
            ean = (id_.text or "").strip()
            break
    bezeichnung = " ".join(
        (_pfad(item, "Description") or _pfad(item, "Name") or nummer)
        .replace("&nbsp;", " ")
        .split()
    )
    code = _pfad(verfuegbar, "Code")
    return {
        "nummer": _pfad(item, "SellersItemIdentification", "ID") or nummer,
        "bezeichnung": bezeichnung[:200],
        "ean": ean,
        "herstellernummer": _pfad(item, "ManufacturersItemIdentification", "ID"),
        "ek": _dezimal(_pfad(item, "BasePrice", "PriceAmount")),
        "uvp": _dezimal(_pfad(item, "RecommendedRetailPrice", "PriceAmount")),
        "hersteller": _pfad(
            item, "ManufacturersItemIdentification", "IssuerParty", "PartyName", "Name"
        ),
        "verfuegbarkeit": VERFUEGBARKEIT.get(code, code or "unbekannt"),
        "menge_lieferbar": _dezimal(_pfad(verfuegbar, "AvailableQuantity")),
        "lieferdatum": _pfad(verfuegbar, "ExpectedDeliveryDate"),
    }


class VeloconnectClient:
    def __init__(self, url, benutzer, passwort, test=False, timeout=20):
        if not (url and benutzer and passwort):
            raise VeloconnectFehler(
                "Veloconnect-Adresse, Benutzer oder Passwort fehlt."
            )
        self.url = url
        self.benutzer = benutzer
        self.passwort = passwort
        self.test = test
        self.timeout = timeout

    # ------------------------------------------------------------ Transport
    def _kopf(self, wurzel, transaktion=None):
        wurzel.append(VCT.BuyersID(self.benutzer))
        wurzel.append(VCT.Credential(VCT.Password(self.passwort)))
        if transaktion:
            wurzel.append(VCT.TransactionID(transaktion))
        wurzel.append(VCT.IsTest("true" if self.test else "false"))
        return wurzel

    def _senden(self, wurzel=None, parameter=None):
        """XML-POST (wurzel) oder URL-Parameter (für GetProfile, wie im Standard)."""
        try:
            if parameter is not None:
                antwort = requests.get(self.url, params=parameter, timeout=self.timeout)
            else:
                antwort = requests.post(
                    self.url,
                    data=etree.tostring(wurzel, xml_declaration=True, encoding="UTF-8"),
                    headers={"Content-Type": "application/xml"},
                    timeout=self.timeout,
                )
        except requests.RequestException as e:
            raise VeloconnectFehler(f"Lieferant nicht erreichbar: {e}") from e
        if antwort.status_code != 200:
            raise VeloconnectFehler(
                f"Lieferant antwortet mit HTTP {antwort.status_code}."
            )
        try:
            xml = etree.fromstring(antwort.content)
        except etree.XMLSyntaxError as e:
            raise VeloconnectFehler(
                "Antwort des Lieferanten ist kein gültiges XML."
            ) from e
        code = _erster_text(xml, "ResponseCode")
        if code and code != "200":
            text = _erster_text(xml, "ResponseMessage")
            fehler = ArtikelUnbekannt if code == "415" else VeloconnectFehler
            raise fehler(
                f"{FEHLER.get(code, 'Fehler')} (Code {code}) {text}".strip(), code
            )
        return xml

    # ----------------------------------------------------------- Anfragen
    def profil(self):
        """GetProfile: welche Funktionen bietet der Lieferant an?"""
        xml = self._senden(
            parameter={
                "BuyersID": self.benutzer,
                "Password": self.passwort,
                "RequestName": "GetProfileRequest",
            }
        )
        funktionen = sorted(
            {(e.text or "").strip() for e in _alle(xml, "Transaction")}
            | {(e.text or "").strip() for e in _alle(xml, "Operation")} - {""}
        )
        return {"funktionen": funktionen}

    def artikel(self, nummer, menge=1):
        """GetItemDetails per Artikelnummer des Lieferanten → dict oder Fehler."""
        nummer = (nummer or "").strip()
        if not nummer:
            raise VeloconnectFehler("Bitte eine Artikelnummer angeben.")
        anfrage = self._kopf(VCO.GetItemDetailsRequest())
        anfrage.append(CAC.SellersItemIdentification(CAC.ID(nummer)))
        anfrage.append(CBC.Quantity(str(int(menge or 1)), quantityUnitCode="EA"))
        xml = self._senden(anfrage)
        ersatz = ""
        for knoten in _alle(xml, "RequestReplacement"):
            ersatz = _erster_text(knoten, "ID")
        if _alle(xml, "ItemUnknown"):
            raise ArtikelUnbekannt(
                f"Artikelnummer {nummer} ist beim Lieferanten unbekannt."
            )
        item = _erster(xml, "Item")
        if item is None:
            if ersatz:
                raise VeloconnectFehler(
                    f"Artikel {nummer} wird ersetzt durch {ersatz} – "
                    "bitte diese Nummer holen."
                )
            raise VeloconnectFehler("Der Lieferant hat keine Artikeldaten geliefert.")
        return artikel_aus_xml(item, _erster(xml, "Availability"), nummer)

    def suche(self, begriff, anzahl=MAX_TREFFER):
        """TextSearch beim Lieferanten → (Trefferzahl gesamt, [dict, …]).

        Der Standard sucht über Artikelnummer und Beschreibung; viele Lieferanten
        haben EAN und Herstellernummer mit im Index.
        """
        begriff = " ".join((begriff or "").split())
        if not begriff:
            raise VeloconnectFehler("Bitte einen Suchbegriff angeben.")
        anfrage = self._kopf(VCC.CreateTextSearchRequest())
        anfrage.append(VCC.SearchString(begriff))
        xml = self._senden(anfrage)
        gesamt = int(_dezimal(_erster_text(xml, "TotalCount")))
        transaktion = _erster_text(xml, "TransactionID")
        if not gesamt:
            return 0, []
        anzahl = min(anzahl, gesamt)
        try:
            treffer = self._suchergebnis(transaktion, anzahl, "ITEM_DETAIL")
        except VeloconnectFehler as e:
            _logger.info("Veloconnect ITEM_DETAIL nicht möglich (%s), nehme ID_ONLY", e)
            treffer = []
        if not treffer:
            transaktion = self._neu_suchen(begriff) or transaktion
            treffer = self._suchergebnis(transaktion, anzahl, "ID_ONLY")
        return gesamt, treffer

    def _neu_suchen(self, begriff):
        anfrage = self._kopf(VCC.CreateTextSearchRequest())
        anfrage.append(VCC.SearchString(begriff))
        return _erster_text(self._senden(anfrage), "TransactionID")

    def _suchergebnis(self, transaktion, anzahl, format_):
        anfrage = self._kopf(VCC.SearchResultRequest(), transaktion)
        anfrage.append(VCC.StartIndex("0"))
        anfrage.append(VCC.Count(str(anzahl)))
        anfrage.append(VCC.ResultFormat(format_))
        xml = self._senden(anfrage)
        if format_ == "ID_ONLY":
            nummern = []
            for kennung in _alle(xml, "SellersItemIdentification"):
                nummer = _pfad(kennung, "ID")
                if nummer and nummer not in nummern:
                    nummern.append(nummer)
            treffer = []
            for nummer in nummern[:anzahl]:
                try:
                    treffer.append(self.artikel(nummer))
                except VeloconnectFehler:
                    continue
            return treffer
        treffer = []
        details = _alle(xml, "ItemDetail")
        if details:
            for detail in details:
                item = _kind(detail, "Item")
                if item is not None:
                    treffer.append(artikel_aus_xml(item, _kind(detail, "Availability")))
        else:
            for item in _alle(xml, "Item"):
                treffer.append(artikel_aus_xml(item))
        return treffer

    def finden(self, eingabe, menge=1):
        """Artikelnummer, EAN, Herstellernummer oder Text → (gesamt, [dict, …]).

        Erst als Artikelnummer des Lieferanten probieren (schnell, genau), sonst
        suchen. Passt eine Nummer (Artikel-, EAN- oder Herstellernummer) genau,
        kommen nur diese Treffer zurück.
        """
        eingabe = (eingabe or "").strip()
        try:
            return 1, [self.artikel(eingabe, menge)]
        except ArtikelUnbekannt:
            pass
        gesamt, treffer = self.suche(eingabe)
        gesucht = normalisieren(eingabe)
        genau = [
            t
            for t in treffer
            if gesucht
            and gesucht
            in {
                normalisieren(t["nummer"]),
                normalisieren(t["ean"]),
                normalisieren(t["herstellernummer"]),
            }
        ]
        if genau:
            return len(genau), genau
        return gesamt, treffer


def _erster(knoten, name):
    gefunden = _alle(knoten, name)
    return gefunden[0] if gefunden else None


def _zeilen_aus_antwort(xml):
    """OrderResponseLine → [dict(nummer, menge, ek, verfuegbarkeit, …)]."""
    zeilen = []
    for zeile in _alle(xml, "OrderResponseLine"):
        item = _kind(zeile, "Item")
        verfuegbar = _kind(zeile, "Availability")
        code = _pfad(verfuegbar, "Code")
        zeilen.append(
            {
                "nummer": _pfad(item, "SellersItemIdentification", "ID"),
                "bezeichnung": " ".join(_pfad(item, "Description").split())[:120],
                "menge": _dezimal(_pfad(zeile, "Quantity")),
                "ek": _dezimal(
                    _pfad(zeile, "UnitPrice", "PriceAmount")
                    or _pfad(item, "BasePrice", "PriceAmount")
                ),
                "verfuegbarkeit": VERFUEGBARKEIT.get(code, code or "unbekannt"),
                "menge_lieferbar": _dezimal(_pfad(verfuegbar, "AvailableQuantity")),
                "lieferdatum": _pfad(zeile, "DeliveryDate")
                or _pfad(verfuegbar, "ExpectedDeliveryDate"),
            }
        )
    unbekannt = [_erster_text(k, "ID") for k in _alle(xml, "ItemUnknown")]
    return zeilen, unbekannt


class VeloconnectBestellung:
    """Bestellung beim Lieferanten: anlegen → (abschließen | verwerfen).

    anlegen() legt beim Lieferanten einen Warenkorb an und liefert Preise und
    Verfügbarkeit. Erst abschliessen() bestellt verbindlich; verwerfen() löscht
    den Warenkorb (Rollback).
    """

    def __init__(self, client):
        self.client = client
        self.transaktion = ""

    def anlegen(self, zeilen):
        """zeilen: [(lieferanten_nummer, menge)] → (zeilen, unbekannte Nummern)."""
        if not zeilen:
            raise VeloconnectFehler("Keine Positionen zum Bestellen.")
        anfrage = self.client._kopf(VCO.CreateOrderRequest())
        for nummer, menge in zeilen:
            anfrage.append(
                VCO.OrderRequestLine(
                    CAC.SellersItemIdentification(CAC.ID(nummer)),
                    CBC.Quantity(str(int(menge)), quantityUnitCode="EA"),
                )
            )
        xml = self.client._senden(anfrage)
        self.transaktion = _erster_text(xml, "TransactionID")
        if not self.transaktion:
            raise VeloconnectFehler("Lieferant hat keine Transaktions-ID geliefert.")
        return _zeilen_aus_antwort(xml)

    def abschliessen(self):
        """Verbindlich bestellen → Bestellnummer des Lieferanten."""
        anfrage = self.client._kopf(VCO.FinishOrderRequest(), self.transaktion)
        xml = self.client._senden(anfrage)
        return _erster_text(xml, "OrderID") or self.transaktion

    def verwerfen(self):
        anfrage = self.client._kopf(VCT.RollbackRequest(), self.transaktion)
        self.client._senden(anfrage)
