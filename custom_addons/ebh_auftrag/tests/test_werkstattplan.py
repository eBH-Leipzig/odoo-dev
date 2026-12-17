# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from datetime import date, datetime, time, timedelta

from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestWerkstattplan(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["ebh.mechaniker"].search([]).active = False
        cls.jan = cls.env["ebh.mechaniker"].create(
            {"name": "Test Jan", "punkte_pro_tag": 4, "puffer_punkte": 1}
        )
        cls.kunde = cls.env["res.partner"].create({"name": "Test Planungskunde"})
        Produkt = cls.env["product.product"]
        cls.klein = Produkt.create(
            {
                "name": "Test Schlauch",
                "type": "service",
                "ebh_werkstatt_groesse": "klein",
            }
        )
        cls.gross = Produkt.create(
            {
                "name": "Test Inspektion",
                "type": "service",
                "ebh_werkstatt_groesse": "gross",
            }
        )
        # Kalender ohne Ausnahmen: jeder Tag offen, damit der Test nicht
        # von Wochentag oder Betriebsferien abhängt
        cls.env.company.resource_calendar_id = False
        cls.tag = date(2030, 3, 5)
        cls.Plan = cls.env["ebh.werkstattplan"]

    def _auftrag(self, produkte, **werte):
        return self.env["sale.order"].create(
            dict(
                {
                    "partner_id": self.kunde.id,
                    "ebh_ist_werkstatt": True,
                    "order_line": [(0, 0, {"product_id": p.id}) for p in produkte],
                },
                **werte,
            )
        )

    def test_groesse_aus_positionen_und_von_hand(self):
        auftrag = self._auftrag(self.klein)
        self.assertEqual(auftrag.ebh_mechaniker_id, self.jan, "einziger Mechaniker")
        self.assertEqual((auftrag.ebh_groesse, auftrag.ebh_punkte), ("klein", 1))
        auftrag.order_line = [(0, 0, {"product_id": self.gross.id})]
        self.assertEqual((auftrag.ebh_groesse, auftrag.ebh_punkte), ("gross", 2))
        auftrag.ebh_groesse_hand = "klein"
        self.assertEqual(auftrag.ebh_punkte, 1)
        ohne = self._auftrag(self.env["product.product"])
        self.assertEqual(ohne.ebh_groesse, "klein", "ohne Arbeitswert zählt klein")

    def test_auslastung_je_tag(self):
        self._auftrag(self.gross, ebh_werkstatt_tag=self.tag)
        self._auftrag(self.klein, ebh_werkstatt_tag=self.tag)
        anderer = self._auftrag(self.klein, ebh_werkstatt_tag=self.tag)
        anderer.action_cancel()
        tage = self.Plan.ebh_auslastung(self.tag, 2)
        self.assertEqual(len(tage), 2)
        self.assertEqual(
            tage[0],
            {
                "datum": "2030-03-05",
                "offen": True,
                "laden_offen": True,
                "belegt": 3,
                "kapazitaet": 4,
                "puffer": 1,
            },
            "storniert zählt nicht",
        )
        self.assertEqual(tage[1]["belegt"], 0)

    def test_auslastung_ohne_aktuellen_auftrag_und_je_mechaniker(self):
        karl = self.env["ebh.mechaniker"].create({"name": "Test Karl"})
        mein = self._auftrag(self.gross, ebh_werkstatt_tag=self.tag)
        self._auftrag(self.gross, ebh_werkstatt_tag=self.tag, ebh_mechaniker_id=karl.id)
        tag = self.Plan.ebh_auslastung(self.tag, 1, self.jan.id, mein.id)[0]
        self.assertEqual((tag["belegt"], tag["kapazitaet"]), (0, 4))
        alle = self.Plan.ebh_auslastung(self.tag, 1)[0]
        self.assertEqual((alle["belegt"], alle["kapazitaet"]), (4, 14))

    def test_geschlossene_tage(self):
        self.env.company.resource_calendar_id = self.env["resource.calendar"].create(
            {"name": "Test Laden Mo"}
        )
        tage = self.Plan.ebh_auslastung(self.tag, 7)
        self.assertEqual(len(tage), 7)
        self.assertTrue(any(t["offen"] for t in tage))
        for t in tage:
            if not t["offen"]:
                self.assertEqual(t["kapazitaet"], 0)

    def test_pausieren_gibt_tag_frei_und_weiter_plant_wieder(self):
        grund = self.env["ebh.pausengrund"].create({"name": "Test Teile warten"})
        auftrag = self._auftrag(self.gross, ebh_werkstatt_tag=self.tag)
        auftrag.ebh_status_setzen("pausiert", grund.id)
        self.assertFalse(auftrag.ebh_werkstatt_tag, "Pause belegt keinen Tag")
        self.assertEqual(self.Plan.ebh_auslastung(self.tag, 1)[0]["belegt"], 0)
        self.assertEqual(auftrag.ebh_spalte, "pausiert")

        auftrag.ebh_weiter()
        self.assertEqual(auftrag.ebh_werkstatt_status, "angenommen")
        self.assertTrue(auftrag.ebh_kann_weiter)
        self.assertFalse(auftrag.ebh_pausengrund_id)

        auftrag.ebh_einplanen(self.tag + timedelta(days=1), self.jan.id)
        self.assertEqual(auftrag.ebh_werkstatt_tag, self.tag + timedelta(days=1))
        self.assertFalse(auftrag.ebh_kann_weiter)

    def test_einplanen_beendet_pause(self):
        grund = self.env["ebh.pausengrund"].create({"name": "Test Fahrrad warten"})
        pausiert = self._auftrag(self.klein)
        pausiert.ebh_status_setzen("pausiert", grund.id)
        pausiert.ebh_einplanen(self.tag)
        self.assertEqual(pausiert.ebh_werkstatt_status, "angenommen")
        self.assertEqual(pausiert.ebh_werkstatt_tag, self.tag)
        self.assertFalse(pausiert.ebh_ohne_termin)
        self.assertTrue(self._auftrag(self.klein).ebh_ohne_termin)

    def test_spalte_je_mechaniker_und_ziehen(self):
        auftrag = self._auftrag(self.klein)
        karl = self.env["ebh.mechaniker"].create({"name": "Test Karl"})
        self.assertEqual(auftrag.ebh_spalte, "angekuendigt")
        auftrag.ebh_status_setzen("angenommen")
        self.assertEqual(auftrag.ebh_spalte, f"angenommen_{self.jan.id}")
        # Karte in Karls Spalte ziehen
        auftrag.ebh_spalte = f"angenommen_{karl.id}"
        self.assertEqual(auftrag.ebh_mechaniker_id, karl)
        self.assertEqual(auftrag.ebh_werkstatt_status, "angenommen")
        auftrag.ebh_spalte = "in_arbeit"
        self.assertEqual(auftrag.ebh_werkstatt_status, "in_arbeit")
        self.assertEqual(auftrag.ebh_mechaniker_id, karl, "Mechaniker bleibt")
        auftrag.ebh_spalte = "angenommen"
        self.assertFalse(auftrag.ebh_mechaniker_id)
        spalten = auftrag._ebh_spalten_aufklappen([], [])
        self.assertIn(f"angenommen_{karl.id}", spalten)
        self.assertNotIn("angenommen", spalten, "ohne Mechaniker nur bei Bedarf")
        self.assertIn("angenommen", auftrag._ebh_spalten_aufklappen(["angenommen"], []))

    def test_tage_fuer_tageskoepfe(self):
        self._auftrag(self.gross, ebh_werkstatt_tag=self.tag)
        spaeter = self.tag + timedelta(days=40)
        self._auftrag(self.klein, ebh_werkstatt_tag=spaeter)
        tage = self.Plan.ebh_tage([str(spaeter), str(self.tag), False], self.jan.id)
        self.assertEqual(set(tage), {str(self.tag), str(spaeter)})
        self.assertEqual(tage[str(self.tag)]["belegt"], 2)
        self.assertEqual(tage[str(spaeter)]["belegt"], 1)
        self.assertEqual(self.Plan.ebh_tage([]), {})

    def test_arbeitszeit_und_urlaub_des_mitarbeiters(self):
        kalender = self.env["resource.calendar"].create({"name": "Test Werkstatt"})
        mitarbeiter = self.env["hr.employee"].create(
            {"name": "Test Jan MA", "resource_calendar_id": kalender.id}
        )
        self.jan.employee_id = mitarbeiter
        tage = self.Plan.ebh_auslastung(self.tag, 14)
        arbeit = [t for t in tage if t["offen"]]
        frei = [t for t in tage if not t["offen"]]
        self.assertTrue(arbeit and frei, "Kalender hat Arbeits- und freie Tage")
        self.assertTrue(all(t["kapazitaet"] == 4 for t in arbeit))
        self.assertTrue(all(t["kapazitaet"] == 0 for t in frei))
        self.assertTrue(all(t["laden_offen"] for t in tage), "Laden ohne Kalender")
        # Urlaub an einem Arbeitstag: Werkstatt dort zu
        urlaub = fields.Date.to_date(arbeit[0]["datum"])
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Test Urlaub",
                "calendar_id": kalender.id,
                "resource_id": mitarbeiter.resource_id.id,
                "date_from": datetime.combine(urlaub, time(0, 0)),
                "date_to": datetime.combine(urlaub, time(23, 0)),
            }
        )
        tag = self.Plan.ebh_auslastung(urlaub, 1)[0]
        self.assertFalse(tag["offen"])
        self.assertEqual(tag["kapazitaet"], 0)

    def test_verlauf_nachrichtentypen(self):
        """Feldänderungen landen als eigener Nachrichtentyp „tracking“, den der
        rechte Bereich ausblendet; Notizen bleiben „comment“."""
        auftrag = self._auftrag(self.klein)
        self.env.flush_all()
        self.env.cr.flush()  # Anlage abschließen, sonst zählt die Änderung zur Anlage
        auftrag.ebh_werkstatt_status = "abholbereit"
        self.env.flush_all()
        self.env.cr.flush()  # erzeugt die Feldänderungs-Nachricht
        auftrag.message_post(
            body="Kunde nur nachmittags erreichbar", message_type="comment"
        )
        typen = auftrag.message_ids.mapped("message_type")
        self.assertIn("tracking", typen, "Statuswechsel als Feldänderung")
        self.assertIn("comment", typen, "Notiz bleibt sichtbar")

    def test_ki_zusammenfassung(self):
        """ClaudIA holt Aufträge mit genug Einträgen ohne Zusammenfassung und setzt
        sie; danach ist der Auftrag erst nach einer neuen Notiz wieder dran."""
        Auftrag = self.env["sale.order"]
        wenig = self._auftrag(self.klein)
        wenig.message_post(body="Nur eine Notiz", message_type="comment")
        viel = self._auftrag(self.gross)
        for text in ("Bremse schleift", "Kunde: Freigabe bis 120 €", "Teil bestellt"):
            viel.message_post(
                body=text, message_type="comment", subtype_xmlid="mail.mt_note"
            )
        offen = {d["id"]: d for d in Auftrag.ebh_zusammenfassung_offen()}
        self.assertNotIn(wenig.id, offen, "zu wenige Einträge")
        self.assertIn(viel.id, offen)
        self.assertEqual(
            [e["text"] for e in offen[viel.id]["eintraege"]],
            ["Bremse schleift", "Kunde: Freigabe bis 120 €", "Teil bestellt"],
        )
        self.assertFalse(
            any(e["an_kunde"] for e in offen[viel.id]["eintraege"]),
            "Notizen sind intern",
        )
        self.assertTrue(all(offen[viel.id]["positionen"]), "Positionen mit Namen")
        viel.ebh_zusammenfassung_setzen("Warten auf Teil.", "Jan: Bremse, wenn Teil da")
        self.assertEqual(viel.ebh_was_steht_an, "Warten auf Teil.")
        self.assertEqual(viel.ebh_naechster_schritt, "Jan: Bremse, wenn Teil da")
        self.assertTrue(viel.ebh_was_steht_an_zeit)
        offen = [d["id"] for d in Auftrag.ebh_zusammenfassung_offen()]
        self.assertNotIn(viel.id, offen, "aktuell")
        self.assertFalse(
            viel.message_ids.filtered(lambda m: m.message_type == "tracking"),
            "Zusammenfassung erzeugt keine Feldänderung",
        )
        # neue Notiz später → wieder fällig
        viel.ebh_was_steht_an_zeit = fields.Datetime.subtract(
            fields.Datetime.now(), hours=1
        )
        viel.message_post(body="Teil ist da", message_type="comment")
        self.assertIn(viel.id, [d["id"] for d in Auftrag.ebh_zusammenfassung_offen()])

    def test_eskalation_und_werkstattzettel(self):
        auftrag = self._auftrag(self.klein, ebh_eskalation=True)
        self.assertIn(
            auftrag, self.env["sale.order"].search([("ebh_eskalation", "=", True)])
        )
        html = (
            self.env["ir.actions.report"]
            ._render_qweb_html("ebh_auftrag.report_werkstattzettel", auftrag.ids)[0]
            .decode()
        )
        self.assertIn(auftrag.name, html)
        self.assertIn("Test Planungskunde", html)
        self.assertNotIn("Test Schlauch", html, "keine Positionen auf dem Zettel")

    def test_vorbelegter_mechaniker(self):
        karl = self.env["ebh.mechaniker"].create({"name": "Test Karl"})
        self.assertFalse(self._auftrag(self.klein).ebh_mechaniker_id, "zwei, keiner")
        self.jan.vorbelegt = True
        self.assertEqual(self._auftrag(self.klein).ebh_mechaniker_id, self.jan)
        karl.vorbelegt = True
        self.assertFalse(self.jan.vorbelegt, "nur einer ist vorbelegt")
        self.assertEqual(self._auftrag(self.klein).ebh_mechaniker_id, karl)


