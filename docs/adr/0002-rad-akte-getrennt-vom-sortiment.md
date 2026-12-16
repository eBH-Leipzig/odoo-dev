# 0002 Rad-Akte getrennt vom Sortiment

Jedes Fahrrad beim Kunden bekommt eine eigene Rad-Akte (`ebh.fahrrad`) im Modul `ebh_fahrrad`, getrennt von Artikeln und Seriennummern. Marken und Modelle bilden einen eigenen Katalog.

## Status

Angenommen (Wolfgang, 17.12.2026)

## Kontext

Beim Kunden gibt es zwei Arten von Rädern:

1. **Räder, die wir verkauft haben.** Sie existieren als Artikel mit Seriennummer (EBH-Nummer aus dem Wareneingang, Rahmennummer nach Endmontage).
2. **Fremde Räder**, die Kunden in die Werkstatt bringen: beliebige Hersteller, oft ohne saubere Daten, teils ohne Rahmennummer.

Werkstatt, Leasing und Versicherung brauchen für beide Arten dieselbe Akte (Kunde, Marke/Modell, Rahmennummer, Leasinggesellschaft, Servicepaket, Versicherung). Odoo-Standard bietet dafür nichts Passendes:

- `stock.lot` merkt sich zwar die belieferten Kunden, hängt aber an einem Artikel und an der Lagerlogik. Für jedes fremde Rad müsste es einen Schein-Artikel im Sortiment geben, Leasing/Versicherung/Besitzerwechsel passen nicht dazu.
- `fleet` ist für den eigenen Fuhrpark (Firmenwagen) gedacht.

## Entscheidung

1. **Eigenes Modell `ebh.fahrrad`** für alle Räder beim Kunden, mit Chatter (Änderungen protokolliert).
2. **Beim Verkauf wird kopiert, nicht verknüpft:** Wird ein Artikel aus einer Kategorie mit „Fahrräder: Rad-Akte beim Verkauf anlegen“ (`product.category.ebh_fahrrad`, gilt für Unterkategorien) mit Seriennummer an einen Kunden geliefert (Lieferung oder Kasse), legt Odoo die Akte an. Kopiert werden Marke/Modell (über das Modell, das auf den Verkaufsartikel zeigt; sonst Artikelname als Bezeichnung), EBH-Nummer (= Seriennummer) und Rahmennummer (= „Interne Referenz“ der Seriennummer). Der Verweis auf Seriennummer, Artikel und Lieferung bleibt nur als Herkunft („bei uns gekauft“). Danach hängt die Akte nicht mehr am Sortiment.
3. **Modellkatalog getrennt vom Sortiment:** `ebh.fahrrad.marke` (nur bewusst anlegen, nur Verkauf-Admins; keine Schnellanlage beim Tippen) und `ebh.fahrrad.modell` mit optionalem Verkaufsartikel, passenden Ersatzteilen und Notizen/Diagnosen. Jede Marke bekommt automatisch das Platzhalter-Modell „unbekannt“.
4. **Rahmennummer** wird gespeichert, wie sie eingegeben wurde (Hersteller schreiben sie unterschiedlich, gesucht wird nach dem Original; Vorgabe Wolfgang 17.12.2026). Nur zum Vergleichen und Suchen gibt es eine zweite, intern normalisierte Fassung (Großbuchstaben, ohne Leer-/Trennzeichen). Darüber ist die Rahmennummer unter aktiven Rädern eindeutig. Besitzerwechsel = Kunde an der vorhandenen Akte ändern.
5. **Weitere Nummer** als freies Feld (BikeID, Seriennummer des Herstellers o. ä.), durchsuchbar.
6. **Leasing beim Verkauf:** Geht der Verkaufsauftrag an eine Leasinggesellschaft (Stichwort „Leasinggesellschaft“ am Kunden oder Rechnungsempfänger), wird sie an der Akte eingetragen; Kunde der Akte ist die Lieferadresse (der Fahrer). Servicepaket, Vertrag und Versicherung kommen mit dem Leasing-Baustein.

## Folgen

- Fremde und eigene Räder sehen in Werkstatt und Leasing gleich aus; „Bei uns gekauft“ ist sichtbar und filterbar.
- Artikel können umbenannt oder archiviert werden, ohne Räder beim Kunden zu verändern.
- Die Datenübernahme aus Cycly/JTL legt Räder direkt als `ebh.fahrrad` an (`ebh_aus_seriennummer()` für Räder mit Seriennummer).
- Kassenverkäufe ohne Kunden legen keine Akte an – bei Radverkäufen an der Kasse muss ein Kunde gewählt sein.
- Offen: Rückgabe/Storno eines verkauften Rads (Akte bleibt bisher bestehen), Leasing-/Versicherungsverträge als eigene Datensätze, Datenblatt (Eigenschaften) am Modell.
