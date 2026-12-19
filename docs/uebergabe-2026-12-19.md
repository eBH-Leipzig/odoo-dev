# Übergabe 19.12.2026 (nachts) – Stand für den nächsten Chat

Kurzfassung für einen frischen Chat. Ausführlich: `docs/AENDERUNGSPROTOKOLL.md`
(alle Änderungen) und `docs/werkstatt-anforderungen.md` (Agenda Punkte 8–15 mit
Entscheidungen von Wolfgang).

## Nächstes Thema

**Agenda Punkt 14 – Suche wie in Cycly:** eine Suche für alles (Kunden, Aufträge,
Räder, Artikel); Bruchstücke in beliebiger Reihenfolge („mar sch“ findet „Markus
Schöneberger“); Telefonnummer nach wenigen Ziffern (Leerzeichen, Striche, +49/0 egal);
Ergebnisliste gemischt: Kunden und darunter gleich ihre Aufträge, alles anklickbar.
Erst die Cycly-Suche ansehen (nur lesen).

**Erledigt 19.12.2026 (Nacht):** Suchfeld oben in der Leiste gebaut (`ebh_auftrag`
20.0.1.18.0, siehe Änderungsprotokoll). Wartet auf Rückmeldung von Wolfgang nach dem
Ausprobieren auf DEV. Wolfgang hat es ausprobiert („sehr schön geworden“); Suchfeld
danach weiß gemacht (20.0.1.18.1, war auf der dunklen Leiste kaum zu sehen).
Offen, nächster Chat: im Klappmenü eigene Gruppe „Partner & Lieferanten“ statt alles
unter „Kunden“ mit Schild? Wolfgang fragen, dann ggf. mit anderen Kleinigkeiten bündeln.

## Veloconnect – Stand (Modul `ebh_veloconnect` 20.0.1.5.1)

- Am Lieferanten (Formalia › Veloconnect): Adresse, Benutzer, Passwort, Testmodus,
  „Verbindung prüfen“.
- Dialog „Artikel über Veloconnect“ (Auftrag und Bestellung): Suche über
  Lieferanten-Nr., EAN, Herstellernummer oder Text; Trefferliste mit „Nehmen“.
  Neue Artikel landen in der Kategorie **„Neue Artikel“** (ungeprüft, in der
  Artikelauswahl ausgeblendet). Vorhandene werden über Lieferanten-Nr. oder EAN erkannt.
- Auftragsposition: Spalte „Lieferant“ (dort wird nachbestellt; Veloconnect setzt sie).
  Bestellung: Spalte „Billiger bei“; Bestellvorschlag: gleicher Hinweis.
- Bestellung: „Veloconnect prüfen“ (Warenkorb anlegen, Preise/Verfügbarkeit in den
  Verlauf, Rollback – nichts bestellt) und „Per Veloconnect bestellen“ (nur auf Klick).
- Live getestet mit Hartje: Abruf, Suche, Bestellprüfung (P00015 = Cycly-Nachorder 269).

### Offen bei Veloconnect

- **Passwörter** bei 11 Lieferanten fehlen (Hartje hat seins). Trägt **Wolfgang**
  selbst ein – Claude gibt keine Passwörter ein und liest sie nirgends aus.
- **Echter Bestelltest:** bei **Lindlau** (Stornierung bis 4.1. möglich), erst wenn
  Wolfgang Passwort eingetragen, Testmodus selbst ausgeschaltet und Artikel genannt
  hat; vorher „prüfen“, dann Artikel/Menge/Summe zeigen und **ausdrückliches Ja**
  abwarten. Hartje erst nach deren Weihnachtspause.
- Nie unbeaufsichtigt oder per geplanter Aufgabe bestellen.

## DEV-Daten (odoo-dev.ebike-haus.de, DB dev_db)

- Lieferanten aus Cycly angelegt (Kontaktart Partner & Lieferant). Veloconnect aktiv
  (Testmodus) bei ABUS 42, BBF 44, bike-components 45, Böttcher 47, GROFA 50,
  Hartje 40, Corratec/iko 52, Lindlau 41, MAGURA 55, Paul Lange 57, Scott 62,
  Texlock 65.
- Kategorie „Neue Artikel“ (id 35). Testartikel aus Veloconnect: Brennabor (24),
  CONTEC Hinterrad (25), OSRAM Leuchten-Set (26), CONTEC Belag (aus Dialogtests).
- Bestellungen: P00011 Hartje (Brennabor für S00010, „Für Auftrag“ verknüpft),
  P00015 Hartje (Test aus Cycly-Nachorder 269, nur geprüft). Alles Testdaten.

## Offene Fragen an Wolfgang (nicht vergessen)

- Herstellernummer am Artikel speichern? → bei Punkt 15 (Artikelstamm) klären.
- „Claudia Silbermeier (KI)“-Dublette: Sonstige oder archivieren?
- Brennabor-Rad: braucht es eine Kategorie „Fahrräder“ (ohne Motor, mit EBH-Nummer)?

## Technik-Notizen (lokal)

- Tests: siehe CLAUDE.md; lokal Odoo unter `/home/claude/odoo20`, venv `venv20`,
  Test-DB `ci_test`, Postgres auf Port 5433 (stirbt gelegentlich – neu starten).
- DEV per JSON-RPC aus dem eingeloggten Chrome-Tab (`/web/dataset/call_kw`).
- Push auf `dev` → GitHub Actions testet und deployt; PR nach `main` nur nach
  Freigabe, Merge macht der Programmierer.
