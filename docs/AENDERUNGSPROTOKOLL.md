# Änderungsprotokoll Odoo 20 (eBike-Haus)

Jede Änderung an DEV oder PROD mit Datum, System und Art. Grundlage für den
gleichen Aufbau in PROD. Checkliste: [`EINRICHTUNG.md`](EINRICHTUNG.md).
Vorläufer: Prototyp auf Odoo 20 (`C:\odoo-addons\AENDERUNGSPROTOKOLL.md` auf dem Laden-PC).

| Kennzeichen | Bedeutung |
|---|---|
| **[EINST]** | Einstellung, Recht, Standard-Werkzeug in der Datenbank (Stufe 2–4) – in PROD gleich nachklicken |
| **[MODUL]** | Code in `custom_addons/` – kommt per Git |
| **[SERVER]** | Server/Docker – Sache des ITlers |
| **[TEST]** | Testdaten – **nicht** übernehmen |

## 23.10.2026 – DEV (`odoo-dev.ebike-haus.de`, DB `dev_db`), durch Claude

Vorgefunden: Odoo 19.0-20261015; installiert u. a. Verkauf, Lager, Kasse, pos_sale, Einkauf,
Rechnungsstellung, l10n_de sowie `ebh_base` (19.0.1.0.1, SKR04 geladen, Firmendaten) und `ebh_mail`
(Code nicht im Repo). 0 Buchungszeilen.

| Art | Änderung | Details |
|---|---|---|
| [EINST] | Apps | `base_automation` (Automatisierungsregeln) und `project` (Projekt) installiert |
| [EINST] | Preise inkl. Steuer | Einstellung `account_price_include = tax_included` (vorher `tax_excluded`) |
| [EINST] | Einkaufssteuern netto | alle 29 Einkaufssteuern (auch inaktive): `price_include_override = tax_excluded` |
| [EINST] | Einstellungen | Varianten, Los-/Seriennummern, Lagerorte an; Abrechnung nach bestellter Menge (`default_invoice_policy = order`); Seriennummern auf Rechnungen an; Standard-Incoterm leer |
| [EINST] | Preisliste | „Default“ (USD) → „Standard“ (EUR) |
| [EINST] | Lager | „Laden Johannisplatz“/LADEN → „Laden Leipzig“/WH; „Außenlager“/AUSL → „Außenlager“/AUS; Laden wird aus Außenlager nachgeschoben (`resupply_wh_ids`) |
| [EINST] | Reservierung | Lieferaufträge und Kassen-Vorgänge beider Lager: `reservation_method = manual` |
| [EINST] | Wareneingang | Eingänge beider Lager: neue Seriennummern erlaubt, Etiketten automatisch drucken (Format folgt) |
| [EINST] | Kasse | Journal „Kasse Laden“ (KAS), Konto auf **1600** gesetzt (Odoo-Vorschlag 1601; Cycly: 1600 Kasse Laden, 1601 Kasse Büro); Zahlarten „Bar“ (Kasse Laden) und „Karte (Terminal separat)“ (Bank); Kasse „Laden Leipzig“ mit Preisliste „Standard“ |
| [EINST] | Nummernkreise | „Fahrradnummer“ (`ebh.fahrrad`, Präfix EBH-, 4 Stellen, ab 1); „Artikelnummer“ (`ebh.artikelnummer`, ab 56263 = höchste Cycly-SKU + 1) |
| [EINST] | Automatisierungsregeln | „Artikelnummer automatisch vergeben (Artikel)“ auf `product.template` und „… (Varianten)“ auf `product.product`, je beim Anlegen; Python-Code siehe Regel. Getestet (ohne Nummer, mit Nummer, 2 Varianten) |
| [TEST] | Testdaten Artikelnummer | 3 Testartikel + Testattribut angelegt und wieder gelöscht; Zähler auf 56263 zurückgesetzt |
| [EINST] | Werbesperre | Felder `x_keine_werbung` (Ja/Nein, protokolliert) und `x_keine_werbung_grund` (Widerspruch des Kunden / Interne Entscheidung, protokolliert); Ansicht `res.partner.form.ebh.werbesperre` (unter Stichwörter, Grund nur sichtbar und Pflicht bei Sperre) |
| [EINST] | Benachrichtigungen | Benutzer `admin`: „in Odoo“ statt per Mail |
| [EINST] | Artikelnummer | Startwert auf Wunsch von eBH auf **57000** gesetzt (Puffer für neue Cycly-Nummern bis zum Umzug) |
| [EINST] | EU-Steuerzuordnung | „Geschäftspartner EU (mit USt-ID)“: „USt-ID erforderlich“ eingeschaltet. Getestet: NL-Privatkunde → keine Zuordnung (deutsche USt), NL-Firma mit USt-ID → EU, DE-Kunde → Inland |
| [EINST] | Artikelkategorien | Nach alter Shop-Struktur (vor Cycly), bereinigt und von eBH freigegeben: **eBikes** (eCitybike, eTrekkingbike, eSUV, eMountainbike, eKlapprad & Kompaktrad, eGravelbike, eCargo), **Zubehör** (Akku, Bremsen, Elektronik & Display, Gepäckträger & Schutzbleche, Helme, Kette & Tretlager, Laufräder, Lenker & Vorbau, Licht, Motor, Pumpen, Reifen & Schläuche, Sattel & Sattelstütze, Schaltung, Schlösser, Ständer, Taschen & Körbe, Sonstiges), **Werkstatt** (Services & Inspektionen, VanMoof-Teile). Odoo-Standardkategorien (Goods, Services, Expenses, Food) unverändert |
| [EINST] | Kassen-Kategorie | „Fahrräder“ angelegt |
| [EINST] | `ebh_base` vorbereitet | Außenlager vom Modul abgekoppelt (Eintrag `ebh_base.warehouse_aussenlager` in `ir.model.data` gelöscht) – es ist jetzt ein normales Odoo-Lager und bleibt bei einer Deinstallation erhalten. **Deinstallation gestoppt:** `ebh_mail` (ITler) hängt von `ebh_base` ab und würde mit entfernt. Erst Abhängigkeit in `ebh_mail` lösen, dann `ebh_base` deinstallieren und aus dem Repo nehmen |
| [MODUL] | `ebh_base` 19.0.1.0.2 | Bleibt installiert (Entscheidung eBH; `ebh_mail` hängt davon ab). Lager-Daten aus dem Modul entfernt (`data/stock_warehouse_data.xml`) – Lager werden nur noch in der Datenbank gepflegt. Getestet: Neuinstallation (6/6 Tests) und Update einer alten Installation mit vorher abgekoppeltem Lager (Lager bleibt). **Wichtig:** Auf einer Datenbank mit alter Version erst das Lager abkoppeln, dann updaten – sonst löscht Odoo beim Update das Außenlager |
| [MODUL] | `ebh_base` 19.0.1.1.0 | Firmendaten (`data/res_company_data.xml`) und automatisches Laden von SKR04 (`hooks.py`) entfernt – Firmendaten und Kontenrahmen stehen in der Datenbank. Modul enthält nur noch App-Abhängigkeiten und die Einrichtungs-Prüfung `ebh_get_setup_status()` (meldet jetzt jeden Kontenrahmen ≠ SKR04). Getestet: Neuinstallation 4/4 Tests, Update von 19.0.1.0.2 (Firmendaten, SKR04, Lager bleiben). Hinweis PROD: Bei Installation lädt Odoo bei Land DE automatisch SKR03 → sofort auf SKR04 umstellen |
| [EINST] | Attribute | „Farbe“ (Anzeige Farbe) und „Rahmengröße“ (Anzeige Auswahl), beide mit Varianten; Werte legen Admins beim jeweiligen Artikel an |
| [EINST] | Datenblatt | Eigenschaften an „eBikes“ **und allen 7 Unterkategorien** (Odoo nimmt die Definition der Kategorie, in der der Artikel steht – Änderungen daher an allen 8 Kategorien gleich machen). 38 Einträge in 4 Abschnitten: Spezifikationen (Rahmenart, Rahmenmaterial, Raddurchmesser Zoll, Gewicht kg, zul. Gesamtgewicht kg, Ortung, Körpergröße cm), Antrieb (Motor, Unterstützung bis – Standard 25 km/h, Akku, Reichweite, Ladedauer, Display), Ausstattung (Schaltung … Ständer, Federwege mm), Besonderheiten. Grundlage: Prototyp `ebh_datenblatt/data/merkmale.xml`; Farbe/Rahmengröße laufen über Attribute |
| [EINST] | Artikel „Freiposition“ | Referenz FREI, Güter, nicht lagergeführt, 19 % (inkl.), in der Kasse, Kategorie Zubehör / Sonstiges |
| [TEST] | Testrad | „TEST Claude Testrad“ zur Sichtprüfung des Datenblatts angelegt und gelöscht |
| [TEST] | Testdaten EU-Regel | 3 Testkontakte und 3 Angebotsentwürfe angelegt und gelöscht (Angebotsnummern S00001–S00003 dadurch verbraucht, unkritisch) |

