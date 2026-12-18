===============
eBH Veloconnect
===============

Artikel per Veloconnect vom Großhändler holen – im Kundenauftrag (Werkstatt)
und in der Bestellung beim Lieferanten.

Einrichtung (je Lieferant, nur Admins)
======================================

Kontakt › Formalia › **Veloconnect**: Häkchen, Adresse des Veloconnect-Servers,
Benutzer, Passwort (trägt Wolfgang selbst ein), Testmodus. „Verbindung prüfen“
fragt das Profil des Lieferanten ab und zeigt die angebotenen Funktionen.

Benutzung
=========

* Auftrag oder Bestellung › **Artikel über Veloconnect**: Lieferant,
  Artikelnummer (aus dem Webportal des Lieferanten), Menge → **Holen** zeigt
  Bezeichnung, EK, UVP, EAN, Hersteller, Verfügbarkeit → **Übernehmen**.
* Gibt es den Artikel schon (gleiche Lieferanten-Artikelnummer oder gleiche EAN),
  wird er genommen und der EK aktualisiert; sonst wird er angelegt (Lagerartikel,
  EAN als Barcode, UVP als Verkaufspreis, Lieferant mit Artikelnummer und EK).
* In der Bestellung nur Artikel des Lieferanten dieser Bestellung.
* Für ClaudIA (JSON-RPC): ``res.partner.ebh_vc_artikel(nummer)`` (nur lesen) und
  ``ebh_vc_artikel_anlegen(nummer)``.

Noch nicht
==========

* Suche per EAN (geht im Standard nur über die Textsuche des Lieferanten).
* Bestellung per Veloconnect übermitteln (CreateOrder/FinishOrder).

Technik: Veloconnect 1.x, XML-POST (GetItemDetails), GetProfile per URL-Parameter.
Grundlage: Schemas und Beispiele unter github.com/veloconnect.

Historie
========

* 20.0.1.0.0: Verbindung prüfen, Artikel holen und anlegen, Dialog in Auftrag und
  Bestellung.
