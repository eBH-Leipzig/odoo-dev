# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

NS = (
    'xmlns="urn:veloconnect:order-1.1" '
    'xmlns:vct="urn:veloconnect:transaction-1.0" '
    'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:'
    'CommonAggregateComponents-1.0" '
    'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-1.0"'
)
ARTIKEL = f"""<?xml version="1.0" encoding="UTF-8"?>
<GetItemDetailsResponse {NS}>
  <vct:BuyersID>123</vct:BuyersID>
  <vct:ResponseCode>200</vct:ResponseCode>
  <cac:Item>
    <cbc:Description>Bremsbelag Disc&amp;nbsp;Shimano B01S  Resin</cbc:Description>
    <cac:SellersItemIdentification><cac:ID>CT-4711</cac:ID></cac:SellersItemIdentification>
    <cac:StandardItemIdentification>
      <cac:ID identificationSchemeID="EAN/UCC-13">4024567890123</cac:ID>
    </cac:StandardItemIdentification>
    <cac:ManufacturersItemIdentification>
      <cac:ID>B01S</cac:ID>
      <cac:IssuerParty><cac:PartyName><cbc:Name>Shimano</cbc:Name></cac:PartyName></cac:IssuerParty>
    </cac:ManufacturersItemIdentification>
    <cac:BasePrice>
      <cbc:PriceAmount currencyID="EUR">6.40</cbc:PriceAmount>
    </cac:BasePrice>
    <cac:RecommendedRetailPrice>
      <cbc:PriceAmount currencyID="EUR">14.95</cbc:PriceAmount>
    </cac:RecommendedRetailPrice>
  </cac:Item>
  <Availability><Code>available</Code><AvailableQuantity>25</AvailableQuantity></Availability>
</GetItemDetailsResponse>"""
UNBEKANNT = f"""<GetItemDetailsResponse {NS}><vct:BuyersID>123</vct:BuyersID>
<vct:ResponseCode>200</vct:ResponseCode><ItemUnknown><cac:SellersItemIdentification>
<cac:ID>XX</cac:ID></cac:SellersItemIdentification></ItemUnknown>
</GetItemDetailsResponse>"""
FALSCHES_PASSWORT = f"""<GetItemDetailsResponse {NS}><vct:BuyersID>123</vct:BuyersID>
<vct:ResponseCode>411</vct:ResponseCode></GetItemDetailsResponse>"""


VCC = 'xmlns:vcc="urn:veloconnect:catalog-1.5"'
SUCHE = f"""<vcc:CreateTextSearchResponse {NS} {VCC}><vct:BuyersID>123</vct:BuyersID>
<vct:ResponseCode>200</vct:ResponseCode><vct:TransactionID>T1</vct:TransactionID>
<vct:StatusCode>open</vct:StatusCode><vcc:TotalCount>2</vcc:TotalCount>
</vcc:CreateTextSearchResponse>"""


def _detail(nummer, ean, herstellernr, text):
    return f"""<ItemDetail><cac:Item><cbc:Description>{text}</cbc:Description>
<cac:SellersItemIdentification><cac:ID>{nummer}</cac:ID></cac:SellersItemIdentification>
<cac:StandardItemIdentification>
<cac:ID identificationSchemeID="EAN/UCC-13">{ean}</cac:ID>
</cac:StandardItemIdentification><cac:ManufacturersItemIdentification>
<cac:ID>{herstellernr}</cac:ID><cac:IssuerParty><cac:PartyName><cbc:Name>CONTEC</cbc:Name>
</cac:PartyName></cac:IssuerParty></cac:ManufacturersItemIdentification>
<cac:BasePrice><cbc:PriceAmount currencyID="EUR">5.39</cbc:PriceAmount></cac:BasePrice>
</cac:Item><Availability><Code>available</Code></Availability></ItemDetail>"""