Hinweis: Während der Arbeit war DEV etwa eine Minute nicht erreichbar (502/500), ohne Deployment.
Danach waren alle Daten unverändert vorhanden. Ursache unbekannt → ITler.

## 29.10.2026 – Deployment DEV/PROD getrennt (Paket 0), durch Claude

Befund: DEV und PROD liefen aus einem Checkout `/docker/odoo-dev` (Branch `dev`); PROD band
damit den DEV-Code ein. Kein Backup außer Hostinger, Start immer mit `-i base`, keine Tests
vor dem Deploy. PROD (`prod_db`) enthält nur die Grundinstallation (5 Kontakte, 4 Benutzer,
keine Apps).

| Art | Änderung | Details |
|---|---|---|
| [SERVER] | SSH-Benutzer `claude` | eigener Schlüssel, Gruppe `docker`, kein sudo (eingerichtet von eBH) |
| [MODUL] | `docker-compose.yml` | Profile `dev`/`prod`, feste Volume-Namen, kein `-i base` mehr beim Start |
| [MODUL] | `ops/deploy.sh`, `ops/backup.sh` | Deploy mit Sicherung (PROD) und `-u` der eigenen Module; Backup von DB und Dateiablage nach `/docker/backups` |
| [MODUL] | `deploy.yml` | Modultests vor jedem Deploy; PROD deployt nach `/docker/odoo-prod` |
| [SERVER] | Umstellung PROD auf `/docker/odoo-prod` | offen, siehe [`BETRIEB.md`](BETRIEB.md) |

## 29.10.2026 – Agent-Regeln: PR-Freigabe nur durch den Programmierer (Vorgabe Wolfgang), durch Claude

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `CLAUDE.md` Abschnitt 8, `.zoorules` Schritt 7 | Agenten öffnen nur den PR `dev` → `main`; nie selbst mergen oder direkt auf `main` pushen – Freigabe und Merge nur durch den Programmierer. Schreibweise „eBike“ statt „E-Bike“ |
| [SERVER] | Branch-Schutz `main` | offen: PR ist Pflicht, aber 0 Freigaben verlangt und für Admins nicht erzwungen – mindestens 1 Freigabe einstellen, damit die Regel auch technisch greift (Sache des Programmierers) |

## 16.12.2026 – Umstellung auf Odoo 20 (Vorgabe Wolfgang), durch Claude

DEV-Datenbank hatte nur Einstellungen, keine echten Daten (Aussage eBH). Odoo Community kann
19 → 20 nicht selbst migrieren, OpenUpgrade 20.0 ist noch nicht fertig. Deshalb: DEV sichern,
leer neu anlegen und nach [`EINRICHTUNG.md`](EINRICHTUNG.md) neu einrichten (Einträge unten).

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | Version | `ODOO_VERSION=20.0` in `.env.example`, `Dockerfile.dev`, `docker-compose.yml`; Test-Image `odoo:20.0` in `deploy.yml`; Doku/Agent-Regeln auf 20.0 |
| [MODUL] | `ebh_base` 20.0.1.0.0 | nur Versionsnummer, Funktion unverändert |
| [MODUL] | `ebh_mail` 20.0.1.0.0 | Rechte von `ir.model.access.csv` auf das neue Odoo-20-Format `security/ir.access.csv`; `set_param`/`get_param` → `set_str`/`get_str`. Getestet gegen Odoo-20-Core: 15 Tests grün (ebh_base 6, ebh_mail 9), black/flake8 sauber |
| [MODUL] | `ops/deploy.sh` | nimmt `ODOO_VERSION` aus `.env.example` (die `.env` auf dem Server stand noch auf 19.0 und hätte das Image auf 19 gehalten); erkennt einen Wechsel der Hauptversion: DEV → Sicherung `vor-wechsel-odoo19`, Datenbank und Dateiablage neu, `-i base`; PROD → Abbruch ohne Änderung (siehe [`BETRIEB.md`](BETRIEB.md)) |
| [SERVER] | PROD auf Odoo 20 | offen, Sache des Programmierers (PROD ist noch leer, daher wie DEV neu anlegen) |

### DEV neu eingerichtet auf Odoo 20.0-20261215 (`dev_db`, 16.12.2026)

Neue leere Datenbank nach dem Deploy (Sicherung der alten: `/docker/backups/dev/20261216-124300-vor-wechsel-odoo19.dump`).

