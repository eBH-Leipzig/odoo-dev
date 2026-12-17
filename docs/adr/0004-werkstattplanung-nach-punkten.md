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
  „Puffer“. Ein zweiter Mechaniker ist nur ein weiterer Eintrag; das Board zeigt
  je Tag eine Spalte pro Mechaniker. Ist nur einer angelegt, ist er vorbelegt.
* **Puffer**: Punkte pro Tag, die bei der Terminvergabe am Telefon als voll
  gelten, aber frei bleiben für „Kunde wartet“ und Aufträge nach einer Pause.
* **Pausieren gibt den Tag frei**, sonst stimmt die Auslastung nicht. Pausierte
  und „kann weiter“-Aufträge stehen im Board im Block „Einplanen“.
* Geschlossene Tage kommen aus dem Firmenkalender (Arbeitszeiten und
  Betriebsferien als globale Abwesenheit).
* Auftragsart Reparatur / Neuradmontage / Intern, damit z. B. Karls
  Neuradmontagen mit eingeplant werden.

## Folgen

* Wollen wir später doch Minuten, wird aus klein/groß 30/60 Minuten; der Aufbau
  bleibt.
* Abwesenheiten einzelner Mechaniker (Urlaub, krank) fehlen noch; bis dahin
  den Tag über Betriebsferien schließen oder Punkte anpassen.
