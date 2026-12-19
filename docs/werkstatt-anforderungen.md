# Werkstatt: Anforderungen (Sammlung 17.12.2026)

Quellen: Cycly (Werkstatt, Auftrag, Kalender, Reparatur-Annahme), Zeitmechanik (Website/Screenshots, früher genutzt, „recht zufrieden“), Vorgaben Wolfgang. Noch **nicht** entschieden, nur gesammelt.

## Schon in Odoo (Stand 17.12.)

- Werkstattauftrag = normaler Auftrag mit Haken, Status Angekündigt › Angenommen › In Arbeit › Pausiert (mit Grund) › Abholbereit › Erledigt, Tafel nach Status
- Fahrrad am Auftrag, Rechnungsempfänger je Position, Kundenanteil an der Kasse
- Zeilen ohne Artikel erlaubt (freie Position)

## Was Cycly zum Werkstattauftrag hat

| Bereich | Cycly |
|---|---|
| Auftragsarten | Reparatur, Interner Auftrag, Neufahrzeug (Fahrzeugaufbau), Gebrauchtfahrzeug; Expressreparatur |
| Annahme | Assistent in 5 Schritten: Kunde › Fahrzeug (Kategorie oder nur Beschreibung) › Auftrag (was ist zu tun) › Planen (wann, wer, wo) › Abschluss |
| Kopf | Filiale, Kunde, Rechnungsempfänger, Stundenansatz (Extern 99 €/h, Intern 0, Lemmo 67,23 € netto), Status |
| Reparatur | Fahrzeug, geplante Arbeiten, Bemerkungen zum Auftrag |
| Termine | Mehrere je Auftrag; Terminart (Anlieferung durch Kunde, Werkstatttermin, Fahrzeugaufbau, Abholtermin, Auslieferung, Zweitkontrolle …), Status (ausstehend, pausiert, abgeschlossen), erwarteter Aufwand, Mitarbeiter, Uhrzeit |
| Posten | Arbeitswerte mit **Vorgabezeit** („geplant“) und Produkte |
| Bemerkungen | für Kunde (wird gedruckt) und intern |
| Dateien | Bilder vom Smartphone, Dokument scannen; Auftrag per Mail/SMS senden |
| Material | „Bestellen“ direkt aus dem Auftrag, Kennzahl „Material zu bestellen“ |
| Werkstatt-Reiter | Entwürfe, Einzuplanen, Angekündigt, Bearbeitung, Nachbearbeitung, Auslieferung, Pausiert, Aktion erforderlich, Abholbereit, Angebote |
| Kalender | Woche, je Tag: **Auslastung in % und freie Zeit**, Ausnahmen (z. B. Winterzeiten), anwesende Mitarbeiter; Karten mit Auftragsnr., Terminart, Dauer (farbig), Kunde, Rad, Notizen, Arbeiten, Mechaniker, Zeitfenster, Status |
| Kapazität | Arbeitspläne je Mitarbeiter (Jan 42:30 h/Woche als Mechaniker), Öffnungszeiten-Ausnahmen, Abwesenheiten |
| Online | Werkstatt-Onlinebuchung (Kunde wählt Abgabetag) |
| Sonst | Werkstattansicht für den Mechaniker, Logs |

## Ideen aus Zeitmechanik

- **Tagesansicht als Plantafel:** Spalte je Mechaniker (plus z. B. Fremdleistung), Karten mit Zeitfenster, Kunde, Arbeiten als Checkliste und Ampelpunkten. Hinweise direkt in der Spalte: „x frei“, „überbucht“, „falsche Reihenfolge“. Kopf mit Auslastung gesamt (verfügbar / geplant / erfasst / abgerechnet).
- **Auftrag:** Schalter **„Kunde wartet“**, Status-Badge (z. B. „Teile prüfen“), Werkstatttermin von–bis mit Mechaniker, geplant / erfasst / abgerechnet mit Fortschrittsbalken, Arbeitspositionen mit Vorgabezeit, Beschreibung.
- Rechts im Auftrag: **Annahme-Termin**, **Abhol-Termin**, **Leihfahrzeug**, **Monteurnotiz**, **Markierungen** (Farben, Schlagworte wie „VIP“, „Wiederholter Werkstattaufenthalt“).
- Mechaniker-App: Auftrag starten/stoppen (Zeiterfassung), Abwesenheiten fließen in die Kapazität.
- Auswertungen: Auslastung, Produktivität, Termintreue.