| Art | Änderung | Details |
|---|---|---|
| [EINST] | Sprache, Benutzer | Deutsch installiert; `admin`: Deutsch, Europe/Berlin, Benachrichtigung „in Odoo“ |
| [EINST] | Firma | eBike-Haus.de GmbH, Johannisplatz 21, 04103 Leipzig, **Bundesland Sachsen** (sonst lehnt Odoo die St.-Nr. ab), DE, EUR, Tel., Mail, Web, USt-ID DE340468638, St.-Nr. 231/108/18165, Fußzeile mit HRB 38554 und WEEE-Nr. (ein eigenes Feld für die Handelsregisternummer gibt es in Odoo 20 nicht) |
| [EINST] | Apps | `ebh_base` (zieht Kontakte, Verkauf, Einkauf, Lager, Kasse, Rechnungsstellung, l10n_de), `pos_sale`, `base_automation`, `project`, `ebh_mail` |
| [EINST] | Kontenrahmen | Odoo lud SKR03 → bei 0 Buchungszeilen auf **SKR04** umgestellt |
| [EINST] | Einstellungen | Preise inkl. Steuer; alle 29 Einkaufssteuern `price_include_override = tax_excluded`; Varianten, Seriennummern, Lagerorte, Seriennummern auf Rechnungen an; Abrechnung nach bestellter Menge (heißt in Odoo 20 `sale_invoice_policy`); Standard-Incoterm leer |
| [EINST] | Preisliste | Odoo 20 legt keine an → „Standard“ (EUR) angelegt |
| [EINST] | Lager | „Laden Leipzig“ (WH), „Außenlager“ (AUS) neu, Laden wird aus Außenlager nachgeschoben; Ausgang und Kasse beider Lager Reservierung „manuell“; Eingänge: neue Seriennummern, Seriennummern-Etiketten automatisch drucken |
| [EINST] | Nummernkreise | „Fahrradnummer“ `ebh.fahrrad` (EBH-, 4 Stellen, ab 1); „Artikelnummer“ `ebh.artikelnummer` (ab 57000, ohne Lücken) |
| [EINST] | Automatisierungsregeln | „Artikelnummer automatisch vergeben (Artikel/Varianten)“, Code jetzt im Repo: [`einrichtung/artikelnummer_regeln.md`](einrichtung/artikelnummer_regeln.md). Odoo 20 verbietet `rec.feld = …` im Code → `rec.write()`. Getestet: ohne Nummer → 57000, mit Nummer bleibt, 2 Varianten → je eigene Nummer; Zähler zurück auf 57000 |
| [EINST] | Kategorien | eBikes (7), Zubehör (18), Werkstatt (2) wie am 23.10.; Kassen-Kategorie „Fahrräder“ |
| [EINST] | Attribute | „Farbe“ (Farbe), „Rahmengröße“ (Auswahl), beide mit Varianten, ohne Werte |
| [EINST] | Datenblatt | 38 Eigenschaften an „eBikes“ und allen 7 Unterkategorien; Definition jetzt im Repo: [`einrichtung/datenblatt_ebikes.json`](einrichtung/datenblatt_ebikes.json) (vorher nur in der Datenbank) |
| [EINST] | Freiposition | FREI, Güter, nicht lagergeführt, 19 % inkl., in der Kasse, Zubehör / Sonstiges, Preis 0 |
| [EINST] | Werbesperre | `x_keine_werbung`, `x_keine_werbung_grund` (Widerspruch des Kunden / Interne Entscheidung), beide protokolliert; Ansicht `res.partner.form.ebh.werbesperre` nach „Stichwörter“ |
| [EINST] | EU-Steuerzuordnung | „Geschäftspartner EU (mit USt-ID)“: USt-ID erforderlich. Getestet: NL privat → keine, NL Firma mit USt-ID → EU, DE → Inland |
| [EINST] | Kasse | Journal „Kasse Laden“ (KAS), Konto **1600 Kasse Laden** (fehlt im Odoo-20-SKR04, aus dem Journal-Konto umbenannt); Zahlarten „Bar“ (Kasse Laden) und „Karte (Terminal separat)“ (Bank); Kasse „Laden Leipzig“ mit Preisliste „Standard“ (in Odoo 20 nicht automatisch angelegt) |
| [TEST] | Testdaten | Testartikel, Testattributwerte, 3 Testkontakte, 3 Angebote (S00001–S00003 verbraucht) angelegt und gelöscht |

Prüfung `ebh_get_setup_status()`: ok, keine Meldungen. Nicht übernommen (gab es auf DEV-19 auch nicht): Benutzer je Mitarbeiter.
Offen: Passwort von `admin` (stand nach der Neuanlage auf dem Odoo-Standard) – setzt Wolfgang.

### 16.12.2026 – Einrichtung aus Cycly übernommen (DEV), durch Claude

Quelle: Cycly-Einstellungen (Mitarbeiter, Benutzer, Kontenplan, Zuweisungen, Bankkonten, PSPs, Leasinganbieter, Versicherungen, Öffnungszeiten, Filialeinstellungen). In Cycly nichts geändert.

| Art | Änderung | Details |
|---|---|---|
| [EINST] | Benutzer | Wolfgang Schlicht (`wolfgang`) und Sandra Selle (`sandra`): Einstellungen + Administrator in Verkauf, Einkauf, Lager, Kasse, Buchhaltung, Projekt, „Produkte erstellen“. Karl Pfeiffer (`karl`) und Jan Müller (`jan`): Verkauf alle Dokumente, Einkauf, Lager, Kasse, Rechnungsstellung, Projekt – **ohne** „Produkte erstellen“ (neues Recht in Odoo 20, passt zur Regel „Artikel nur Admins“). Alle Deutsch, Europe/Berlin, Benachrichtigung „in Odoo“. Ohne Einladungsmail angelegt, noch ohne Passwort. Claudia (KI) noch nicht (technischer Benutzer „später“) |
| [EINST] | Postbank | Journal „Bank“ → „Postbank“ (PB), Konto **1801 Postbank**, IBAN aus Cycly als Firmenkonto hinterlegt |
| [EINST] | Kasse Büro | Journal „Kasse Büro“ (KBUE, bar), Konto **1601** |
| [EINST] | PayPal | Journal „PayPal“ (PP, Bank), Konto **1811** |
| [EINST] | Kartenzahlung | Konto 3610 → „Transit Kartenzahlung“, Typ Umlaufvermögen (wie Cycly „Zahlung - EFT → 3610“); Journal „Kartenzahlung (Terminal)“ (EC); Kassen-Zahlart „Karte (Terminal separat)“ bucht jetzt dorthin statt auf die Bank (offener Punkt vom 23.10. damit nach Cycly-Vorbild gelöst) |
| [EINST] | Vermietung | Konto **4401** „Erlöse 19 % USt Vermietung“ (Ertrag, 19 %), wie Cycly-Umsatzkategorie „Vermietung“ |
| [EINST] | Rechnungstext | Standard-Bedingungen: „Das Rechnungsdatum entspricht dem Leistungsdatum.“ (Cycly-Rechnungsbestimmung) |
| [EINST] | Öffnungszeiten | Arbeitszeitkalender „Öffnungszeiten Laden (Di–Sa 10–18 Uhr)“ als Firmenkalender. Winterzeiten (11.11.–28.02. Mi–Fr) und Weihnachtspause (24.12.–02.01.) noch nicht abgebildet |
| [EINST] | Kontakt-Stichwörter | Privatkunde, Geschäftskunde, Leasinggesellschaft, Versicherer, Hersteller |
| [EINST] | Leasinggesellschaften | 13 Firmen aus Cycly (BLS, BusinessBike, Company Bike, Deutsche Dienstrad, Eleasa/MODULAT, eurorad, JobRad, Kazenmaier, Lease a Bike, linexo/PUROBIKE, Mein Dienstrad, Radelnde Mitarbeiter/PUROBIKE, RadimDienst/Ride) mit Adresse, Telefon, Mail; Servicepakete und Marke in den internen Notizen; Cycly-Debitorennummer im Feld „Referenz“ |
| [EINST] | Versicherer | Alteos, assona (Straße fehlt in Cycly), FahrSicherung, WERTGARANTIE/Linexo – Tarife in den Notizen |

Bewusst nicht übernommen (Datenübernahme, nächster Schritt): Kunden, Lieferanten, Hersteller-Debitoren (VanMoof, Prophete, Lemmo, Deruiz u. a.), weitere Leasing-Debitoren ohne Eintrag in der Leasingliste (AGL, MLF Mercator, PEAC), Produkte, Fahrzeuge, Arbeitswerte und Stundensätze (Extern 99 €/h, Lemmo 67,23 € netto). Mitarbeiter-Arbeitspläne brauchen die App Mitarbeiter (nicht installiert).

## 17.12.2026 – Modul `ebh_fahrrad` (Rad-Akte, Marken, Modelle), durch Claude