ERGEBNIS = f"""<vcc:SearchResultResponse {NS} {VCC}><vct:BuyersID>123</vct:BuyersID>
<vct:ResponseCode>200</vct:ResponseCode><vct:TransactionID>T1</vct:TransactionID>
<vct:StatusCode>open</vct:StatusCode><vcc:StartIndex>0</vcc:StartIndex>
<vcc:Count>2</vcc:Count><vcc:TotalCount>2</vcc:TotalCount>
<vcc:ResultFormat>ITEM_DETAIL</vcc:ResultFormat>
{_detail("08174278", "4250311373461", "CBP-560", "CONTEC Belag CBP-560 organisch")}
{_detail("08174279", "4250311373478", "CBP-560S", "CONTEC Belag CBP-560 Sinter")}
</vcc:SearchResultResponse>"""


BESTELLUNG = f"""<OrderResponse {NS}><vct:BuyersID>123</vct:BuyersID>
<vct:ResponseCode>200</vct:ResponseCode><vct:TransactionID>B7</vct:TransactionID>
<vct:StatusCode>open</vct:StatusCode><OrderResponseLine>
<cbc:Quantity quantityUnitCode="EA">3</cbc:Quantity><cac:Item>
<cbc:Description>Bremsbelag</cbc:Description><cac:SellersItemIdentification>
<cac:ID>CT-4711</cac:ID></cac:SellersItemIdentification></cac:Item>
<cac:UnitPrice><cbc:PriceAmount currencyID="EUR">6.40</cbc:PriceAmount></cac:UnitPrice>
<Availability><Code>available</Code></Availability></OrderResponseLine>
</OrderResponse>"""
ROLLBACK = f"""<vct:RollbackResponse {NS}><vct:BuyersID>123</vct:BuyersID>
<vct:ResponseCode>200</vct:ResponseCode><vct:TransactionID>B7</vct:TransactionID>
<vct:StatusCode>closed</vct:StatusCode></vct:RollbackResponse>"""
FERTIG = f"""<FinalOrderResponse {NS}><vct:BuyersID>123</vct:BuyersID>
<vct:ResponseCode>200</vct:ResponseCode><vct:TransactionID>B7</vct:TransactionID>
<vct:StatusCode>closed</vct:StatusCode><OrderHeader><OrderID>HJ-998877</OrderID>
<cbc:IssueDate>2026-12-19</cbc:IssueDate></OrderHeader></FinalOrderResponse>"""


class Antwort:
    def __init__(self, text, status=200):
        self.content = text.encode()
        self.status_code = status