## Vorgaben Wolfgang (17.12.)

- Werkstatttermin und Kalender mit Übersicht, was an welchen Tagen kommt
- Auslastung der Werkstatt
- Feld **„Kunde wartet“** für Aufträge, die direkt gemacht werden müssen
- Karl und Jan müssen Artikel anlegen dürfen (Feinschliff)
- Bekannt aus früheren Gesprächen: keine Fertigstellungstermine an Kunden kommunizieren (Abhol-Prognose nur intern); Online-Buchung muss abgedeckt werden; Tag 1 Abgabe, Tag 2 Reparatur

## Offen aus Gespräch 17.12.2026 (Wolfgang)

- **Aus dem Auftrag direkt in die Kasse:** Knopf am Auftrag, der die Kasse mit
  genau diesem Auftrag öffnet (Kundenanteil kassieren). Bisher muss man in der
  Kasse den Auftrag erst suchen. Beim Kassen-Test mit erledigen.
- **Leihräder:** in der Werkstatt nicht nötig; wenn, dann über Cycle Leipzig (später).
- **Go-live** nicht vor Ende Januar 2027 – Betriebsferien zwischen den Jahren
  müssen für DEV nicht eingetragen werden.

## Agenda (Stand 18.12.2026, Wolfgang)

1. ~~Interne Bemerkungen und Log~~ – erledigt 17.12.2026: alles rechts, Verlauf
   ausblendbar, KI-Kasten „Was steht an“ (siehe konzept-kommunikation.md).
2. **Überblick „komplett abgerechnet?“:** Man muss sehen, welche Aufträge
   vollständig abgerechnet sind und welche nicht. Im Zusammenhang mit oder nach
   dem Kassen-Thema klären; evtl. mit einem Status (ähnlich „pausiert“) verbinden.
3. **Kasse:** Durchspielen, Knopf „Auftrag in der Kasse öffnen“ (siehe oben).
4. **Mailvorlagen und Standardtexte** (Wolfgang 18.12.2026, „bei Gelegenheit, nicht
   jetzt“): Textvorlagen für häufige Kundenmails (Rückfrage Freigabe, Kostenvoranschlag,
   Teil bestellt, Abholung …), Texte für Angebot/Rechnung, Fertig-Meldung prüfen.
5. **Gesendet-Kopie testen** vor dem Start auf PROD (Odoo legt verschickte Mails in
   „Sent Items“ von leipzig@ ab; auf DEV bewusst aus).
6. **Belege – Kleinigkeiten:** Hinweis „Rechnungsdatum entspricht Leistungsdatum“ nur auf
   Rechnungen, nicht auf Angeboten/Aufträgen.
7. **KI-Zugang:** Gruppe mit längerer API-Schlüssel-Laufzeit für ClaudIA (Schlüssel
   läuft am 16.01.2027 ab) – braucht Wolfgang kurz als admin.