Entscheidung: [`adr/0002-rad-akte-getrennt-vom-sortiment.md`](adr/0002-rad-akte-getrennt-vom-sortiment.md) (Wolfgang, 17.12.2026).

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `ebh_fahrrad` 20.0.1.0.0 | Modelle `ebh.fahrrad` (Rad-Akte mit Chatter), `ebh.fahrrad.marke` (mit Platzhalter „unbekannt“), `ebh.fahrrad.modell` (optional Verkaufsartikel, Ersatzteile, Notizen); Feld `ebh_fahrrad` an Artikelkategorien; Knopf „Fahrräder“ am Kunden; App „Fahrräder“. Automatische Akte bei Lieferung/Kasse eines Rads mit Seriennummer an einen Kunden. Rechte: alle internen Benutzer Räder bearbeiten, Marken/Modelle nur lesen; Verkauf-Admins alles. 9 Tests (Platzhalter, doppelte Marke/Modell, fremdes Rad, Rahmennummer normalisiert und eindeutig, Modell passt zur Marke, Verkauf legt Akte an und kopiert, Verkauf ohne Modell, Zubehör/ohne Kunde keine Akte) |
| [MODUL] | `ebh_fahrrad` 20.0.1.0.1 | Kaufdatum in Ortszeit statt UTC (Verkauf kurz nach Mitternacht stand sonst auf dem Vortag) |
| [EINST] | Kategorie „eBikes“ | „Fahrräder: Rad-Akte beim Verkauf anlegen“ angehakt |
| [TEST] | Testdaten (bleiben zum Ansehen) | Marke „TEST Marke“ mit Modell „Modell X“ ↔ Artikel „TEST eBike Modell X“ (TEST-RAD), Kunde „TEST Kunde Rad-Akte“, Seriennummer TEST-0001 (Rahmennummer TEST RN 001), Verkauf S00004 / Lieferung WH/OUT/00001 → Rad-Akte automatisch angelegt; dazu ein fremdes Rad beim selben Kunden. Löschen, sobald echte Daten kommen |
| [MODUL] | `ebh_fahrrad` 20.0.1.1.0 | Vorgabe Wolfgang: Rahmennummer wird **nicht** mehr vereinheitlicht, sondern wie eingegeben gespeichert; Eindeutigkeit und Suche über internes Vergleichsfeld. Neues Feld „Weitere Nummer“ (BikeID, Seriennr. …). Verkauf an Leasinggesellschaft trägt diese automatisch an der Akte ein (Kunde = Lieferadresse). 12 Tests |

## 17.12.2026 – Modul `ebh_auftrag` (Rechnungsempfänger je Position), durch Claude

Entscheidung: [`adr/0003-rechnungsempfaenger-je-position.md`](adr/0003-rechnungsempfaenger-je-position.md).

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `ebh_auftrag` 20.0.1.0.0 | Fahrrad am Auftrag; Spalte „Zahlt“ je Position mit Vorschlägen aus der Rad-Akte (Kunde, Leasing, Versicherung, Hersteller) oben, darunter alle Kontakte; Rechnung je Empfänger, Kundenanteil an der Kasse (Kasse lädt nur Kundenpositionen); am Partner „Rechnungen gehen an“ und „So rechnen wir ab“; an der Marke „Hersteller (Garantie)“. 10 Tests |
| [EINST] | Abrechnungshinweise | „So rechnen wir ab“ an 13 Leasinggesellschaften, 4 Versicherern und Prophete, aus dem Partner-Handbuch (JobRad: Übergabetoken, Assona: PDF im Portal, Prophete: Mail – Vorgaben Wolfgang) |
| [EINST] | Neue Partner | AGL Active Service GmbH (Debitor 11235) als „Rechnungen gehen an“ bei eurorad; Hersteller mit Stichwort und Cycly-Debitor: Prophete In Moving GmbH (12606, rechnung@prophete.de), VanMoof Netherlands B.V. (11471), Deruiz (15587), Hypaths / Lemmo (13200) – Adressen kommen mit der Datenübernahme |
| [TEST] | Testauftrag S00005 | TEST Kunde mit fremdem Test-Rad (JobRad, Assona, Marke → Prophete): Inspektion → JobRad, Verschleiß → Kunde, Unfall → Assona. „Rechnung erstellen“ → 2 Entwürfe (JobRad 99 €, Assona 180 €), Kundenposition bleibt für die Kasse offen. Testartikel TEST-INSP, TEST-VERSCH, TEST-SCHADEN |
| [ENTSCHEIDUNG] | Fehleranalyse | Keine Sonderlogik: Die Fehleranalyse (79 €/39 €) ist eine normale Arbeitsposition wie Schlauchwechsel oder Kettentausch und kommt mit den Arbeitswerten aus Cycly (Vorgabe Wolfgang, 17.12.2026) |
| [MODUL] | `ebh_auftrag` 20.0.1.1.0 | Werkstatt: Haken „Werkstattauftrag“, Status Angekündigt › Angenommen › In Arbeit › Pausiert › Abholbereit › Erledigt (Statusleiste, Tafel), Pausengrund Pflicht bei „Pausiert“, „Pausiert seit“ automatisch; App „Werkstatt“ (Aufträge, Fahrräder, Konfiguration › Pausengründe). 13 Tests |
| [EINST] | Pausengründe | Teile warten, Garantiefreigabe warten, Kundenfreigabe warten, Versicherungsfreigabe warten, Fahrrad warten – eingedeutscht statt Cycly-Begriffen („hängig“), Vorgabe Wolfgang 17.12.2026 |
| [TEST] | Werkstatt-Testdaten | S00005 als Werkstattauftrag „Pausiert – Teile warten“, S00006 neuer Werkstattauftrag „Angekündigt“ (TEST Kunde, Testrad) |
| [MODUL] | `ebh_auftrag` 20.0.1.1.1 | Spalte „Zahlt“ breiter, Namen waren abgeschnitten |
| [ENTSCHEIDUNG] | Zeilen ohne Artikel | Bleiben erlaubt (Odoo 20: Textzeile mit Menge, Preis, 19 %) – „freier Artikel ohne alles“, wird öfter gebraucht (Wolfgang, 17.12.2026). Die Kasse übernimmt sie beim Laden eines Auftrags über den Ersatzartikel der Kasse mit Beschreibung, Preis und Steuer der Zeile |
| [EINST] | Ersatzartikel Kasse | „Default Product (POS)“ → „Freie Zeile (aus Auftrag)“ umbenannt, damit Kassenbons/Auswertungen lesbar sind |

## 17.12.2026 – Werkstattplanung (`ebh_auftrag` 20.0.1.2.0), durch Claude

