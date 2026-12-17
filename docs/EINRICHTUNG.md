# Einrichtungs-Checkliste Odoo 20 (eBike-Haus)

Wird in **DEV** (`odoo-dev.ebike-haus.de`) und später in **PROD** (`odoo.ebike-haus.de`)
gleich abgearbeitet. Neue Einrichtungspunkte kommen hierher, nicht in Code.
Grundlage: Dokument „Odoo-Neuaufbau auf Odoo 19: Bestand und Reihenfolge“ (23.10.2026), seit 16.12.2026 auf Odoo 20.
Jede Ausführung wird in [`AENDERUNGSPROTOKOLL.md`](AENDERUNGSPROTOKOLL.md) eingetragen.

Grundsatz: Standard vor Code. 1 Standard → 2 Einstellung/Recht → 3 Standard-Werkzeug
(Eigenschaften, Stichwörter, Aliase, Automatisierungsregeln) → 4 Feld `x_…` →
5 eigenes Modul. Testdaten werden nicht übernommen.

**Automatisch:** `bash ops/einrichten.sh dev|prod` (siehe [`BETRIEB.md`](BETRIEB.md)) erledigt alle Punkte unten
außer den folgenden. Wer hier etwas Neues einrichtet, ergänzt es auch in
`ops/einrichtung.py` (bzw. den Daten in [`einrichtung/`](einrichtung/)), sonst fehlt es auf PROD.
Von Hand bleiben: IBAN (falls nicht per `EBH_IBAN`), Passwörter, API-Schlüssel, E-Mail,
Abgleich Kontenrahmen mit Collmex/Steuerberater, Sommerbeginn.

Status: `[ ]` offen · `[x]` erledigt · `[~]` teilweise / mit Anmerkung

## Phase 1 – Apps

| Punkt | DEV | PROD |
|---|---|---|
| Verkauf (`sale_management`), Lager (`stock`), Kasse (`point_of_sale`), Kasse↔Verkauf (`pos_sale`), Einkauf (`purchase`) | [x] | [ ] |
| Rechnungsstellung (`account`) + Deutschland (`l10n_de`) – **Achtung:** Odoo lädt dabei bei Land DE automatisch SKR03 → **sofort danach auf SKR04 umstellen, bevor irgendetwas gebucht wird** (geht nur bei 0 Buchungszeilen) | [x] | [ ] |
| Automatisierungsregeln (`base_automation`), Projekt (`project`, für Posteingang) | [x] | [ ] |
| Sprache Deutsch, Zeitzone Europe/Berlin (alle Benutzer) | [x] | [ ] |

## Firma und Buchhaltung

| Punkt | DEV | PROD |
|---|---|---|
| Firma: eBike-Haus.de GmbH, Johannisplatz 21, 04103 Leipzig, Tel. 0341 97854310, leipzig@ebike-haus.de | [x] | [ ] |
| Währung EUR, Standard-Preisliste auf EUR | [x] | [ ] |
| Kontenrahmen **SKR04** (`de_skr04`, laut Cycly-Kontenplan). PROD: vorher mit Collmex und Steuerberater abgleichen | [x] | [ ] |
| Preise: Firmeneinstellung „inklusive Steuer“; an jeder Einkaufssteuer „exklusive“ (Einkauf netto) | [x] | [ ] |
| Steuerzuordnung „Geschäftspartner EU (mit USt-ID)“: **„USt-ID erforderlich“ einschalten**; EU-Lieferanten mit Land und USt-ID anlegen | [x] | [ ] |

## Einstellungen

| Punkt | DEV | PROD |
|---|---|---|
| Varianten, Seriennummern, Lagerorte einschalten | [x] | [ ] |
| Verkauf: Abrechnung nach bestellter Menge | [x] | [ ] |
| Seriennummern auf Rechnungen anzeigen | [x] | [ ] |
| Incoterms aus | [x] | [ ] |

## Lager

| Punkt | DEV | PROD |
|---|---|---|
| Lager „Laden Leipzig“ (WH) und „Außenlager“ (AUS, Nachschublager) | [x] | [ ] |
| Vorgangstypen Ausgang und Kasse: Reservierung „manuell“ | [x] | [ ] |
| Vorgangstyp Eingang: neue Seriennummern erlauben, Etiketten drucken (Brother-Format folgt) | [~] | [ ] |
| Nummernkreis „Fahrradnummer“: Präfix EBH-, 4 Stellen; an jedem Fahrrad-Artikel als Seriennummern-Sequenz | [~] | [ ] |

## Artikel