@tagged("post_install", "-at_install")
class TestVeloconnect(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hartje = cls.env["res.partner"].create(
            {
                "name": "Test Hartje VC",
                "is_company": True,
                "ebh_vc_aktiv": True,
                "ebh_vc_url": "https://vc.example.test/",
                "ebh_vc_benutzer": "123",
                "ebh_vc_passwort": "geheim",
            }
        )
        cls.kunde = cls.env["res.partner"].create({"name": "Test Kunde VC"})

    def _post(self, text):
        return patch(
            "odoo.addons.ebh_veloconnect.models.veloconnect.requests.post",
            return_value=Antwort(text),
        )

    def test_artikel_holen_und_im_auftrag_anlegen(self):
        """Happy Path: Nummer → Artikel mit EK/UVP/EAN → Position im Auftrag."""
        auftrag = self.env["sale.order"].create({"partner_id": self.kunde.id})
        dialog = (
            self.env["ebh.vc.artikel"]
            .with_context(default_auftrag_id=auftrag.id)
            .create({"partner_id": self.hartje.id, "suche": "CT-4711", "menge": 2})
        )
        with self._post(ARTIKEL) as post:
            dialog.ebh_holen()
            gesendet = post.call_args.kwargs["data"].decode()
        self.assertIn("<cac:ID>CT-4711</cac:ID>", gesendet)
        self.assertIn("geheim", gesendet)
        self.assertEqual(dialog.bezeichnung, "Bremsbelag Disc Shimano B01S Resin")
        self.assertEqual(dialog.ek, 6.40)
        self.assertEqual(dialog.uvp, 14.95)
        self.assertEqual(dialog.ean, "4024567890123")
        self.assertEqual(dialog.verfuegbarkeit, "lieferbar")
        self.assertFalse(dialog.vorhanden_id)
        dialog.ebh_uebernehmen()
        zeile = auftrag.order_line
        self.assertEqual(zeile.product_uom_qty, 2)
        produkt = zeile.product_id
        self.assertEqual(produkt.barcode, "4024567890123")
        self.assertTrue(produkt.categ_id.ebh_neue_artikel)
        # Ungeprüft: in der Artikelauswahl nicht zu sehen, im Auftrag schon drin
        self.assertNotIn(
            produkt.id,
            [i for i, _n in self.env["product.product"].name_search("Bremsbelag")],
        )
        self.assertIn(
            produkt.id,
            [
                i
                for i, _n in self.env["product.product"]
                .with_context(ebh_alle_artikel=True)
                .name_search("Bremsbelag")
            ],
        )
        self.assertEqual(produkt.list_price, 14.95)
        self.assertEqual(produkt.seller_ids.partner_id, self.hartje)
        self.assertEqual(produkt.seller_ids.product_code, "CT-4711")
        # Zweites Mal: kein doppelter Artikel
        with self._post(ARTIKEL):
            nochmal = self.hartje.ebh_vc_artikel_anlegen("CT-4711")
        self.assertEqual(nochmal, produkt)

    def test_in_bestellung_nur_beim_richtigen_lieferanten(self):
        bestellung = self.env["purchase.order"].create({"partner_id": self.hartje.id})
        dialog = (
            self.env["ebh.vc.artikel"]
            .with_context(default_bestellung_id=bestellung.id)
            .create({"suche": "CT-4711"})
        )
        self.assertEqual(dialog.partner_id, self.hartje, "Lieferant aus der Bestellung")
        with self._post(ARTIKEL):
            dialog.ebh_uebernehmen()
        self.assertEqual(bestellung.order_line.product_qty, 1)
        self.assertEqual(bestellung.order_line.price_unit, 6.40)
        anderer = self.env["purchase.order"].create(
            {"partner_id": self.env["res.partner"].create({"name": "Anderer"}).id}
        )
        dialog2 = self.env["ebh.vc.artikel"].create(
            {
                "partner_id": self.hartje.id,
                "suche": "CT-4711",
                "bestellung_id": anderer.id,
            }
        )
        with self._post(ARTIKEL), self.assertRaisesRegex(UserError, "geht an"):
            dialog2.ebh_uebernehmen()

    def test_fehler_verstaendlich(self):
        """Edge Case: unbekannte Nummer, falsches Passwort, fehlende Einrichtung."""
        with self._post(UNBEKANNT), self.assertRaisesRegex(UserError, "unbekannt"):
            self.hartje.ebh_vc_artikel("XX")
        with self._post(FALSCHES_PASSWORT), self.assertRaisesRegex(
            UserError, "Anmeldung fehlgeschlagen"
        ):
            self.hartje.ebh_vc_artikel("CT-4711")
        ohne = self.env["res.partner"].create({"name": "Ohne VC"})
        with self.assertRaises(UserError):
            ohne.ebh_vc_artikel("CT-4711")

    def _posts(self, *texte):
        return patch(
            "odoo.addons.ebh_veloconnect.models.veloconnect.requests.post",
            side_effect=[Antwort(t) for t in texte],
        )

    def test_suche_ueber_ean_und_herstellernummer(self):
        """Keine Lieferanten-Nummer → Textsuche; genaue EAN/Herstellernr. gewinnt."""
        with self._posts(UNBEKANNT, SUCHE, ERGEBNIS) as post:
            ergebnis = self.hartje.ebh_vc_finden("4250311373461")
            gesendet = [c.kwargs["data"].decode() for c in post.call_args_list]
        self.assertIn("<vcc:SearchString>4250311373461</vcc:SearchString>", gesendet[1])
        self.assertIn("<vct:TransactionID>T1</vct:TransactionID>", gesendet[2])
        self.assertEqual(len(ergebnis["treffer"]), 1)
        self.assertEqual(ergebnis["treffer"][0]["nummer"], "08174278")
        with self._posts(UNBEKANNT, SUCHE, ERGEBNIS):
            ergebnis = self.hartje.ebh_vc_finden("cbp 560s")
        self.assertEqual(ergebnis["treffer"][0]["herstellernummer"], "CBP-560S")

    def test_mehrere_treffer_auswaehlen(self):
        """Text mit mehreren Treffern → Liste, „Nehmen“ füllt den Dialog."""
        auftrag = self.env["sale.order"].create({"partner_id": self.kunde.id})
        dialog = self.env["ebh.vc.artikel"].create(
            {
                "partner_id": self.hartje.id,
                "suche": "contec 560",
                "auftrag_id": auftrag.id,
            }
        )
        with self._posts(UNBEKANNT, SUCHE, ERGEBNIS):
            dialog.ebh_holen()
        self.assertFalse(dialog.geholt)
        self.assertEqual(len(dialog.treffer_ids), 2)
        dialog.treffer_ids.filtered(lambda t: t.nummer == "08174279").ebh_nehmen()
        self.assertTrue(dialog.geholt)
        self.assertEqual(dialog.nummer, "08174279")
        self.assertFalse(dialog.treffer_ids)
        dialog.ebh_uebernehmen()
        self.assertEqual(
            auftrag.order_line.product_id.seller_ids.product_code, "08174279"
        )

    def _bestellung(self):
        with self._post(ARTIKEL):
            produkt = self.hartje.ebh_vc_artikel_anlegen("CT-4711")
        ohne = self.env["product.product"].create({"name": "Test ohne Nummer"})
        bestellung = self.env["purchase.order"].create(
            {
                "partner_id": self.hartje.id,
                "order_line": [(0, 0, {"product_id": produkt.id, "product_qty": 3})],
            }
        )
        return bestellung, ohne

    def test_bestellung_pruefen_und_bestellen(self):
        """Prüfen = Warenkorb + Rollback (nichts bestellt); Bestellen = Finish."""
        bestellung, _ohne = self._bestellung()
        self.assertTrue(bestellung.ebh_vc_moeglich)
        with self._posts(BESTELLUNG, ROLLBACK) as post:
            bestellung.ebh_vc_pruefen()
            gesendet = [c.kwargs["data"].decode() for c in post.call_args_list]
        self.assertIn("CreateOrderRequest", gesendet[0])
        self.assertIn("<cac:ID>CT-4711</cac:ID>", gesendet[0])
        self.assertIn("RollbackRequest", gesendet[1])
        self.assertIn("<vct:TransactionID>B7</vct:TransactionID>", gesendet[1])
        self.assertIn("nichts bestellt", bestellung.message_ids[0].body)
        self.assertEqual(bestellung.state, "draft")
        # Testmodus: Finish läuft, Bestellung bleibt Entwurf
        with self._posts(BESTELLUNG, FERTIG) as post:
            bestellung.ebh_vc_bestellen()
            self.assertIn("FinishOrderRequest", post.call_args.kwargs["data"].decode())
        self.assertFalse(bestellung.ebh_vc_bestellnummer)
        self.assertIn("TEST", bestellung.message_ids[0].body)
        # Echt: Bestellnummer, Bestellung bestätigt
        self.hartje.ebh_vc_testmodus = False
        with self._posts(BESTELLUNG, FERTIG):
            bestellung.ebh_vc_bestellen()
        self.assertEqual(bestellung.ebh_vc_bestellnummer, "HJ-998877")
        self.assertEqual(bestellung.state, "purchase")
        with self.assertRaisesRegex(UserError, "Schon per Veloconnect"):
            bestellung.ebh_vc_bestellen()

    def test_bestellung_ohne_lieferanten_nummer(self):
        """Edge Case: Position ohne Hartje-Nummer → verständlicher Fehler."""
        bestellung, ohne = self._bestellung()
        bestellung.order_line = [(0, 0, {"product_id": ohne.id, "product_qty": 1})]
        with self.assertRaisesRegex(UserError, "Test ohne Nummer"):
            bestellung.ebh_vc_pruefen()