Entscheidung: [`adr/0004-werkstattplanung-nach-punkten.md`](adr/0004-werkstattplanung-nach-punkten.md) (Wolfgang, 17.12.2026).

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `ebh_auftrag` 20.0.1.2.0 | Am Werkstattauftrag: Werkstatttermin (ein Tag), Mechaniker, „Kunde wartet“, Auftragsart (Reparatur/Neuradmontage/Intern), Größe klein/groß aus den Arbeitswerten (von Hand änderbar), Tagesleiste mit Auslastung der nächsten 14 Tage (Klick setzt den Termin). Pausieren gibt den Tag frei, Knopf „Kann weiter“. Neues Board **Werkstatt › Plan**: oben „Einplanen“, darunter die Tage mit Spalte je Mechaniker, Ziehen zum Einplanen. Modell `ebh.mechaniker` (Punkte pro Tag, Puffer), Feld „Werkstatt-Größe“ an Dienstleistungs-Artikeln. API: `ebh.werkstattplan.ebh_auslastung()`, `ebh_plan()`, `sale.order.ebh_einplanen()`, `ebh_weiter()`. 6 neue Tests (19 gesamt) |
| [ENTSCHEIDUNG] | Kein Anliefertermin | Nur der Werkstatttermin (Tag); ein eigener Anliefertermin macht es unübersichtlich (Wolfgang) |
| [ENTSCHEIDUNG] | Klein/groß statt Minuten | Vorgabezeiten stimmen in der Praxis nicht (Wolfgang); Startwerte 10 Punkte/Tag, Puffer 2 – Annahmen von Claude, nach Erfahrung anpassen |
| [MODUL] | `ebh_auftrag` 20.0.1.3.0 | Vorgabe Wolfgang: Plan-Seite entfernt, stattdessen in **Werkstatt › Aufträge**: Spalten nach Status, „Angenommen“ je Mechaniker, darin die Aufträge nach Tag mit Tagesüberschrift und Belegung. Ziehen in eine Spalte setzt Status und Mechaniker. Knopf „Kann weiter“ an pausierten Karten. Geschlossene Tage sind in der Tagesleiste buchbar (Ausnahme, zählt als überbucht). 19 Tests |
| [EINST] | Mechaniker | Jan (Benutzer jan, 10 Punkte/Tag, Puffer 2) und Karl (Benutzer karl, 6 Punkte/Tag, Puffer 1 – Startwert für Neuradmontagen, anpassen) |
| [TEST] | Werkstatt-Testaufträge | S00007 (22.12., Kunde wartet), S00008 (23.12.), S00009 (ohne Termin), alle TEST Kunde – löschen, sobald echte Daten kommen |
| [MODUL] | `ebh_auftrag` 20.0.1.3.2 | Neuer oder umbenannter Mechaniker bekommt sofort seinen Spaltennamen auf der Tafel |
| [MODUL] | `ebh_auftrag` 20.0.1.4.0 | Kapazität aus Arbeitszeit und Abwesenheiten des mit dem Mechaniker verknüpften Mitarbeiters; Hinweis „Laden zu“ an Arbeitstagen ohne Kundenverkehr; Abhängigkeit `hr`. 20 Tests |
| [EINST] | Öffnungszeiten, Feiertage, Mitarbeiter | Apps Mitarbeiter/Abwesenheiten; Firmen-Arbeitszeit „Laden Leipzig – Öffnungszeiten“ variabel (Winter Mi–Fr, Sommer Di–Sa, aus Cycly); Weihnachtspause und Feiertage Sachsen 2027 als globale Abwesenheit; Arbeitszeit „Werkstatt Mo–Fr“; Mitarbeiter Jan/Karl ↔ Mechaniker (Entscheidung Wolfgang 17.12.: Odoo-Bordmittel statt eigenem Modul) |
| [EINST] | Werkstatt-Arbeitszeit | Vorgabe Wolfgang: Winter Mo–Fr 10–18 (Laden Mo/Di zu), Sommer Di–Sa 10–18; Sommerbeginn offen (Januar bis Ostern), Platzhalter 01.03.2027 |

## 17.12.2026 (Vormittag) – Rückmeldungen Wolfgang, durch Claude

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `ebh_fahrrad` 20.0.1.2.0 | Marke und Modell beim Anlegen eines Rads direkt neu eintippbar; alle Mitarbeiter dürfen Marken/Modelle anlegen und ändern (nicht löschen). Modell erst nach Marke wählbar |
| [MODUL] | `ebh_auftrag` 20.0.1.5.0 | Auftrag: Block „Werkstatt“ unter den Kundendaten (Fahrrad, Auftragsart, Kunde wartet, Größe, Werkstatttermin, Mechaniker, Tagesleiste); Gültigkeit und Lieferdatum bei Werkstattaufträgen ausgeblendet. Mechaniker-Feld „Im Auftrag vorbelegt“. Grün nur an Tagen mit offenem Laden, sonst grau („Ausnahme“) |
| [ENTSCHEIDUNG] | Teilabrechnung | Wolfgang/Sandra: bleibt vorerst wie gebaut, beobachten |
| [EINST] | Jan vorbelegt | Mechaniker Jan: „Im Auftrag vorbelegt“ |
| [MODUL] | `ebh_fahrrad` 20.0.1.3.0 | Kilometerstände mit Datum je Rad (Reiter „Kilometerstände“, letzter Stand im Kopf), Feld „Artikelnr. Hersteller“ |
| [MODUL] | `ebh_auftrag` 20.0.1.6.0 | Kilometerstand im Auftrag (optional) → Rad-Akte; Block „Leasing · Versicherung · Garantie“ (gelb bei Abrechnung über Dritte); Rad-/Fallangaben auf der Rechnung. **Fehler behoben:** Zahlte ein Dritter alle Positionen, ging die Rechnung an den Kunden |
| [EINST] | Benutzer ClaudIA | „ClaudIA Silbermeier“, Login ki@eBike-Haus.de (von Wolfgang angelegt), Gruppen: Verkauf alle Belege, Lager, Rechnungen, Kasse, Projekt, Abwesenheiten; Benachrichtigung in Odoo. Für MCP-Anbindung (docs/odoo-mcp-einrichten.md) |
| [BETRIEB] | DEV ohne Entwicklermodus | DEV auf dem Server startete mit `--dev=xml,reload,qweb,sql,werkzeug` und hing (Seiten luden nicht, 17.12. nachmittags). Entwicklermodus nur noch lokal über `docker-compose.local.yml`. Auf Wolfgangs Wunsch durch Claude, da Luke krank – bitte bei Gelegenheit gegenlesen |
| [EINST] | Odoo-MCP für Claude | Lokaler MCP-Server `odoo-dev` (odoo-mcp 1.3.0, JSON-2) auf ebh-ws, Benutzer ClaudIA, API-Schlüssel bis 16.01.2027. Getestet: Werkstattaufträge lesen, interne Notiz an S00005 (mit Vorschau/Freigabe, Protokoll in audit.jsonl). Anleitung: docs/odoo-mcp-einrichten.md |