8. **Teile per Artikelnummer/EAN über Veloconnect** (Wolfgang 18.12.2026): Nur für
   Werkstatt-Teile, die Radlieferanten haben fast alle kein Veloconnect. Gesucht wird
   weiter im Webportal des Herstellers oder Großhändlers. Die Lieferanten kürzen
   absurd ab (Hartje: „CT“ für Contec), deshalb taugt die Veloconnect-Suche nicht.
   - In der Auftragsposition nur Lieferant + Artikelnummer oder EAN eintragen. Odoo
     fragt gezielt beim Lieferanten ab: Bezeichnung, EK, UVP, Verfügbarkeit. Dann
     legt Odoo den Artikel samt Lieferant/EK an und bestellt mit Bezug zum Auftrag.
     Beim Wareneingang wird das Teil dem Auftrag zugeordnet; ein Auftrag in
     „Teile warten“ wird wieder einplanbar.
   - Gezielte Abfragen brauchen keine Zwischendatenbank. Die Werkstatt kann so
     Artikel selbst anlegen.
   - Nicht eindeutig oder nicht gefunden: Freiposition mit Vermerk, ClaudIA klärt das
     später in Ruhe.
   - Später: EK-Vergleich über alle angebundenen Großhändler per EAN, ClaudIA
     organisiert die EK-Optimierung.
   - **Ergänzung Wolfgang 18.12.2026 abends:** Artikel per Veloconnect anlegen geht an
     **beiden Stellen** – im Kundenauftrag (Werkstatt) und in der Bestellung beim
     Lieferanten. In der Bestellung kann man je Position einen **Kunden bzw.
     Kundenauftrag** auswählen. Odoo prüft dann, ob der Artikel im Kundenauftrag schon
     steht, und trägt ihn sonst dort nach (Werkstattaufträge, für die Teile bestellt
     werden). Umgekehrt (Teil im Auftrag eingetragen und bestellt) ist die Bestellung
     mit dem Auftrag verknüpft, siehe „Nachbestellen bei Auftrag“.
   - Vorher klären: welche Großhändler in Cycly per Veloconnect angebunden sind
     (Zugangsdaten trägt Wolfgang selbst ein).
10. **Garantieteile und Altteil-Rücksendung** (Wolfgang 18.12.2026): Lieferanten schicken
   bei Garantiefällen oft Teile ohne Bestellung, die defekten müssen zurück – wird in der
   Werkstatt oft vergessen. Idee: ClaudIA wertet Mails aus (was kam, zu welchem Fall),
   legt ggf. eine Bestellung an, beobachtet den Werkstattauftrag und erzeugt automatisch
   eine Rücksende-Anforderung an die Werkstatt (Altteil zurück an Lieferant).
11. **Bestellungen aus Bestätigungsmails** (Wolfgang 18.12.2026): Räder werden in den
   Herstellerportalen bestellt (Wolfgang meist ohne Odoo-Auftrag, Sandra schreibt gern
   Bestellungen im System). Plan: ClaudIA liest Bestellbestätigungen im Postfach und legt
   die Bestellung in Odoo an (Lieferant, Räder, Mengen, EK, Liefertermin, Bestellnummer
   als Lieferantenreferenz; keine Dubletten). Odoo-Teil: öffentliche Methode „Bestellung
   aus Bestätigung“ – bauen, wenn die KI-Funktionen mit Sandra drankommen. Bestellen im
   Portal durch ClaudIA nur mit Freigabe direkt vor dem Absenden – vorerst nicht geplant,
   Sandra bestellt selbst; der Bestellvorschlag ist ihre Einkaufsliste.
12. **Artikelauswahl mit Kacheln** (Wolfgang 18.12.2026): eine halbwegs hübsche Auswahl
   der Artikel im Auftrag (und an der Kasse), ähnlich der Cycly-„Übersicht“: große Kacheln
   mit Symbol je Gruppe (Services & Inspektionen, Zubehör montieren, Bremsanlage, Kette /
   Tretlager, Schaltung, Laufräder, Lenker / Vorbau, Gepäckträger / Schutzbleche, Sattel,
   Motor, Elektronik, Akku, Software, Licht, Helme, Pumpen, Marken wie VanMoof/Prophete …).
   In Cycly nett gemacht, aber wenig genutzt, weil es nicht im Bewusstsein ist – also auch
   besprechen, wie es im Alltag präsenter wird. Bei Gelegenheit mit Wolfgang besprechen.