| Punkt | DEV | PROD |
|---|---|---|
| Kategorien nach alter Shop-Struktur (siehe Änderungsprotokoll 23.10.), Kassen-Kategorie „Fahrräder“ | [x] | [ ] |
| Attribute Farbe, Rahmengröße | [x] | [ ] |
| Eigenschaften (Datenblatt) an „eBikes“ **und jeder Unterkategorie** – Odoo nutzt nur die Definition der eigenen Kategorie (Liste aus Prototyp `ebh_datenblatt/data/merkmale.xml`) | [x] | [ ] |
| Artikel „Freiposition“ (Referenz FREI, nicht lagergeführt, 19 %, in der Kasse) | [x] | [ ] |
| Automatisierungsregel: neuer Artikel ohne Interne Referenz bekommt die nächste Nummer (Start 57000) | [x] | [ ] |

## Kontakte

| Punkt | DEV | PROD |
|---|---|---|
| Felder `x_keine_werbung` (Ja/Nein) und `x_keine_werbung_grund` (Widerspruch des Kunden / Interne Entscheidung) über den Entwicklermodus, im Kontaktformular anzeigen | [x] | [ ] |

## Finanzen (aus Cycly)

| Punkt | DEV | PROD |
|---|---|---|
| Journale: Postbank (1801, IBAN), Kasse Büro (1601), PayPal (1811), Kartenzahlung (3610 Transit Kartenzahlung) | [x] | [ ] |
| Konto 4401 Erlöse 19 % USt Vermietung | [x] | [ ] |
| Rechnungstext „Das Rechnungsdatum entspricht dem Leistungsdatum.“ | [x] | [ ] |
| Kontonummern mit Collmex/Steuerberater abgleichen (Cycly-Nummern wirken teils wie SKR03) | [ ] | [ ] |

## Partner (aus Cycly)

| Punkt | DEV | PROD |
|---|---|---|
| Stichwörter Privatkunde, Geschäftskunde, Leasinggesellschaft, Versicherer, Hersteller | [x] | [ ] |
| 13 Leasinggesellschaften, 4 Versicherer mit Servicepaketen/Tarifen in den Notizen, Debitorennummer als Referenz | [x] | [ ] |
| Öffnungszeiten Di–Sa 10–18 als Firmenkalender; Ausnahmen (Winter, Weihnachten) | [~] | [ ] |

## Werkstatt

| Punkt | DEV | PROD |
|---|---|---|
| Pausengründe (Werkstatt › Konfiguration): Teile warten, Garantiefreigabe warten, Kundenfreigabe warten, Versicherungsfreigabe warten, Fahrrad warten | [x] | [ ] |
| Kategorie „eBikes“: „Fahrräder: Rad-Akte beim Verkauf anlegen“ | [x] | [ ] |
| Abrechnungshinweise und „Rechnungen gehen an“ an Leasing/Versicherung/Hersteller | [x] | [ ] |
| Mechaniker (Werkstatt › Konfiguration › Mechaniker): Jan 10 Punkte/Tag, Puffer 2; Karl 6 Punkte/Tag, Puffer 1 – Startwerte, nach Erfahrung anpassen | [x] | [ ] |
| Apps „Mitarbeiter“ (`hr`, kommt mit `ebh_auftrag`) und „Abwesenheiten“ (`hr_holidays`) installiert | [x] | [ ] |
| Firmen-Arbeitszeit = Laden-Öffnungszeiten, Typ „variabel“: Winterzeiten Mi–Fr 10–18 (11.11.2026–28.02.2027), Di–Sa 10–18 (02.03.–10.11.2027) – jedes Jahr verlängern (Quelle: Cycly › Öffnungszeiten) | [x] | [ ] |
| Globale Abwesenheiten: Weihnachtspause 24.12.2026–02.01.2027, Feiertage Sachsen 2027 (bundesweite legt Odoo selbst an, auf Deutsch umbenannt; Reformationstag, Buß- und Bettag, Weihnachten 2027 ergänzt) | [x] | [ ] |
| Arbeitszeit „Werkstatt (Winter Mo–Fr, Sommer Di–Sa)“, variabel, je 10–18 (Wolfgang 17.12.); Mitarbeiter Jan Müller und Karl Pfeiffer damit angelegt und mit den Mechanikern verknüpft | [x] | [ ] |
| **Sommerbeginn** steht noch nicht fest (Januar bis Ostern möglich): Platzhalter 01.03.2027. Wenn entschieden, in **beiden** Arbeitszeiten (Laden und Werkstatt) das Ende Winter und den Beginn Sommer anpassen | [ ] | [ ] |
| Werkstatt-Größe an den Arbeitswerten (klein/groß) – kommt mit den Arbeitswerten aus Cycly | [ ] | [ ] |

## Kasse

| Punkt | DEV | PROD |
|---|---|---|
| Kasse „Laden Leipzig“ für zwei Arbeitsplätze; Journal „Kasse Laden“ (Konto mit SKR04 abgleichen); Zahlarten „Bar“ und „Karte (Terminal separat)“ | [x] | [ ] |

## Benutzer und Rechte

