=============
eBH Fahrräder
=============

Rad-Akte je Kunde (eigene und fremde Räder), Marken und Modelle.
Entscheidung und Hintergrund: ``docs/adr/0002-rad-akte-getrennt-vom-sortiment.md``.

Bedienung
=========

* App **Fahrräder**: alle Räder, Filter „Bei uns gekauft“, „Fremde Räder“,
  „Leasing“, „Ohne Rahmennummer“; Suche nach Rahmennummer, EBH-Nummer, Kunde.
* Am Kunden: Knopf **Fahrräder** oben rechts.
* **Katalog › Marken / Modelle**: nur Verkauf-Administratoren dürfen anlegen.
  Jede Marke hat das Modell „unbekannt“.
* Fremdes Rad: im Kunden auf „Fahrräder“ › Neu, Marke und Modell wählen
  (sonst „unbekannt“ und Bezeichnung als Freitext).

Automatik beim Verkauf
======================

Voraussetzungen in der Datenbank:

* An der Artikelkategorie „eBikes“ ist „Fahrräder: Rad-Akte beim Verkauf
  anlegen“ angehakt (gilt für alle Unterkategorien).
* Rad-Artikel haben Seriennummern. Seriennummer = EBH-Nummer, die Rahmennummer
  kommt bei der Endmontage in das Feld „Interne Referenz“ der Seriennummer.
* Damit Marke/Modell übernommen werden, zeigt das Modell im Katalog auf den
  Verkaufsartikel. Sonst wird der Artikelname als Bezeichnung übernommen.

Wird so ein Rad an einen Kunden geliefert (Lieferung oder Kasse mit Kunde),
legt Odoo die Akte an und kopiert die Daten. Danach hängt sie nicht mehr am Artikel.

API
===

* ``ebh.fahrrad.ebh_aus_seriennummer(lot, partner, picking=False)``
* ``ebh.fahrrad.marke.platzhalter_modell()``

Versionen
=========

* 20.0.1.3.0 – Kilometerstände mit Datum (aus dem Werkstattauftrag), Feld
  „Artikelnr. Hersteller“ für Garantiefälle.
* 20.0.1.2.0 – Marke und Modell lassen sich beim Anlegen eines Rads direkt neu
  eintippen (alle Mitarbeiter dürfen Marken/Modelle anlegen, nicht löschen).
* 20.0.1.1.0 – Rahmennummer wie eingegeben (Vergleich/Suche ohne Leer- und Trennzeichen), Feld „Weitere Nummer“, Leasinggesellschaft beim Verkauf automatisch.
* 20.0.1.0.1 – Kaufdatum in Ortszeit (nicht UTC).
* 20.0.1.0.0 – erste Version.