13. **Kundenformular aufräumen, Kunden/Lieferanten trennen** (Wolfgang 18.12.2026, Bau geplant
   Nacht 18./19.12.):
   - Menüpunkte „Kunden“ und „Lieferanten“ getrennt, Anlegen direkt als Kunde bzw.
     Lieferant; Auswahl „Kunde / Lieferant“ im Formular, beides möglich → in beiden Listen.
   - Kunden schlank: oben Name (ein Feld, Anrede immer „Guten Tag Vorname Nachname“),
     Adresse, Mobil und Festnetz getrennt, Mail. Weg bzw. nur für Lieferanten: Einkauf,
     Lager, Incoterms, Vertriebsmitarbeiter, „ungewöhnlicher Rechnungsbetrag/-datum“.
     Steuerinfos bleiben (Hersteller-Abrechnung). Verknüpfte Kontakte unauffällig.
   - Kundengruppe Privat / Geschäft / igL §13b (→ Steuerposition). Kein Geburtsdatum
     (keine Pseudo-Glückwünsche), keine Akquise.
   - Rechnungsversand für Kunden vorbelegen: per Mail, ZUGFeRD (keine Kosten),
     SEPA-QR-Code auf der Rechnung.
   - Werbung: Einwilligung je Kanal Mail, WhatsApp, Brief (SMS nicht für Werbung) mit
     Protokoll (wann, wie, wer; Änderungen im Verlauf). Dazu „Keine Werbung“ als Sperre
     über allem (z. B. Kunden mit Zoff) – schlägt jede Einwilligung.
   - Schlagwörter sichtbar fürs Marketing.
   - Fahrräder: Liste bleibt im Hauptteil (kein eigener Reiter), darunter direkt ein
     vollständiges Formular „Neues Rad“, damit Räder nicht halb gefüllt bleiben.
   - Knöpfe oben bei Kunden: Meetings, Einkäufe, Los-/Seriennummern weg.
   - Unten ein Reiter „Aufträge“ mit allen Aufträgen des Kunden (wie der Knopf
     „Verkauf“ oben) – Reiter sind präsenter als die Knöpfe oben.
   - Rechte Leiste wie bei Aufträgen (Neue Notiz, Aktion planen, Verlauf). Regel gegen
     verstreute Infos: Auftragsbezogenes steht im Auftrag, Personbezogenes beim Kunden;
     beim Kunden rechts zusätzlich die offenen Aufträge mit ihrem „Was steht an“ (nur
     lesen, Klick öffnet den Auftrag).
14. **Suche wie in Cycly** (Wolfgang 18.12.2026): Cycly-Suche ansehen – dort reichen
   Fragmente aus allem (Name, Teile von Nummern, Rahmennummer, Telefon, Mail …) und sie
   findet es. Ziel: eine ähnliche „eine Suche für alles“ in Odoo (Kunden, Aufträge,
   Räder, Artikel). Später gemeinsam anschauen.
   Wichtig: mehrere Bruchstücke in beliebiger Reihenfolge, z. B. 3 Buchstaben vom Vornamen
   + 3 vom Nachnamen („mar sch“ findet „Markus Schöneberger“) – hilft bei ausländischen
   Namen, die man am Telefon nur halb versteht.
   Telefonnummer: schon nach ein paar Ziffern der richtige Kunde (Leerzeichen, Striche,
   +49/0 egal). Ergebnisliste gemischt: Kunden **und** gleich ihre Aufträge darunter,
   alles direkt anklickbar (Klick auf Kunde → Kunde, Klick auf Auftrag → Auftrag).
   **Gebaut 19.12.2026** (`ebh_auftrag` 20.0.1.18.0): Suchfeld oben in der Leiste, Details
   im Änderungsprotokoll. Offen: Rechnungen und Kassenbons als eigene Gruppe (wenn die
   Kasse läuft), Tastenkürzel zum Hineinspringen, ggf. mehr Treffer je Gruppe.
   **Stand 19.12.2026:** Hartje angebunden (Abruf, Suche, Bestellung prüfen).
   Echte Bestellung per Veloconnect noch nicht getestet – erst wenn Hartje nach der
   Weihnachtspause erreichbar ist (falls etwas doppelt ankommt); dann eine echte
   Nachorder aus Odoo bestellen und in Cycly löschen.
