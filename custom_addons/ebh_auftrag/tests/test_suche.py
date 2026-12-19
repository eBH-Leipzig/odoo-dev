# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from ..models.suche import bruchstuecke, telefon_ziffern, text_varianten


@tagged("post_install", "-at_install")
class TestSuche(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Partner = cls.env["res.partner"]
        cls.markus = Partner.create(
            {
                "name": "Markus Schöneberger",
                "street": "Zschochersche Str. 7",
                "zip": "04229",
                "city": "Leipzig",
                "ebh_mobil": "+49 176 / 123-456 78",
                "phone": "0341 9876543",
                "email": "markus@example.org",
            }
        )
        cls.andere = Partner.create({"name": "Martina Müller", "city": "Halle"})
        cls.marke = cls.env["ebh.fahrrad.marke"].create({"name": "TestSuchMarke"})
        cls.rad = cls.env["ebh.fahrrad"].create(
            {
                "partner_id": cls.markus.id,
                "marke_id": cls.marke.id,
                "modell_id": cls.marke.platzhalter_modell().id,
                "rahmennummer": "WAX 12345-ZZ",
            }
        )
        Auftrag = cls.env["sale.order"]
        cls.auftraege = Auftrag.browse()
        for _i in range(5):
            cls.auftraege |= Auftrag.create(
                {"partner_id": cls.markus.id, "client_order_ref": "Ref-Suche"}
            )
        cls.fremd = Auftrag.create(
            {
                "partner_id": cls.andere.id,
                "ebh_fahrrad_id": False,
                "client_order_ref": "GARANTIE-778899",
            }
        )
        cls.artikel = cls.env["product.product"].create(
            {"name": "Bremsbelag Suchtest", "default_code": "CBP-530-SUCH"}
        )
        cls.Suche = cls.env["ebh.suche"]

    def _kunden_ids(self, text):
        return [k["id"] for k in self.Suche.ebh_suchen(text)["kunden"]]

    def test_hilfsfunktionen(self):
        self.assertEqual(telefon_ziffern("+49 176 / 123-456"), "0176123456")
        self.assertEqual(telefon_ziffern("0049 (341) 98"), "034198")
        self.assertEqual(telefon_ziffern("0176-12"), "017612")
        self.assertEqual(bruchstuecke("  mar   sch "), ["mar", "sch"])
        self.assertEqual(bruchstuecke("0176 123 45"), ["0176 123 45"])
        self.assertIn("schoneberger", text_varianten("Schöneberger"))
        self.assertIn("schoeneberger", text_varianten("Schöneberger"))

    def test_bruchstuecke_beliebige_reihenfolge(self):
        """Happy Path: „mar sch“ und „sch mar“ finden Markus Schöneberger."""
        for text in ("mar sch", "sch mar", "MAR SCHÖ", "schoe mark", "leip mark"):
            self.assertIn(self.markus.id, self._kunden_ids(text), text)
        # Alle Stücke müssen passen: Martina Müller hat kein „sch“
        self.assertNotIn(self.andere.id, self._kunden_ids("mar sch"))
        self.assertIn(self.andere.id, self._kunden_ids("mar mül"))
        self.assertIn(self.andere.id, self._kunden_ids("mar muel"))

    def test_telefon_egal_wie_getippt(self):
        for text in ("0176 1234", "+49176123", "176-123", "0049 176 12345", "98765"):
            self.assertIn(self.markus.id, self._kunden_ids(text), text)
        self.assertNotIn(self.andere.id, self._kunden_ids("0176 1234"))

    def test_kunde_mit_auftraegen_darunter(self):
        ergebnis = self.Suche.ebh_suchen("schöneberger")
        kunde = next(k for k in ergebnis["kunden"] if k["id"] == self.markus.id)
        self.assertEqual(len(kunde["auftraege"]), 3)
        self.assertEqual(kunde["weitere"], 2)
        self.assertTrue(
            set(a["id"] for a in kunde["auftraege"]) <= set(self.auftraege.ids)
        )
        # Aufträge des Kunden stehen nicht noch einmal unter „Aufträge“
        self.assertFalse(ergebnis["auftraege"])

    def test_auftrag_rad_artikel(self):
        ergebnis = self.Suche.ebh_suchen("778899")
        self.assertEqual([a["id"] for a in ergebnis["auftraege"]], self.fremd.ids)
        # Rahmennummer anders getippt
        ergebnis = self.Suche.ebh_suchen("wax12345")
        self.assertEqual([r["id"] for r in ergebnis["raeder"]], self.rad.ids)
        ergebnis = self.Suche.ebh_suchen("cbp-530-such")
        self.assertEqual([a["id"] for a in ergebnis["artikel"]], self.artikel.ids)
        self.assertIn("CBP-530-SUCH", ergebnis["artikel"][0]["name"])

    def test_zu_kurz_oder_leer(self):
        """Edge Case: leere oder zu kurze Eingabe sucht nichts."""
        for text in ("", "  ", "m", False):
            ergebnis = self.Suche.ebh_suchen(text)
            self.assertFalse(any(ergebnis.values()), text)

    def test_suchtext_folgt_aenderungen(self):
        self.markus.write({"ebh_mobil": "0151 999 000"})
        self.assertIn(self.markus.id, self._kunden_ids("0151999"))
        self.assertNotIn(self.markus.id, self._kunden_ids("0176 1234"))
