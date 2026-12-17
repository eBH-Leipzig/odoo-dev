============
eBH Aufträge
============

Rad am Auftrag und Rechnungsempfänger je Auftragsposition, für Verkaufs- und
Werkstattaufträge. Entscheidung: ``docs/adr/0003-rechnungsempfaenger-je-position.md``.

Bedienung
=========

* Im Auftrag oben **Fahrrad** wählen (Räder des Kunden bzw. der Lieferadresse).
* In jeder Position Spalte **Zahlt**: Oben stehen die passenden Empfänger mit
  Rolle („· Kunde“, „· Leasing“, „· Versicherung“, „· Hersteller“), darunter
  lässt sich jeder Kontakt suchen. Vorgabe ist der Kunde.
* Sind mehrere Empfänger im Auftrag:

  * **Kundenanteil an der Kasse**: Die Kasse lädt aus dem Auftrag nur die
    Positionen, die der Kunde zahlt.
  * **„Rechnung erstellen“** erzeugt je weiterem Empfänger eine eigene Rechnung
    (Lieferadresse bleibt der Kunde). Kundenpositionen werden dabei übersprungen.

* Hat nur ein Empfänger Positionen, verhält sich Odoo wie gewohnt.

Am Partner (Firmen), Reiter **Abrechnung**:

* **Rechnungen gehen an** – wenn eine andere Firma die Rechnung bekommt
  (z. B. eurorad → AGL Active Service). Vorgeschlagen wird dann diese Firma.
* **So rechnen wir ab** – kurzer Hinweis (Portal, Mail, Token); Details im
  Partner-Handbuch.

An der Marke: **Hersteller (Garantie)** – wird als Empfänger vorgeschlagen.

API
===

* ``sale.order.ebh_empfaenger_vorschlaege()`` → ``{"<Partner-ID>": "<Rolle>"}``

Versionen
=========

* 20.0.1.0.0 – erste Version.