15. **Artikelstamm und Lieferanten am Artikel** (Wolfgang 18.12.2026, aufheben bis wir
   uns mit Artikeln beschäftigen): Beim Artikel die Lieferanten pflegen, je Lieferant
   seine Daten (Artikelnummer beim Lieferanten, Herstellerartikelnummer, EK, …); ein
   Artikel kann mehrere Lieferanten haben. Offene Frage dazu: wohin mit der
   Herstellernummer aus Veloconnect (am Lieferanten-Eintrag und/oder am Artikel, damit
   man in Odoo auch darüber findet)? Odoo hat dafür schon die Lieferanten-Tabelle am
   Artikel (Lieferant, Artikelnummer, Bezeichnung, Preis, mehrere Lieferanten möglich);
   Veloconnect füllt sie heute mit Hartje-Nummer und EK.
   **Abgleich mit den Lieferanten** (Wolfgang 18.12.2026): Bei der Übernahme aus Cycly
   alle Artikel einmal durch die Veloconnect-Suche der Lieferanten laufen lassen →
   EK, Lieferanten-Artikelnummer, EAN, Herstellernummer sauber am Artikel. Danach ein-
   bis zweimal im Jahr wiederholen, damit die Daten sauber bleiben. Umsetzung: nachts,
   gebremst (Lieferanten-Server nicht überlasten), mehrere Nummern je Anfrage
   (GetItemDetailsList); Ergebnis als Liste „geändert / nicht gefunden / unklar
   (mehrere Treffer)“, Unklares löst ClaudIA oder wir. Verkaufspreise werden dabei
   nicht angefasst.
   **Gleichwertige Lieferantenartikel zusammenfassen** (Wolfgang 18.12.2026): Ein
   Artikel bei uns kann von mehreren Lieferanten als verschiedene Artikel kommen, z. B.
   Bremsbelag „CBP-530“: bei Hartje Eigenmarke CONTEC, bei einem anderen Lieferanten
   eine andere Eigenmarke mit anderer EAN. Für uns ist es ein Artikel („CBP-530“).
   Folgen: EAN und Herstellernummer gehören dann eher zum Lieferanten-Eintrag als zum
   Artikel (ein Artikel → mehrere EANs); Matching bei Veloconnect/Abgleich muss auch die
   EANs der Lieferanten-Einträge prüfen; an der Kasse/im Wareneingang muss jede dieser
   EANs den Artikel finden. Welche Lieferantenartikel gleichwertig sind, schlägt
   ClaudIA vor, wir bestätigen.
9. **Rad-Durchlauf und Außenlager:** Ein Rad einmal komplett durchspielen –
   Bestellung beim Lieferanten (ohne Veloconnect), Wareneingang mit Rahmennummer,
   Außenlager/Umlagerung, Aufbau als interner Auftrag (Karl), Verkauf, Rad-Akte.

16. **Telefonie: Gesprächsnotizen in Odoo** (Wolfgang 19.12.2026, später – nach dem
   Go-live, Anbieterwechsel ist Sache von Luke): Zu Kundengesprächen eine
   KI-Zusammenfassung (ggf. Transkript) automatisch beim Kunden in Odoo.
   - Wichtig: Im Laden wird an den **Tischtelefonen** telefoniert. Ein Wechsel auf
     App/Handys wurde probiert; alle sind nach Tagen bis Wochen zurück zum Festnetz
     (Klang, liegen besser in der Hand). Lösung muss also Tischtelefone können.
   - sipgate: KI-Zusammenfassungen nur in der sipgate App (Business-Tarif nötig, war
     gekündigt) – Tischtelefone nicht abgedeckt. Eigenbau (Call Recorder + eigene
     Abschrift) ist Wolfgang zu kompliziert/wartungsintensiv.
   - **Axivox prüfen:** Cloud-Anlage mit Odoo-Anbindung (auch Community, Odoo 16–20),
     Notiz mit Zusammenfassung je Anruf am Kontakt, auch von Tischtelefonen (Snom,
     Yealink), KI ohne Aufpreis, Abrechnung pro Gespräch + 10 €/Monat je gleichzeitiger
     Leitung; Daten in Frankreich. Deutsche Ortsnetze (716 Zonen) und Portierung laut
     Axivox-Seite möglich. Offen: Leipzig 0341 bestätigen, Preis je Nummer,
     Gesprächspreise, Testmöglichkeit, Ansage zur Aufzeichnung (Datenschutz).
     Preise (Website): 10 €/Monat je gleichzeitigem Gespräch, mind. 2 (= 240 €/Jahr),
     mit Gesprächen verrechnet; eingehend 0,04 €/Min (oder Flatrate 20 € je Leitung);
     Jahresvertrag. Wolfgang will testen: eine Nummer buchen, sipgate zeitweise
     umleiten – Jahresvertrag dafür „frech“. Vorher bei Axivox Testzeitraum ohne
     Jahresvertrag erfragen. Umleitung kostet doppelt (sipgate ausgehend + Axivox ein).
   - Alternative: 3CX (Odoo-Anbindung eingebaut, KI nur mit AI-Edition, muss betrieben
     werden).