## 17.12.2026 (Nachmittag) – Einrichtungs-Skript, durch Claude

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `ops/einrichten.sh`, `ops/einrichtung.py` | Richtet eine leere Odoo-20-Datenbank wie DEV ein: Apps, Firma (Sachsen, St.-Nr., Fußzeile), SKR04, Einkauf netto, EU-Steuerzuordnung, Journale Postbank/Kasse Laden 1600/Kasse Büro 1601/PayPal 1811/Kartenzahlung 3610, Konto 4401, Rechnungstext, Einstellungen, Preisliste, Lager Laden/Außenlager, Nummernkreise, Artikelnummer-Regeln, Kategorien, Datenblatt, Attribute, Freiposition, Werbesperre, Kasse, Stichwörter, 22 Partner ([`einrichtung/partner.json`](einrichtung/partner.json), aus DEV gelesen), Benutzer Wolfgang/Sandra/Karl/Jan/ClaudIA ohne Passwort, Pausengründe, Arbeitszeiten Laden/Werkstatt, Weihnachtspause + Feiertage Sachsen 2027, Mitarbeiter und Mechaniker. Ohne Testdaten. Lokal geprüft: leere Datenbank → Skript → Prüfung `ebh_get_setup_status` ok, Werkstatt-Auslastung wie auf DEV (Mo/Di Werkstatt ohne Laden, Weihnachten zu, Wechsel 26.02. → 02.03.); zweiter Lauf legt nichts doppelt an |
| [MODUL] | `ebh_auftrag` 20.0.1.6.1 | Gelber Fall-Block mit `role="status"` (Barrierefreiheits-Warnung beim Laden der Ansicht) |
| [BETRIEB] | PROD-Einrichtung | Beim Umzug: Deploy auf main legt `prod_db` an, danach `bash ops/einrichten.sh prod` (Sache des Programmierers). Noch offen und bewusst nicht im Skript: E-Mail-Postfach, Projekt „Posteingang“ |
| [MODUL] | `ebh_auftrag` 20.0.1.7.0 | Konzept Kommunikation, erster Teil zum Ansehen: Feld „Was ist zu tun“ im Werkstatt-Block (kommt später auf den Werkstattzettel). Rechter Bereich: Feldänderungen (Status, Termin, Mechaniker …) und Systemhinweise standardmäßig ausgeblendet, Knopf „Verlauf zeigen“ blendet sie ein (gilt überall, im Browser gemerkt). Angeheftete Notizen und Anhänge sind Odoo-Standard |
| [MODUL] | `ebh_auftrag` 20.0.1.7.1 | „Was ist zu tun“ unter den Leasing-/Versicherungsblock direkt über die Auftragspositionen (Wunsch Wolfgang: gehört zum Arbeiten zusammen) |
| [MODUL] | `ebh_auftrag` 20.0.1.7.2 | Feld heißt jetzt „Interne Notizen“ (Wolfgang: damit klar ist, dass es nicht auf der Rechnung steht) |
| [MODUL] | `ebh_auftrag` 20.0.1.8.0 | Paket rechter Bereich (Entscheidungen 17.12. abends): Knöpfe „Neue Notiz“ (zuerst), „Nachricht senden“, „Aktion planen“; Einträge als kleine Boxen ohne Avatare, Name farbig je Person; Suche/Abonnenten ausgeblendet; Kasten „Was steht an“ (KI, mit Uhrzeit) oben, „Nächster Schritt“ auf den Werkstatt-Karten und in der Liste. API für ClaudIA: `sale.order.ebh_zusammenfassung_offen()` (Aufträge mit ≥ 3 Einträgen ohne aktuelle Zusammenfassung, mit Notizen/Aktivitäten), `ebh_zusammenfassung_setzen(text, naechster_schritt)`. „Eskalation“ neben „Kunde wartet“ (roter Rand auf der Karte, rote Zeile in der Liste, Filter). Statusleiste im Werkstatt-Block. Kilometerstand leer statt 0. Bericht „Werkstattzettel“ (A6 quer, nur Kundenname und Auftragsnummer, im Drucken-Menü). Feld „Interne Notizen“ entfernt. 26 Tests, lokal im Browser geprüft |
| [MODUL] | `ebh_auftrag` 20.0.1.8.1 | KI-Daten für ClaudIA: Positionsnamen auch ohne Beschreibung, Notizen als intern erkannt. Suche/Abonnenten im deutschen Odoo wirklich ausgeblendet. MCP-Freigabe der zwei Methoden in der Konfiguration auf ebh-ws eingetragen (Wolfgang) und getestet |
| [MODUL] | `ebh_auftrag` 20.0.1.9.0 | „Kunde informieren?“ bei Abholbereit: SMS (Odoo-SMS, Abhängigkeit `sms`), Mail über leipzig@, WhatsApp als Aktion für ClaudIA, „Nicht jetzt“. Merkt sich Kanal und Zeitpunkt. Schutz auf DEV: Mails an leipzig@ mit „[DEV-Test an …]“, SMS nur im Verlauf, bis Systemparameter `ebh.kommunikation_live` = 1 (setzt das Einrichtungs-Skript nur auf PROD). Alle Odoo-Mails im eBH-Layout statt Odoo-Standard. 31 Tests, Dialog und Mail lokal im Browser geprüft |
| [EINST] | Einrichtungs-Skript | Postausgang Strato (smtp.strato.de:465, Benutzer leipzig@, Passwort von Hand), `mail.default.from`/`mail.catchall.alias` = leipzig, Domain ebike-haus.de, `ebh.kommunikation_live` nur auf PROD |
| [OFFEN] | SMS | Odoo-SMS-Konto registrieren (Einstellungen › Kontakte › SMS, Code aufs Handy), Absendername festlegen (3–11 Zeichen, nicht änderbar; Vorschlag „eBikeHaus“), Guthaben kaufen – Wolfgang, auf PROD |
| [MODUL] | `ebh_auftrag` 20.0.1.10.0 | Belege nach freigegebenem Entwurf (Wolfgang 17.12.): Layout „eBike-Haus“ (Logo rechts, Absenderzeile, Fußzeile Adresse / Geschäftsführung S. Selle & W. Schlicht, HRB, USt-IdNr. / Postbank mit IBAN in einer Zeile / Tel. 0341 97854310), Schrift Open Sans, keine Steuerspalte, Bruttopreise mit „darin enthalten 19 % USt“, Hinweis bei igL über Steuerzuordnung, Fahrrad-Kasten. Betreff bekommt automatisch die Vorgangsnummer. Gesendet-Kopie in leipzig@ „Sent Items“ (nur PROD). 35 Tests; HTML-Ansicht lokal geprüft (Kopf-/Fußzeile im PDF nur mit dem gepatchten wkhtmltopdf des Servers) |
| [EINST] | Einrichtungs-Skript | Layout eBike-Haus, Open Sans, Fußzeilen-Text (ohne St.-Nr.), Telefon 0341 97854310, Zeilensummen brutto, Notiz an EU-Steuerzuordnung |
| [EINST] | DEV | Layout „eBike-Haus“, Open Sans, Fußzeilentext, Telefon 0341 97854310, BIC PBNKDEFFXXX an der Postbank-Verbindung gesetzt |
| [MODUL] | `ebh_auftrag` 20.0.1.10.1 | Belege: Schriftgrößen wie im Entwurf (Text 9,5 pt, Überschrift 15 pt, Kopfdaten 8,5 pt) – Odoo-Standard war viel zu groß |
| [MODUL] | `ebh_auftrag` 20.0.1.11.0 | Belege nach Rückmeldung Wolfgang: eigenes Seitenformat nach DIN 5008 Form B (Inhalt ab 45 mm mit Absenderzeile, Anschriftzone 45 mm hoch, links 25 / rechts 20 mm, 96 dpi), Odoo-Container-Ränder entfernt, Kopfdaten rechts neben der Anschrift, Titel „Angebot/Auftrag S0000x“ ohne „#“, Schrift- und Abstandsmaße wie im Entwurf |
| [MODUL] | `ebh_auftrag` 20.0.1.12.0 | Mails nach Wolfgangs Signatur: Logo + gelbe Linie, Gruß „Mit herzlichen Grüssen aus Leipzig“ + Name des Absenders, Firmenblock GF / Sitz & Amtsgericht HRB / Adresse / Telefon – Mail / Website, keine Bankverbindung, keine Odoo-Benutzersignatur; Fertig-Mail ohne eigenen Gruß |
| [EINST] | DEV + Einrichtungs-Skript | Mail-Absender war kd@ebike-haus.de (Alias-Domain, gesetzt vom Install-Hook von ebh_mail) → Alias-Domain „ebike-haus.de“: Absender und Catchall = leipzig. DEV-Umleitung entfernt zusätzlich die Kundenadresse aus dem An-Feld (verschickt wurde schon vorher nur an leipzig@) |
| [EINST] | DEV + Skript | Postausgang `from_filter` = leipzig@ebike-haus.de: alle Odoo-Mails gehen von leipzig@ (mit Namen des Absenders), nicht von jan@/sandra@ |

## 18.12.2026 (Nacht) – Rad-Durchlauf, durch Claude

