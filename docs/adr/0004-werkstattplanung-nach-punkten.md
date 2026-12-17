# 0004 – Werkstattplanung nach Punkten (klein/groß) statt Vorgabezeiten

Datum: 17.12.2026 · Status: angenommen (Wolfgang)

## Kontext

In Cycly und Zeitmechanik wird die Werkstatt über Vorgabezeiten je Arbeitswert
geplant. Wolfgangs Erfahrung: Die Minuten stimmen in der Praxis nicht. Nur die
Zahl der Aufträge zu zählen, ist zu grob (acht Schlauchwechsel sind kein Tag
mit acht Fehleranalysen).

## Entscheidung

* Ein Werkstattauftrag hat **einen** Werkstatttermin (Tag). Einen eigenen
  Anliefertermin gibt es nicht, er würde nur unübersichtlich.
* Arbeitswerte haben eine **Größe**: klein (1 Punkt, z. B. Reifen-/Schlauchwechsel)
  oder groß (2 Punkte, z. B. Inspektion, Fehleranalyse). Der Auftrag übernimmt
  die Größe seiner größten Position, von Hand änderbar. Ohne Arbeitswert = klein.
* **Mechaniker** sind von Anfang an eigene Einträge mit „Punkte pro Tag“ und
  „Puffer“. Ein zweiter Mechaniker ist nur ein weiterer Eintrag. Ist nur einer
  angelegt, ist er vorbelegt.
* **Tafel** (Werkstatt › Aufträge, Vorgabe Wolfgang): Spalten nach Status, bei
  „Angenommen“ eine Spalte je Mechaniker („Angenommen · Jan“, „Angenommen · Karl“).
  In jeder Spalte die Aufträge nach Werkstatttag untereinander mit
  Tagesüberschrift, in den Mechaniker-Spalten mit Belegung („7/10“). Keine
  eigene Plan-Seite (am 17.12. kurz gebaut und wieder entfernt).
* **Puffer**: Punkte pro Tag, die bei der Terminvergabe am Telefon als voll
  gelten, aber frei bleiben für „Kunde wartet“ und Aufträge nach einer Pause.
* **Pausieren gibt den Tag frei**, sonst stimmt die Auslastung nicht. „Kann
  weiter“ bringt den Auftrag zurück nach „Angenommen“ unter „Ohne Termin“.
* **Ladenöffnung und Werkstattarbeit sind getrennt** (17.12.2026, Wolfgang):
  Die Laden-Öffnungszeiten sind die Firmen-Arbeitszeit (Odoo „variabel“:
  Winterzeiten Mi–Fr, sonst Di–Sa, jährlich neu eintragen). Feiertage und
  Betriebsferien sind globale Abwesenheiten. Jeder Mechaniker ist mit einem
  Mitarbeiter verknüpft; die Kapazität kommt aus dessen Arbeitszeit minus
  Abwesenheiten (Apps Mitarbeiter/Abwesenheiten, Odoo Community). Kein eigenes
  Öffnungszeiten-Modul. Tage ohne Mechaniker lassen sich trotzdem buchen
  (Kapazität 0, gilt als überbucht) – seltene Ausnahme, z. B. Jan im Sommer
  sonntags.
* Auftragsart Reparatur / Neuradmontage / Intern, damit z. B. Karls
  Neuradmontagen mit eingeplant werden.

## Folgen

* Wollen wir später doch Minuten, wird aus klein/groß 30/60 Minuten; der Aufbau
  bleibt.
* Winter-/Sommerzeiten müssen jedes Jahr in der Laden-Arbeitszeit verlängert
  werden.
