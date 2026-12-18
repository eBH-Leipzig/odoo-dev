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
  Artikel in einer Fahrrad-Kategorie werden automatisch auf Lagerbestand,
  Seriennummer und Nummernkreis „Fahrradnummer“ (EBH-) gestellt.

Räder im Lager (ab 20.0.1.4.0)
==============================

* **Wareneingang:** „Einbuchen“ vergibt fehlende EBH-Nummern selbst (von Hand
  eingetragene bleiben) und schreibt sie in den Verlauf; die Nummer kommt auf
  den Karton. Rahmennummer bleibt leer.
* Knöpfe statt „Validieren“: Einbuchen (Eingang), Ausliefern (Lieferung),
  Umlagern (intern).
* **Angebot/Auftrag:** nur das Modell, keine Nummer nötig.
* **Aufbau:** Im Auftrag an der Rad-Position „Rad (EBH-Nr.)“ wählen (nur Räder
  dieses Modells im Bestand) und die Rahmennummer eintragen. Die Lieferung nimmt
  genau dieses Rad; steht es noch im Außenlager, kommt ein Hinweis.
* **Fahrräder › Räder im Bestand:** EBH-Nr., Modell, Lager, Rahmennummer,
  „Aufgebaut“ (= Rahmennummer eingetragen). Rahmennummer auch direkt in der
  Liste nachtragen (z. B. Ausstellungsrad).
* Rahmennummern sind eindeutig (Vergleich ohne Leer-/Trennzeichen). Eine
  spätere Korrektur am Rad wird in die Rad-Akte übernommen.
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

Einkauf Räder (ab 20.0.1.6.0)
=============================

* **Katalog › Grundsortiment:** je Rad-Variante „Grundsortiment“ und Sollmenge
  (meist 1) – soll immer da sein (Laden + Außenlager zusammen).
* **Lieferant › Verkauf & Einkauf:** „Räder pro Bestellung“ (Schwelle, z. B.
  VanMoof 4, Deruiz 10) und ein kurzer Bestellhinweis.
* **Einkauf › Aufträge › Bestellvorschlag Räder** (auch in der App Fahrräder):
  Lieferant wählen → Zeilen in der Reihenfolge Kunde wartet (rot, mit Auftrag und
  Wartetagen) → Grundsortiment fehlt (gelb) → Auffüllen bis zur Schwelle
  (Grundsortiment zuerst, dann was sich in 12 Monaten am besten verkauft hat).
  Aufgefüllt wird nur, wenn es überhaupt Bedarf gibt. Mengen änderbar,
  „Bestellung anlegen“ erzeugt die Bestellung (Entwurf).
* Gezählt: Im Lager + Unterwegs (bestätigte Bestellungen) − Für Kunden
  (bestätigte, noch nicht gelieferte Aufträge) = Frei.
* Für ClaudIA (JSON-RPC, nur lesen):
  ``ebh.bestellvorschlag.ebh_bestellvorschlag(partner_id)``.

Nachbestellen bei Auftrag (ab 20.0.1.7.0)
=========================================

* Einstellung in der Datenbank (``ops/einrichtung.py`` → ``nachbestellen()``):
  Route „Replenish on Order (MTO)“ aktiv, Regeln „aus dem Lager, sonst
  nachbestellen“ (``mts_else_mto``), an allen Hauptkategorien.
* Kunde kauft, was nicht da ist → Odoo legt beim Bestätigen eine **Anfrage**
  beim Lieferanten an (Entwurf, nichts wird verschickt). Alle Kundenaufträge für
  einen Lieferanten sammeln sich in **einer** Anfrage (Partner „Anfragen
  bündeln: immer“ ist jetzt Standard).
* Steht das Rad im Außenlager, wird nichts bestellt (umlagern). Artikel ohne
  Lieferant werden nicht nachbestellt, der Auftrag geht trotzdem durch.
* Bestellvorschlag zählt die Anfrage mit („In Anfrage“), „In Bestellung
  übernehmen“ ergänzt sie statt eine zweite Bestellung anzulegen.
* Einbuchen: die Ware wird für den Kunden reserviert; im Verlauf des Eingangs
  steht „Für Kunden: …“, im Kundenauftrag „Eingetroffen mit …“.
* „Entsperren“ an fertigen Lagervorgängen nur für Admins.