| Punkt | DEV | PROD |
|---|---|---|
| Je Mitarbeiter ein Benutzer (aus Cycly: Wolfgang, Sandra = Admin; Karl, Jan = Benutzer); Artikel anlegen nur für Admins (Odoo 20: Recht „Produkte erstellen“). **Vorerst ohne Passwort, gearbeitet wird nur mit `admin`; Passwörter erst, wenn es produktiv wird (Vorgabe Wolfgang, 17.12.2026)** | [x] | [ ] |
| Benachrichtigungen „in Odoo“ statt per Mail | [x] | [ ] |
| Später: technischer Benutzer „Claude“ mit eingeschränkten Rechten | [ ] | [ ] |

## E-Mail

| Punkt | DEV | PROD |
|---|---|---|
| Adressen kd@, partner@, bounce@ als echte Adressen, ein Postfach für Odoo | [ ] | [ ] |
| Alias: nicht zugeordnete Mails landen als Aufgabe im Projekt „Posteingang“ | [ ] | [ ] |

## Anmerkungen DEV (23.10.2026)

- **Kontenrahmen:** SKR04 war auf DEV schon geladen (über `ebh_base`), 0 Buchungen.
- **EU-Steuerzuordnung:** „USt-ID erforderlich“ eingeschaltet. EU-Firmen mit USt-ID → steuerfrei, EU-Privatkunden → deutsche USt.
- **Wareneingang:** Neue Seriennummern erlaubt und Etikettendruck an; Etikettenformat (Brother QL-810W) folgt.
- **Fahrradnummer:** Nummernkreis `ebh.fahrrad` (EBH-0001) angelegt. Zuordnung zu Fahrrad-Artikeln, sobald es welche gibt (Phase 4).
- **Artikelnummer:** Nummernkreis `ebh.artikelnummer` ab **57000** (höchste Cycly-SKU am 23.10.: 56262, Puffer bis zum Umzug). Zwei Regeln: eine für Artikel mit
  einer Variante, eine für Artikel mit mehreren Varianten. Getestet: ohne Nummer → 56263; mitgegebene Nummer bleibt;
  Varianten bekommen je eine Nummer. Testdaten gelöscht, Zähler danach auf 57000 gesetzt.
- **Kasse:** Journal „Kasse Laden“ (KAS), Konto **1600** wie in Cycly (Odoo hatte 1601 vergeben; in Cycly ist 1601 „Kasse Büro“).
  Zahlart „Karte“ bucht vorerst auf das Bank-Journal; Cycly nutzt dafür 3610 „Transit Kartenzahlung“ → beim Collmex-Abgleich klären.
- **Rechte:** Im Standard dürfen nur „Administrator“-Rollen (Verkauf/Lager) Artikel, Kategorien und Attribute anlegen. Mitarbeiter
  bekommen deshalb „Benutzer“-Rollen, nicht „Administrator“. Benutzer gibt es noch nicht (nur `admin`, Benachrichtigung „in Odoo“).
- **Nachschub:** Laden Leipzig wird aus dem Außenlager nachgeschoben (Lager › Nachschub aus „Außenlager“).
- **Vorgefunden, nicht von Claude:** Artikel „kaffee“ (Testdatum?) und Modul `ebh_mail` (installiert, Code noch nicht im Repo – ITler arbeitet daran).

- **Datenblatt:** Bei neuen Fahrrad-Artikeln „Kassensystem“ anhaken und die Kassen-Kategorie „Fahrräder“ setzen (Odoo setzt das nicht automatisch).
- **`ebh_base`:** bleibt installiert (ab 19.0.1.1.0 nur Apps + Einrichtungs-Prüfung, keine Daten). Prüfung per JSON-RPC: `res.company.ebh_get_setup_status()`.

## Anmerkungen DEV Odoo 20 (16.12.2026)

- DEV wurde für Odoo 20 neu angelegt und nach dieser Liste neu eingerichtet (Änderungsprotokoll 16.12.). Häkchen DEV gelten für Odoo 20.
- **Unterschiede zu Odoo 19:** keine Preisliste und keine Kasse ab Werk (beides anlegen); Konto 1600 fehlt im SKR04 (aus dem Kassen-Journal umbenennen);
  Firma braucht das Bundesland, sonst wird die St.-Nr. abgelehnt; kein Feld für die HRB (steht in der Fußzeile);
  Code in Automatisierungsregeln nur mit `rec.write()`.
- **Datenblatt** und **Artikelnummer-Regeln** liegen jetzt als Vorlage in [`einrichtung/`](einrichtung/) und werden von dort übernommen.

## Zu klären

- Fahrradnummer: Dokument sagt 4 Stellen (EBH-0001), der Prototyp nutzte 6 Stellen (EBH-000001).
  Umgesetzt wird laut Dokument (4 Stellen); bei mehr als 9999 Rädern springt die Nummer auf 5 Stellen.
- TSE: angefragt (initOS, Intero), noch nicht gekauft (Stand 23.10.2026).
