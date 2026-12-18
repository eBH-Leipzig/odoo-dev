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

* Auftrag oder Bestellung › **Artikel über Veloconnect**: Lieferant, Suche
  (Artikelnummer des Lieferanten, EAN, Herstellernummer oder Text), Menge →
  **Suchen**. Ist es eine Artikelnummer des Lieferanten, kommt der Artikel sofort.
  Sonst Textsuche beim Lieferanten: passt EAN oder Herstellernummer genau, nur
  dieser Treffer; sonst eine Liste (max. 20) mit **Nehmen**. Angezeigt werden
  Bezeichnung, Artikel-/Herstellernummer, EAN, EK, UVP, Verfügbarkeit, Menge →
  **Übernehmen**.
* Gibt es den Artikel schon (gleiche Lieferanten-Artikelnummer oder gleiche EAN),
  wird er genommen und der EK aktualisiert; sonst wird er angelegt (Lagerartikel,
  EAN als Barcode, UVP als Verkaufspreis, Lieferant mit Artikelnummer und EK).
* In der Bestellung nur Artikel des Lieferanten dieser Bestellung.
* Für ClaudIA (JSON-RPC): ``res.partner.ebh_vc_artikel(nummer)``,
  ``ebh_vc_finden(eingabe)`` (nur lesen) und ``ebh_vc_artikel_anlegen(nummer)``.
* Was die Textsuche findet, entscheidet der Lieferant (Standard: Artikelnummer und
  Beschreibung; EAN und Herstellernummer je nach Lieferant).

Noch nicht
==========

* Bestellung per Veloconnect übermitteln (CreateOrder/FinishOrder).

Technik: Veloconnect 1.x, XML-POST (GetItemDetails, CreateTextSearch +
SearchResult als ITEM_DETAIL, sonst ID_ONLY), GetProfile per URL-Parameter.
Grundlage: Schemas und Beispiele unter github.com/veloconnect.

Historie
========

* 20.0.1.0.0: Verbindung prüfen, Artikel holen und anlegen, Dialog in Auftrag und
  Bestellung.
* 20.0.1.1.0: Suche über EAN, Herstellernummer und Text mit Trefferliste.