@tagged("post_install", "-at_install")
class TestFallUndKilometer(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kunde = cls.env["res.partner"].create({"name": "Test Fallkunde"})
        cls.jobrad = cls.env["res.partner"].create({"name": "Test JobRad Fall"})
        cls.rad = cls.env["ebh.fahrrad"].create(
            {"partner_id": cls.kunde.id, "rahmennummer": "WTU 4711-X"}
        )
        cls.arbeit = cls.env["product.product"].create(
            {"name": "Test Inspektion Fall", "type": "service", "list_price": 90}
        )

    def _auftrag(self, **werte):
        return self.env["sale.order"].create(
            dict(
                {
                    "partner_id": self.kunde.id,
                    "ebh_ist_werkstatt": True,
                    "ebh_fahrrad_id": self.rad.id,
                    "order_line": [(0, 0, {"product_id": self.arbeit.id})],
                },
                **werte,
            )
        )

    def test_kilometerstand_landet_in_der_rad_akte(self):
        erster = self._auftrag(ebh_km=1200, ebh_werkstatt_tag=date(2030, 3, 5))
        self.assertEqual(self.rad.km_letzter, 1200)
        self.assertEqual(self.rad.km_letzter_datum, date(2030, 3, 5))
        zweiter = self._auftrag(ebh_werkstatt_tag=date(2030, 6, 1))
        self.assertEqual(zweiter.ebh_km_letzter, 1200, "zeigt den vorherigen Stand")
        zweiter.ebh_km = 1850
        self.assertEqual(self.rad.km_letzter, 1850)
        self.assertEqual(zweiter.ebh_km_letzter, 1200, "nicht den eigenen")
        zweiter.ebh_km = 1900
        self.assertEqual(len(self.rad.km_ids), 2, "ein Eintrag je Auftrag")
        erster.ebh_km = 0
        self.assertEqual(self.rad.km_ids.mapped("km"), [1900], "leer = entfernt")
        self.assertFalse(self._auftrag().ebh_km, "kein Pflichtfeld")

    def test_angaben_am_rad_und_auf_der_rechnung(self):
        auftrag = self._auftrag(
            ebh_fallnummer="900041565", ebh_schadenart="garantie", ebh_km=500
        )
        self.assertFalse(auftrag.ebh_fremdzahler)
        auftrag.ebh_leasing_vertrag = "LV-123"
        self.assertEqual(self.rad.leasing_vertrag, "LV-123", "steht in der Rad-Akte")
        auftrag.order_line.ebh_rechnungsempfaenger_id = self.jobrad
        self.assertTrue(auftrag.ebh_fremdzahler, "Block wird hervorgehoben")
        auftrag.action_confirm()
        rechnung = auftrag._create_invoices()
        self.assertEqual(rechnung.partner_id, self.jobrad)
        self.assertEqual(rechnung.ebh_rahmennummer, "WTU 4711-X")
        self.assertEqual(rechnung.ebh_fallnummer, "900041565")
        self.assertEqual(rechnung.ebh_schadenart, "garantie")
        self.assertEqual(rechnung.ebh_leasing_vertrag, "LV-123")
        self.assertEqual(rechnung.ebh_km, 500)
        self.assertEqual(rechnung.ebh_fahrrad_id, self.rad)
        html = (
            self.env["ir.actions.report"]
            ._render_qweb_html("account.report_invoice", rechnung.ids)[0]
            .decode()
        )
        self.assertIn("WTU 4711-X", html, "Rahmennummer auf der Rechnung")
        self.assertIn("900041565", html, "Fallnummer auf der Rechnung")
