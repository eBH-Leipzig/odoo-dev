# Eigene TSE-Anbindung (fiskaly) – Anforderungen (Recherche 17.12.2026)

Entscheidung Wolfgang 17.12.2026: TSE-Anbindung **selbst bauen** (kein initOS,
kein Fremdmodul). Keine Steuerberatung – Ergebnis mit Sandra/Steuerberatung abstimmen.

## Rechtlicher Rahmen
- § 146a AO, KassenSichV, AEAO zu § 146a, BSI TR-03153, DSFinV-K (BZSt).
- **Auch Rechnungen mit Barzahlung zählen:** Ein Fakturasystem, in dem bare
  Zahlungen erfasst werden können, hat „Kassenfunktion“ (BMF-FAQ, AEAO Nr. 1.2) –
  betrifft auch Barzahlung auf Rechnungen in Odoo-Buchhaltung, nicht nur die Kasse.
- Meldepflicht über ELSTER innerhalb eines Monats nach Anschaffung/Außerbetriebnahme
  (neue Kasse anmelden, Cycly-Kasse abmelden).
- KassenSichV wird gerade geändert (Signaturzähler und Prüfwerte ausdrücklich in
  der Transaktion, BR-Drs. 651/25); DSFinV-K 3.0 angekündigt → beim Bau prüfen.

## Was je Kassenvorgang passieren muss (§ 2 KassenSichV)
Zeitpunkt Vorgangsbeginn, fortlaufende Transaktionsnummer (Lücken erkennbar), Art
und Daten des Vorgangs, Zahlungsarten, Zeitpunkt Ende/Abbruch, Prüfwerte,
Seriennummer Kasse und TSE, Signaturzähler – Zeiten, Nummer, Prüfwert und Zähler
legt die TSE fest.

## Bon (§ 6 KassenSichV, Belegausgabepflicht)
Name/Anschrift, Datum, Beginn/Ende, Menge und Art, Transaktionsnummer, Entgelt +
Steuer + Steuersatz, Betrag je Zahlungsart, Seriennummer Kasse und TSE,
Signaturzähler, Prüfwert; QR-Code nach DSFinV-K. Lesbar ohne Hilfsmittel; Papier
oder elektronisch (mit Zustimmung). Belegausgabe ist Pflicht, Mitnahme nicht.

## fiskaly (Cloud-TSE, BSI-zertifiziert)
- SIGN DE API v2: Organisation → TSS (Sicherheitseinrichtung) → Client je Kasse
  (Seriennummer der Kasse) → je Vorgang Transaktion starten (ACTIVE) und beenden
  (FINISHED) mit Belegdaten (Schema „receipt“). Idempotent (sichere Wiederholung).
- DSFinV-K API: Kasse (gleiche client_id) anlegen, **täglich Kassenabschluss**
  (Z-Nummer, Summen je Steuersatz/Zahlart, Transaktionen) senden; Export bei
  Prüfung per API/Dashboard (ZIP).
- fiskaly selbst rechnet mit **3–5 Wochen** Integration (Sandbox 1–2 Tage).
- Braucht Internet; Ausfall der TSE muss erkannt, auf dem Bon vermerkt und
  dokumentiert werden (AEAO Nr. 7).

## Bausteine für das Modul (Vorschlag)
1. Einstellungen: fiskaly-Zugang (API-Key/Secret nicht im Repo), TSS, Client je Kasse.
2. Kasse (POS): vor dem Bon Transaktion signieren, TSE-Daten + QR auf den Bon;
   Abbruch/Storno ebenfalls als Transaktion.
3. Barzahlung auf Rechnung (Buchhaltung) ebenfalls signieren – klären.
4. Tagesabschluss: Kassenabschluss an fiskaly DSFinV-K senden.
5. Ausfall: Wiederholung, Kennzeichnung „TSE ausgefallen“, Protokoll.
6. Verfahrensdokumentation (Pflicht) – Text für Sandra/Steuerberatung.
7. Tests gegen fiskaly-Sandbox.

## Offen
- fiskaly-Vertrag/Testzugang (Wolfgang) und Kosten (Forum: ~15 €/Kasse/Monat, ungeprüft).
- Eine oder zwei Kassen (zwei Arbeitsplätze an einer Theke)?
- Repo vorher auf privat (Luke).

## Zeitplan (Wolfgang, 17.12.2026)
- fiskaly-Konto ist angelegt (Testumgebung).
- TSE-Modul wird **zum Schluss** gebaut, wenn die Abläufe stehen (Aufträge aus
  Cycly nachgestellt, Sonderfälle bekannt).
- Bis dahin Liste **kassenrelevanter Sonderfälle** führen (fällt beim Nachstellen
  auf): Rabatte, Erstattungen/Storno, Gutscheine, Anzahlungen, Kundenanteil bei
  Leasing/Versicherung, Barzahlung auf Rechnung, Trinkgeld, Kassenein-/-auslagen.
- Optional vorab: kleiner Probelauf (eine Test-Transaktion aus DEV gegen die
  fiskaly-Sandbox), um technische Überraschungen früh auszuschließen.
