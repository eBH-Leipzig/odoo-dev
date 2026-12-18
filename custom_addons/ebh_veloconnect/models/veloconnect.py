# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
"""Veloconnect-Client (XML-POST, Veloconnect 1.x).

Nur das, was wir brauchen: GetProfile (Verbindung prüfen) und GetItemDetails
(Artikel per Artikelnummer des Lieferanten). Bestellen folgt später.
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
}
VCO = ElementMaker(namespace=NS["vco"], nsmap=NS)
VCP = ElementMaker(namespace=NS["vcp"], nsmap=NS)
VCT = ElementMaker(namespace=NS["vct"])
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


class VeloconnectFehler(Exception):
    """Fehler mit lesbarem deutschem Text."""


def _dezimal(text):
    try:
        return float(Decimal((text or "").strip())) if text else 0.0
    except InvalidOperation:
        return 0.0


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
    def _kopf(self, wurzel):
        wurzel.append(VCT.BuyersID(self.benutzer))
        wurzel.append(VCT.Credential(VCT.Password(self.passwort)))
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
        code = (xml.findtext(".//vct:ResponseCode", namespaces=NS) or "").strip()
        if code and code != "200":
            text = xml.findtext(".//vct:ResponseMessage", namespaces=NS) or ""
            raise VeloconnectFehler(
                f"{FEHLER.get(code, 'Fehler')} (Code {code}) {text}".strip()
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
            {
                (e.text or "").strip()
                for e in xml.iterfind(".//vcp:Transaction", namespaces=NS)
            }
            | {
                (e.text or "").strip()
                for e in xml.iterfind(".//vcp:Operation", namespaces=NS)
            }
            - {""}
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
        if xml.find(".//vco:ItemUnknown", namespaces=NS) is not None:
            ersatz = xml.findtext(".//vco:RequestReplacement//cac:ID", namespaces=NS)
            raise VeloconnectFehler(
                f"Artikelnummer {nummer} ist beim Lieferanten unbekannt."
                + (f" Ersatz: {ersatz}" if ersatz else "")
            )
        item = xml.find(".//cac:Item", namespaces=NS)
        if item is None:
            ersatz = xml.findtext(".//vco:RequestReplacement//cac:ID", namespaces=NS)
            if ersatz:
                raise VeloconnectFehler(
                    f"Artikel {nummer} wird ersetzt durch {ersatz} – "
                    "bitte diese Nummer holen."
                )
            raise VeloconnectFehler("Der Lieferant hat keine Artikeldaten geliefert.")

        def text(pfad, knoten=item):
            return (knoten.findtext(pfad, namespaces=NS) or "").strip()

        ean = ""
        for kennung in item.iterfind(
            "cac:StandardItemIdentification/cac:ID", namespaces=NS
        ):
            if "13" in (kennung.get("identificationSchemeID") or "13"):
                ean = (kennung.text or "").strip()
                break
        bezeichnung = " ".join(
            (text("cbc:Description") or text("cbc:Name") or nummer)
            .replace("&nbsp;", " ")
            .split()
        )
        code = text("vco:Availability/vco:Code", xml)
        return {
            "nummer": text("cac:SellersItemIdentification/cac:ID") or nummer,
            "bezeichnung": bezeichnung[:200],
            "ean": ean,
            "ek": _dezimal(text("cac:BasePrice/cbc:PriceAmount")),
            "uvp": _dezimal(text("cac:RecommendedRetailPrice/cbc:PriceAmount")),
            "hersteller": text(
                "cac:ManufacturersItemIdentification/cac:IssuerParty"
                "/cac:PartyName/cbc:Name"
            ),
            "verfuegbarkeit": VERFUEGBARKEIT.get(code, code or "unbekannt"),
            "menge_lieferbar": _dezimal(
                text("vco:Availability/vco:AvailableQuantity", xml)
            ),
            "lieferdatum": text("vco:Availability/vco:ExpectedDeliveryDate", xml),
        }