Rad einmal durchgespielt (Bestellung bei Lemmo → Wareneingang Außenlager → Umfuhr → Montageauftrag → Verkauf → Rad-Akte). Entscheidung Wolfgang: EBH-Nummer beim Wareneingang (kommt auf den Karton), Rahmennummer erst beim Aufbau; Angebot/Auftrag ohne Nummer; an der Kasse über die EBH-Nummer finden (kein Scannen).

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `ebh_fahrrad` 20.0.1.4.0 | Artikel in Fahrrad-Kategorien automatisch: Lagerbestand, Seriennummer, Nummernkreis EBH-. Auftragsposition: „Rad (EBH-Nr.)“ (nur Räder des Modells im Bestand) + Rahmennummer → Lieferung nimmt genau dieses Rad, Hinweis wenn es noch im Außenlager steht; ein Rad nur in einem offenen Auftrag, Menge 1. Menü „Fahrräder › Räder im Bestand“ (EBH-Nr., Modell, Lager, Rahmennummer, Aufgebaut; Rahmennummer direkt nachtragen). Rahmennummer eindeutig, Korrektur zieht in die Rad-Akte. 6 neue Tests |
| [MODUL] | `ebh_fahrrad` 20.0.1.5.0 | Wareneingang: „Einbuchen“ vergibt fehlende EBH-Nummern automatisch (Liste im Verlauf des Eingangs), kein „Seriennummern generieren“ mehr nötig. Knopf „Validieren“ heißt jetzt Einbuchen / Ausliefern / Umlagern. 1 neuer Test |
| [MODUL] | `ebh_fahrrad` 20.0.1.6.0 | Einkauf Räder (Wolfgang 18.12.: keine Vororder, Grundstock + Nachbestellen auf Kundenwunsch, je Lieferant austarieren): Grundsortiment + Sollmenge je Variante (Liste „Katalog › Grundsortiment“), am Lieferanten „Räder pro Bestellung“ + Bestellhinweis, „Bestellvorschlag Räder“ je Lieferant (Kunde wartet → Grundsortiment fehlt → Auffüllen bis Schwelle), „Bestellung anlegen“. Abhängigkeit `purchase_stock`. 4 neue Tests |
| [MODUL] | `ebh_fahrrad` 20.0.1.7.0 | Nachbestellen bei Auftrag (Wolfgang: für alle Artikel): Kundenaufträge erzeugen eine gebündelte Anfrage je Lieferant, Außenlager zählt als vorrätig, ohne Lieferant keine Anfrage; Bestellvorschlag zählt und ergänzt die offene Anfrage; beim Einbuchen für den Kunden reserviert + Vermerk in Eingang und Auftrag; „Entsperren“ nur Admins; Bestellvorschlag-Titel und „wartet seit heute“. 3 neue Tests |
| [EINST] | DEV + Skript `nachbestellen()` | Route „Replenish on Order (MTO)“ aktiv, Regeln `mts_else_mto`, an allen Hauptkategorien; alle Partner „Anfragen bündeln: immer“ |
| [MODUL] | `ebh_base` 20.0.1.1.0 | eBike-Haus-Farben: Kopfleiste und Hauptknöpfe Graphit (#2b2f33), gelbe Linie unter der Kopfleiste (#f2b705), Links/aktive Elemente dunkles Gelb (#a37800) |
| [EINST] | DEV + Skript `app_reihenfolge()` | Apps sortiert: Kontakte, Verkauf, Werkstatt, Fahrräder, Einkauf, Lager, Kassensystem, Rechnungsstellung, dann Dialog, To-do, Kalender, Projekt, Mitarbeiter, Abwesenheiten, Dashboards, Link-Tracker |
| [MODUL] | `ebh_fahrrad` 20.0.1.8.0 | Kunde (Kontakte und Dialog „Erstellen und bearbeiten“): Reiter „Fahrräder“ – Räder direkt beim Anlegen pflegen. Auftrag: Kunde nicht mehr per Schnellanlegen (Name tippen → Kontakt), nur noch über „Erstellen und bearbeiten“. 1 neuer Test |
| [EINST] | DEV + Skript `einstellungen()` | Vorgabe-Sprache neuer Kontakte Deutsch statt English (US) |
| [MODUL] | `ebh_auftrag` 20.0.1.14.0 | Kunden/Lieferanten: Menüs „Kunden“ und „Lieferanten“ (Kontakte), Häkchen Kunde/Lieferant (beides möglich), Feld „Mobil“ (SMS gehen zuerst dorthin), Kundengruppe Privat/Geschäft/igL (setzt Firma + EU-Steuerposition), Werbung mit Sperre „Keine Werbung“ + Grund und Einwilligung je Kanal Mail/WhatsApp/Brief mit Datum und Quelle (Änderungen im Verlauf), Methode `ebh_werbung_erlaubt(kanal)`, Reiter „Aufträge“ vorne; für Kunden ausgeblendet: Einkauf, Lager, Incoterms, Vertriebsmitarbeiter, „ungewöhnlicher Betrag/Datum“, Lieferanten-Knöpfe, Meetings, Aufgaben, Seriennummern, Mitarbeiter, Zahlungstoken; Privatkunden ohne Stelle/Website/USt-IdNr.; wer einen Auftrag hat, ist automatisch Kunde. 4 neue Tests |
| [MODUL] | `ebh_fahrrad` 20.0.1.9.0 | Kundenseite: Fahrräder im Hauptteil statt Reiter, darunter Formular „Neues Rad“ (Speichern legt das Rad an). 1 neuer Test |
| [EINST] | Skript `werbesperre()`, `rechnungsversand()` | alte Felder x_keine_werbung → Modul-Felder, alte Ansicht aus; Kunden: Rechnung per Mail, ZUGFeRD, SEPA-QR-Code |
| [MODUL] | `ebh_auftrag` 20.0.1.15.0, `ebh_fahrrad` 20.0.1.10.0 | Kundenformular (Wolfgang 18.12. nachmittags): Reiter Fahrräder (erster, mit Formular „Neues Rad“) · Aufträge · Ansprechpartner · Formalia (Verkauf & Einkauf + Rechnungsstellung); Fahrrad-Tabelle Marke, Modell (ohne Marke), Rahmennummer, Leasing, Versicherung + Knopf „Auftrag“ (öffnet neuen Werkstattauftrag mit Kunde und Rad); Reiter Notizen weg (stehen rechts im Verlauf). 1 neuer Test |
| [MODUL] | `ebh_auftrag` 20.0.1.16.0 | Partnernummer (Feld „Referenz“, oben im Formular; neue Kontakte automatisch aus Nummernkreis „Partnernummer“), Branche/Barcode ausgeblendet. Rechnung beim Radverkauf trägt Rad und Rahmennummer (aus Position bzw. Lieferung) – wichtig für JobRad & Co. Vertragspartner: Reiter „Abgerechnet für Kunden“ (Aufträge anderer Kunden, die an sie gehen). Kunde: Spalte „Rechnung an“ im Reiter Aufträge. Rechnungsliste: Spalte und Suche „Endkunde“, Suche Rahmennummer. 1 neuer Test |
| [EINST] | DEV + Skript | Nummernkreis „Partnernummer“ ab 10000 (Cycly-Nummern bleiben bei der Übernahme erhalten) |
| [INFO] | Odoo 20 | „Ist Firma“ rechnet Odoo 20 aus der USt-IdNr. aus (ohne USt-IdNr. keine Firma). Unsere Logik hängt deshalb nicht mehr an „Ist Firma“ |
| [MODUL] | `ebh_auftrag` 20.0.1.17.0 | Kontaktart statt „Ist Firma“/Häkchen (Wolfgang 18.12.): Kunde · Partner & Lieferant (Hersteller, Versicherungen, Leasing, Großhändler) · Sonstige (Dienstleister, Tourismus, IT). Menüs Kontakte › Kunden / Partner & Lieferanten / Sonstige. Formular je Art: Kunden mit Fahrrädern, Werbung, Aufträgen, Kundengruppe; Partner/Sonstige mit Einkauf und Abrechnung. Migration: Schlagwort Hersteller/Versicherer/Leasinggesellschaft oder Lieferantenrang → Partner, eigene Firma → Sonstige |
| [MODUL] | `ebh_fahrrad` 20.0.1.11.0 | Bestellung: je Position „Für Auftrag“ + Kunde. Steht der Artikel im Auftrag, wird verknüpft, sonst im Auftrag nachgetragen (mit Lieferung, ohne doppelte Anfrage); Vermerk im Auftrag; beim Einbuchen für den Kunden reserviert. Vorstufe für Veloconnect. 1 neuer Test |
| [MODUL] | `ebh_fahrrad` 20.0.1.12.0 | Bestellung „Für Auftrag“: erst Kunde wählen → nur seine offenen Aufträge (ohne Rechnung), bei genau einem gleich gesetzt; Auftragssuche auch über den Kundennamen, Anzeige mit Kunde. 1 neuer Test |
| [MODUL] | `ebh_veloconnect` 20.0.1.0.0 (neu) | Veloconnect: am Lieferanten Adresse/Benutzer/Passwort/Testmodus + „Verbindung prüfen“; Dialog „Artikel über Veloconnect“ in Auftrag und Bestellung (Artikelnummer → Bezeichnung, EK, UVP, EAN, Verfügbarkeit → Artikel anlegen bzw. finden, Position hinzufügen). 3 Tests mit nachgebauten Antworten. Live-Test braucht die Veloconnect-Adresse je Lieferant |
| [TEST] | DEV | P00001 (2 × TEST eBike bei Lemmo), AUS/IN/00001 (EBH-0001/0002), WH/INT/00001, Montageauftrag S00011, Verkauf S00012 mit Rad-Akte. Lieferant Lemmo mit EK 1.800 € am TEST-Rad |
| [EINST] | DEV | Partner aus der Einrichtung als Firma markiert (das Skript macht das schon) |
| [EINST] | DEV | Hartje (Hermann Hartje KG): Veloconnect-Adresse `https://api.hartje.veloconnect.io/` (Liste veloconnect.de; alte Adresse `https://veloconnect.eosweb.de/veloconnect.php` als Ersatz), Zugangsdaten von Wolfgang eingetragen, Testmodus an. Verbindung und Artikelabruf (08174278) geprüft |
| [MODUL] | `ebh_veloconnect` 20.0.1.1.0 | Suche über Artikelnummer des Lieferanten, EAN, Herstellernummer oder Text (Textsuche des Lieferanten); genaue Nummer → ein Treffer, sonst Trefferliste mit „Nehmen“; Herstellernummer und Menge im Dialog. 2 neue Tests |
| [MODUL] | `ebh_fahrrad` 20.0.1.13.0, `ebh_veloconnect` 20.0.1.2.0 | Auftragsposition: Spalte „Lieferant“ (ausblendbar) – dort wird nachbestellt; leer = günstigster Lieferant am Artikel (Odoo-Standard). Veloconnect setzt den Lieferanten, bei dem gesucht wurde. Bestellung: Spalte „Billiger bei“ (anderer Lieferant mit günstigerem EK laut Artikel), Bestellvorschlag: gleicher Hinweis in „Hinweis“. 2 neue Tests |
| [MODUL] | `ebh_veloconnect` 20.0.1.3.0 | Neue Artikel aus Veloconnect bekommen eine Kategorie (Pflicht im Dialog, sonst „Zubehör“) – ohne Kategorie griff „Nachbestellen bei Auftrag“ nicht (Brennabor in S00010 landete nicht im Einkauf). Dialog zeigt „Schon vorhanden“, wenn der Artikel gefunden wird |
| [MODUL] | `ebh_fahrrad` 20.0.1.14.0, `ebh_veloconnect` 20.0.1.4.0 | Kategorie-Häkchen „Ablage für neue Artikel“ und „In der Artikelauswahl ausblenden“ (Auswahllisten in Auftrag/Bestellung zeigen diese Artikel nicht; Katalog schon). Veloconnect legt neue Artikel immer in der Ablage an (Wolfgang 19.12.: Bezeichnung/Preise ungeprüft, oft nur für einen Auftrag; ins Sortiment von Hand mit echter Kategorie) |
| [EINST] | DEV + Skript `nachbestellen()` | Kategorie „Neue Artikel“ (Ablage, ausgeblendet, mit Route Nachbestellen bei Auftrag); Brennabor-Testrad aus S00010 dorthin |
| [MODUL] | `ebh_veloconnect` 20.0.1.5.0 | Bestellung (Einkauf) bei Veloconnect-Lieferanten: „Veloconnect prüfen“ (Warenkorb beim Lieferanten anlegen, Preise/Verfügbarkeit in den Verlauf, Warenkorb wieder verwerfen – nichts bestellt) und „Per Veloconnect bestellen“ (nur auf Klick mit Rückfrage; Testmodus = Test-Bestellung, sonst Bestellnummer des Lieferanten und Bestellung bestätigt). 2 neue Tests |
| [EINST] | DEV | Alle 30 Lieferanten aus Cycly als Kontakte (Partner & Lieferant): Adresse, Telefon, Mail, Website, unsere Kundennummer (Notiz); vorhandene (Deruiz, Hartje, Lemmo, Lindlau, Prophete, VanMoof) ergänzt. Veloconnect aktiv mit Adresse (Liste veloconnect.de) und Benutzer aus Cycly bei ABUS, bc/bike-components, Böttcher, GROFA, Hartje, iko/Corratec, Lindlau, MAGURA, Paul Lange, Scott (Testmodus an); BBF (`https://bbf.veloapi.de/ITriData.asmx/Connector`, BBF-Rundmail 29.10.2026) und Texlock (`https://erp.tex-lock.com/veloconnect`, Zugangsmail 01.10.2026) ebenso. Passwörter trägt Wolfgang selbst ein |

## 19.12.2026 (Nacht) – Suche für alles (Agenda Punkt 14), durch Claude

Vorbild angesehen (nur gelesen): Cycly-Suchfeld oben – Treffer nach Gruppen (Kunden,
Aufträge, Rechnungen, Lieferanten, Produkte, Fahrzeuge), je bis 10, Kunde mit Adresse,
Auftrag mit Datum/Status/Betrag/Kunde; Telefonnummer findet den Kunden.
Abweichung nach Wunsch Wolfgang: Aufträge des Kunden stehen direkt unter dem Kunden.

| Art | Änderung | Details |
|---|---|---|
| [MODUL] | `ebh_auftrag` 20.0.1.18.0 | Suchfeld oben in der Leiste (jede Seite): Bruchstücke in beliebiger Reihenfolge („mar sch“, „sch mar“), Groß/klein, Umlaute und Akzente egal („scho“ und „schoe“ finden „Schöneberger“), Telefon nach ein paar Ziffern (Leerzeichen, Striche, +49/0049/0 egal; Mobil und Festnetz). Ergebnis: **Kunden** (Name, Firma, Adresse, Mail, Telefon, Kundennr.) je mit 3 Aufträgen darunter (offene zuerst, dann neueste; „+ n weitere Aufträge“ öffnet alle), **Aufträge** über Nummer, Referenz, Fallnummer, Rahmennummer, **Räder** über Rahmennummer (anders getippt), weitere Nummer, EBH-Nummer, Marke/Modell, **Artikel** über Name, Artikelnummer, EAN. Alles anklickbar, Pfeiltasten + Enter, Esc schließt. Neues gespeichertes Feld `ebh_suchtext` am Kontakt (Trigramm-Index). Öffentliche Methode `ebh.suche.ebh_suchen(text)` für ClaudIA. 7 neue Tests |
| [MODUL] | `ebh_auftrag` 20.0.1.18.1 | Suchfeld oben weiß mit dunkler Schrift – auf der dunklen Leiste war es kaum zu sehen (Wolfgang 19.12.) |
