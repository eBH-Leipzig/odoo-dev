# Werkstatt: Anforderungen (Sammlung 17.12.2026)

Quellen: Cycly (Werkstatt, Auftrag, Kalender, Reparatur-Annahme), Zeitmechanik (Website/Screenshots, früher genutzt, „recht zufrieden“), Vorgaben Wolfgang. Noch **nicht** entschieden, nur gesammelt.

## Schon in Odoo (Stand 17.12.)

- Werkstattauftrag = normaler Auftrag mit Haken, Status Angekündigt › Angenommen › In Arbeit › Pausiert (mit Grund) › Abholbereit › Erledigt, Tafel nach Status
- Fahrrad am Auftrag, Rechnungsempfänger je Position, Kundenanteil an der Kasse
- Zeilen ohne Artikel erlaubt (freie Position)

## Was Cycly zum Werkstattauftrag hat

| Bereich | Cycly |
|---|---|
| Auftragsarten | Reparatur, Interner Auftrag, Neufahrzeug (Fahrzeugaufbau), Gebrauchtfahrzeug; Expressreparatur |
| Annahme | Assistent in 5 Schritten: Kunde › Fahrzeug (Kategorie oder nur Beschreibung) › Auftrag (was ist zu tun) › Planen (wann, wer, wo) › Abschluss |
| Kopf | Filiale, Kunde, Rechnungsempfänger, Stundenansatz (Extern 99 €/h, Intern 0, Lemmo 67,23 € netto), Status |
| Reparatur | Fahrzeug, geplante Arbeiten, Bemerkungen zum Auftrag |
| Termine | Mehrere je Auftrag; Terminart (Anlieferung durch Kunde, Werkstatttermin, Fahrzeugaufbau, Abholtermin, Auslieferung, Zweitkontrolle …), Status (ausstehend, pausiert, abgeschlossen), erwarteter Aufwand, Mitarbeiter, Uhrzeit |
| Posten | Arbeitswerte mit **Vorgabezeit** („geplant“) und Produkte |
| Bemerkungen | für Kunde (wird gedruckt) und intern |
| Dateien | Bilder vom Smartphone, Dokument scannen; Auftrag per Mail/SMS senden |
| Material | „Bestellen“ direkt aus dem Auftrag, Kennzahl „Material zu bestellen“ |
| Werkstatt-Reiter | Entwürfe, Einzuplanen, Angekündigt, Bearbeitung, Nachbearbeitung, Auslieferung, Pausiert, Aktion erforderlich, Abholbereit, Angebote |
| Kalender | Woche, je Tag: **Auslastung in % und freie Zeit**, Ausnahmen (z. B. Winterzeiten), anwesende Mitarbeiter; Karten mit Auftragsnr., Terminart, Dauer (farbig), Kunde, Rad, Notizen, Arbeiten, Mechaniker, Zeitfenster, Status |
| Kapazität | Arbeitspläne je Mitarbeiter (Jan 42:30 h/Woche als Mechaniker), Öffnungszeiten-Ausnahmen, Abwesenheiten |
| Online | Werkstatt-Onlinebuchung (Kunde wählt Abgabetag) |
| Sonst | Werkstattansicht für den Mechaniker, Logs |

## Ideen aus Zeitmechanik

- **Tagesansicht als Plantafel:** Spalte je Mechaniker (plus z. B. Fremdleistung), Karten mit Zeitfenster, Kunde, Arbeiten als Checkliste und Ampelpunkten. Hinweise direkt in der Spalte: „x frei“, „überbucht“, „falsche Reihenfolge“. Kopf mit Auslastung gesamt (verfügbar / geplant / erfasst / abgerechnet).
- **Auftrag:** Schalter **„Kunde wartet“**, Status-Badge (z. B. „Teile prüfen“), Werkstatttermin von–bis mit Mechaniker, geplant / erfasst / abgerechnet mit Fortschrittsbalken, Arbeitspositionen mit Vorgabezeit, Beschreibung.
- Rechts im Auftrag: **Annahme-Termin**, **Abhol-Termin**, **Leihfahrzeug**, **Monteurnotiz**, **Markierungen** (Farben, Schlagworte wie „VIP“, „Wiederholter Werkstattaufenthalt“).
- Mechaniker-App: Auftrag starten/stoppen (Zeiterfassung), Abwesenheiten fließen in die Kapazität.
- Auswertungen: Auslastung, Produktivität, Termintreue.

## Vorgaben Wolfgang (17.12.)

- Werkstatttermin und Kalender mit Übersicht, was an welchen Tagen kommt
- Auslastung der Werkstatt
- Feld **„Kunde wartet“** für Aufträge, die direkt gemacht werden müssen
- Karl und Jan müssen Artikel anlegen dürfen (Feinschliff)
- Bekannt aus früheren Gesprächen: keine Fertigstellungstermine an Kunden kommunizieren (Abhol-Prognose nur intern); Online-Buchung muss abgedeckt werden; Tag 1 Abgabe, Tag 2 Reparatur

## Offen aus Gespräch 17.12.2026 (Wolfgang)

- **Aus dem Auftrag direkt in die Kasse:** Knopf am Auftrag, der die Kasse mit
  genau diesem Auftrag öffnet (Kundenanteil kassieren). Bisher muss man in der
  Kasse den Auftrag erst suchen. Beim Kassen-Test mit erledigen.
- **Leihräder:** in der Werkstatt nicht nötig; wenn, dann über Cycle Leipzig (später).
- **Go-live** nicht vor Ende Januar 2027 – Betriebsferien zwischen den Jahren
  müssen für DEV nicht eingetragen werden.

## Agenda (Stand 17.12.2026, Wolfgang)

1. **Interne Bemerkungen und Log (ein Thema):** Wo stehen interne Bemerkungen
   zum Auftrag? Der Verlauf (Chatter/Log) ist viel zu präsent und soll versteckt
   werden. Zusammen besprechen.
2. **Überblick „komplett abgerechnet?“:** Man muss sehen, welche Aufträge
   vollständig abgerechnet sind und welche nicht. Im Zusammenhang mit oder nach
   dem Kassen-Thema klären; evtl. mit einem Status (ähnlich „pausiert“) verbinden.
3. **Kasse:** Durchspielen, Knopf „Auftrag in der Kasse öffnen“ (siehe oben).

## Entscheidungen 17.12.2026

- **Teilabrechnung:** Wolfgang hat mit Sandra gesprochen – bleibt vorerst wie
  gebaut (Aufträge können nach Teilabrechnung ergänzt werden), wir schauen, ob es
  sich bewährt. Keine Sperre.
- **Grüne Tage** in der Tagesleiste nur, wenn der Laden richtig offen ist
  (aktuell nicht Mo/Di). Andere Arbeitstage sind belegbar, aber nicht planmäßig
  (grau).
- **Jan** ist im Auftrag als Mechaniker vorbelegt.
- **Fahrräder** müssen bei der Auftragserfassung angelegt werden können, inkl.
  neuer Marke/Modell.
- **Auftragsseite:** Alles zur Werkstatt in einem Block unter den Kundendaten.