## Entscheidungen 17.12.2026

- **Teilabrechnung:** Wolfgang hat mit Sandra gesprochen – bleibt vorerst wie
  gebaut (Aufträge können nach Teilabrechnung ergänzt werden), wir schauen, ob es
  sich bewährt. Keine Sperre.
- **Grüne Tage** in der Tagesleiste nur, wenn der Laden richtig offen ist
  (aktuell nicht Mo/Di). Andere Arbeitstage sind belegbar, aber nicht planmäßig
  (grau).
- **Jan** ist im Auftrag als Mechaniker vorbelegt.
- **Fahrräder** müssen bei der Auftragserfassung angelegt werden können, inkl.
  neuer Marke/Modell.
- **Auftragsseite:** Alles zur Werkstatt in einem Block unter den Kundendaten.

## Nächster Umbau der Auftragsseite (Wolfgang, 17.12.)

- Statusleiste (Angekündigt, Angenommen …) in den Werkstatt-Block setzen.
- Rechts neben „Kunde wartet“ ein Schalter **„Eskalation“**: Auftrag wird in
  allen Übersichten (Tafel, Liste) extra markiert.

## Abgleich 17.12.2026: Was Cycly/Zeitmechanik hat und Odoo noch nicht

Grundlage: ein echter pausierter Cycly-Reparaturauftrag (Feld für Feld) und die
Sammlung oben. ✔ = haben wir, ○ = fehlt.

**Wichtig vor dem Go-live**
- ○ **Fehlerbeschreibung / „Was ist zu tun“** als eigenes Textfeld (Cycly:
  „Geplante Arbeiten“, „Bemerkungen zum Auftrag“). Heute nur über Positionen
  oder den Verlauf. Gehört zum Agenda-Thema „interne Bemerkungen“: Bemerkung für
  den Kunden (gedruckt) vs. intern.
- ○ **Werkstattzettel und Klebeetikett drucken** (Cycly: „Werkstattzettel
  drucken“, „Klebeetikette drucken“) – Zettel/Etikett am Rad, damit Jan weiß,
  was zu tun ist und welches Rad zu welchem Auftrag gehört.
  **Vorgabe Wolfgang 17.12.2026:** Auf den Zettel nur Kundenname und Auftragsnummer – in der Werkstatt wird am PC gearbeitet. „Interne Notizen“ kommen nicht drauf.
- ○ **Kunde benachrichtigen** per E-Mail/SMS (Cycly: Knöpfe E-Mail/SMS am
  Kunden, z. B. „Rad ist abholbereit“). Odoo kann Mail; SMS braucht einen Dienst.
- ○ **Werkstatt-Onlinebuchung** (Kunde bucht Abgabetag auf der Website) – heute
  Cycly Booking. Ohne Ersatz kein Umstieg.
- ○ **Fotos/Dateien zum Auftrag** (Cycly: „Bilder, Dokumente und Dateien“, Foto
  vom Handy). In Odoo gehen Anhänge über den Verlauf – der soll aber versteckt
  werden (Agenda), also eigener Platz nötig.

