# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from datetime import date, timedelta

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
        plan = self.Plan.ebh_plan(self.tag, 1)
        self.assertIn(auftrag.id, [k["id"] for k in plan["einplanen"]])

        auftrag.ebh_weiter()
        self.assertEqual(auftrag.ebh_werkstatt_status, "angenommen")
        self.assertTrue(auftrag.ebh_kann_weiter)
        self.assertFalse(auftrag.ebh_pausengrund_id)

        auftrag.ebh_einplanen(self.tag + timedelta(days=1), self.jan.id)
        self.assertEqual(auftrag.ebh_werkstatt_tag, self.tag + timedelta(days=1))
        self.assertFalse(auftrag.ebh_kann_weiter)

    def test_einplanen_beendet_pause_und_plan_sortiert(self):
        grund = self.env["ebh.pausengrund"].create({"name": "Test Fahrrad warten"})
        pausiert = self._auftrag(self.klein)
        pausiert.ebh_status_setzen("pausiert", grund.id)
        pausiert.ebh_einplanen(self.tag)
        self.assertEqual(pausiert.ebh_werkstatt_status, "angenommen")
        wartet = self._auftrag(
            self.klein, ebh_werkstatt_tag=self.tag, ebh_kunde_wartet=True
        )
        plan = self.Plan.ebh_plan(self.tag, 1)
        zelle = plan["tage"][0]["zellen"][0]
        self.assertEqual(zelle["auftraege"][0]["id"], wartet.id, "Kunde wartet oben")
        self.assertEqual(plan["tage"][0]["belegt"], 2)