**Sinnvoll, klein**
- ○ **Kilometerstand** bei Annahme (eBike-Display; Garantie, Leasing).
- ○ **Hinweis „Rahmennummer fehlt“** am Auftrag, wenn das Rad keine hat
  (Cycly warnt deutlich; wichtig für Leasing/Versicherung/Prophete).
- ○ **„Hinweise für die nächste Reparatur“** – passt an die Rad-Akte (dort gibt
  es schon „Notizen“; ggf. im Auftrag sichtbar machen).
- ○ **Markierungen** wie Zeitmechanik („VIP“, „wiederholter Aufenthalt“) –
  teilweise durch „Eskalation“ abgedeckt.

**Bewusst nicht / später**
- Mehrere Termine je Auftrag, Annahme-/Abholtermin – entschieden: nur ein
  Werkstatttermin.
- Vorgabezeiten, Stundenansatz je Auftrag, Arbeitszeit-Summe – entschieden:
  klein/groß.
- Material direkt aus dem Auftrag bestellen, „Material zu bestellen“ – später
  (Einkauf); bis dahin Pausengrund „Teile warten“.
- Mechaniker-App mit Start/Stopp und Zeiterfassung, Auswertungen – später.
- Leihrad – nicht nötig.

✔ schon da: Kunde, Rad mit Leasing/Versicherung, Status inkl. Pause mit Grund
und wer/wann (Verlauf), Werkstatttag, Mechaniker, Kunde wartet, Größe,
Auslastung, Kostenvoranschlag (= Angebot drucken), Positionen mit
Rechnungsempfänger, Kasse.

## Leasing, Versicherung, Garantie im Auftrag (17.12.2026)

Quelle: Cycly (Rad › Leasing & Versicherung: Anbieter/Servicepaket + Leasingnummer,
Versicherer + Versicherungsnummer; Kilometerstand je Auftrag; Garantie/Artikelnummer
am Rad) und Sandras Rechnungs-Checkliste (Partner-Handbuch):

| Fall | Braucht |
|---|---|
| Prophete Garantie | Case-Nr., Kaufdatum, Artikelnr. Hersteller (HAN), Seriennummer |
| Versicherung ohne Leasing | Rahmennummer, Schadennummer, Versicherungsnummer (Rechnung an Kunden) |
| Leasing-Versicherungsfall | Leasingnummer, Rahmennummer, Schadenart, Schadennummer |
| Leasing-Inspektion | Servicepaket, Freigabe-Code/Übergabetoken (JobRad, eurorad) |

Gebaut (`ebh_auftrag` 20.0.1.6.0): Block im Werkstatt-Bereich, **Fall** am Auftrag
(Fall-/Schadennummer, Schadenart, Freigabe-Code), **Rad** in der Rad-Akte
(Rahmennummer, Weitere Nummer, Kaufdatum, Artikelnr. Hersteller, Leasing,
Versicherung). Gelb hervorgehoben, sobald eine Position nicht der Kunde zahlt.
Auf der Rechnung: Rad, Rahmennummer, Fall-/Schadennummer, Schadenart,
Leasingvertrag, Versicherungsnr., Kilometerstand (Freigabe-Code nicht).

**Schritt 2 (offen):** Pflichtfelder je Rechnungsempfänger (z. B. Prophete: Case-Nr.,
Kaufdatum, Artikelnr.; Versicherung: Schadennummer, Rahmennummer).

## Übersichtlichkeit Auftragsseite – Vorschlag, wartet auf Runde mit Sandra (17.12.)

Stand bleibt vorerst so (Wolfgang). Vorschlag für die nächste Runde:
1. Block „Leasing · Versicherung · Garantie“ nur, wenn ein Dritter zahlt, das Rad
   Leasing/Versicherung hat oder eine Fallnummer da ist – sonst einklappbar.
2. Darin nur die passenden Teile (Leasing nur bei Leasing usw.).
3. Werkstatt-Block straffen: Kilometerstand neben Fahrrad, Statusleiste in den
   Block, „Kunde wartet“ + „Eskalation“ in einer Zeile; Kilometerfeld leer statt „0“.
4. Verlauf rechts verstecken (Agenda: interne Bemerkungen + Log).
