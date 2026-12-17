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
  lässt sich jeder Kontakt suchen. Vorgabe ist der Kunde. Bereits abgerechnete
  Positionen sind gesperrt (Rechnung und Auftrag sollen zusammenpassen).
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

Werkstatt
=========

* App **Werkstatt › Aufträge**: Tafel nach Status (Angekündigt, Angenommen,
  In Arbeit, Pausiert, Abholbereit, Erledigt), Karten lassen sich ziehen.
  Neue Aufträge dort sind Werkstattaufträge und starten mit „Angekündigt“.
* Im Auftrag: Haken **Werkstattauftrag**, Statusleiste oben.
* **Pausiert** braucht einen **Pausengrund**; „Pausiert seit“ wird automatisch
  gesetzt und beim Weitermachen geleert. Wird eine Karte auf „Pausiert“
  gezogen, fragt Odoo nach dem Grund – dann im Auftrag wählen.
* Pausengründe pflegen: **Werkstatt › Konfiguration › Pausengründe**
  (Daten in der Datenbank, siehe ``docs/EINRICHTUNG.md``).
* API: ``sale.order.ebh_status_setzen(status, pausengrund_id=False)``

Werkstattplanung
================

Entscheidung: ``docs/adr/0004-werkstattplanung-nach-punkten.md``.

* Im Auftrag ein Block **Werkstatt** unter den Kundendaten: Fahrrad,
  Auftragsart, Kunde wartet, Größe, Werkstatttermin, Mechaniker (der als
  „vorbelegt“ markierte ist voreingestellt). Darunter die **Tagesleiste**:
  grün = passt, gelb = passt nur mit Puffer, rot = voll, grau = Laden zu
  (belegbar, aber nicht planmäßig). Klick setzt den Termin.
* Größe: aus dem größten Arbeitswert (Feld „Werkstatt-Größe“ am Artikel),
  klein = 1 Punkt, groß = 2 Punkte, ohne Arbeitswert klein. Von Hand änderbar.
* **Werkstatt › Aufträge** (Tafel): Spalten nach Status, „Angenommen“ je
  Mechaniker. In jeder Spalte die Aufträge nach Werkstatttag mit Überschrift,
  in den Mechaniker-Spalten mit Belegung des Tages. „Ohne Termin“ steht oben,
  „Kunde wartet“ im Tag zuerst. Ziehen in eine Spalte setzt Status/Mechaniker;
  den Tag setzt man im Auftrag.
* Pausieren gibt den Tag frei. „Kann weiter“ (an der Karte) setzt den Auftrag auf
  „Angenommen“, er steht dann unter „Ohne Termin“.
* Geschlossene Tage lassen sich in der Tagesleiste trotzdem buchen (Ausnahme).
* Mechaniker pflegen: **Werkstatt › Konfiguration › Mechaniker**
  (Punkte pro Tag, Puffer, verknüpfter **Mitarbeiter**). Die Kapazität eines
  Tages kommt aus der Arbeitszeit des Mitarbeiters abzüglich Abwesenheiten
  (App Abwesenheiten) und Feiertagen/Betriebsferien. Ohne Mitarbeiter gelten
  die Laden-Öffnungszeiten.
* Tage, an denen die Werkstatt arbeitet, der Laden aber zu ist, zeigen
  „Laden zu“ (Tagesleiste und Tagesüberschrift).
* API: ``ebh.werkstattplan.ebh_auslastung(datum_von, tage=14, mechaniker_id=False,
  ohne_id=False)``, ``ebh.werkstattplan.ebh_tage(daten, mechaniker_id=False)``,
  ``sale.order.ebh_einplanen(datum, mechaniker_id=None)``, ``sale.order.ebh_weiter()``

API
===

* ``sale.order.ebh_empfaenger_vorschlaege()`` → ``{"<Partner-ID>": "<Rolle>"}``

Versionen
=========

* 20.0.1.12.0 – Mails neu gestaltet: Logo mit gelber Linie, Text, Gruß „Mit herzlichen
  Grüssen aus Leipzig“ mit Namen des Absenders (nur bei persönlichen Nachrichten),
  Firmenblock wie in Wolfgangs Mail-Signatur (ohne Bank). Odoo-Benutzersignaturen
  entfallen. Belege nach DIN 5008 (eigenes Seitenformat, Logo im Inhalt der ersten Seite).
* 20.0.1.10.0 – Belege im eBike-Haus-Stil: eigenes Berichtslayout „eBike-Haus“ (Logo
  rechts, Absenderzeile, Fußzeile in vier Spalten aus Firmendaten mit Bank ohne
  Umbruch), keine Steuerspalte (außer bei gemischten Sätzen), Summen „Gesamtbetrag /
  darin enthalten … / Nettobetrag“, Fahrrad-Kasten auf Angebot/Auftrag/Rechnung, kein
  Vertriebsmitarbeiter. Auftrags-/Rechnungsnummer wird an selbst gesetzte Betreffs
  angehängt. Kopie gesendeter Mails per IMAP in „Sent Items“ (nur live).
* 20.0.1.9.0 – „Kunde informieren?“ beim Wechsel auf Abholbereit (Statusleiste) bzw.
  Knopf in Auftrag und Werkstatt-Karte: SMS (Odoo-SMS, vorgewählt bei Handynummer),
  Mail (über leipzig@) oder WhatsApp als Aktion für ClaudIA. Texte anpassbar über
  Systemparameter ``ebh.text.fertig_sms|fertig_mail|fertig_whatsapp``. Testmodus:
  solange ``ebh.kommunikation_live`` nicht 1 ist, gehen Mails an leipzig@ („[DEV-Test
  an …]“) und SMS werden nur vermerkt. Alle Odoo-Mails im eBH-Layout (weiße Karte,
  Fußzeile mit Adresse, ohne „Powered by Odoo“), ohne die Kernvorlagen zu ändern.
* 20.0.1.8.1 – KI-Daten: Positionsnamen ohne Beschreibung, Notizen als intern erkannt;
  Suche/Abonnenten im deutschen Odoo ausgeblendet.
* 20.0.1.8.0 – Rechter Bereich umgebaut: Knöpfe „Neue Notiz“, „Nachricht senden“,
  „Aktion planen“; Einträge als kleine Boxen ohne Bilder, Name farbig; Suche und
  Abonnenten ausgeblendet; Kasten „Was steht an“ (KI) oben. Neue Felder „Was steht
  an“, „Nächster Schritt“ (auf den Karten der Werkstatt) – geschrieben von ClaudIA
  über ``ebh_zusammenfassung_offen()`` / ``ebh_zusammenfassung_setzen()``.
  „Eskalation“ neben „Kunde wartet“ (rot in Tafel und Liste, Filter). Statusleiste
  im Werkstatt-Block. Kilometerstand leer statt 0. Werkstattzettel (A6, nur Name und
  Auftragsnummer). Feld „Interne Notizen“ wieder entfernt (alles rechts).
* 20.0.1.7.2 – Feld heißt „Interne Notizen“ (steht nicht auf der Rechnung).
* 20.0.1.7.1 – „Was ist zu tun“ unter den Leasing-/Versicherungsblock, direkt über die
  Auftragspositionen (Wunsch Wolfgang).
* 20.0.1.7.0 – Feld „Was ist zu tun“ im Werkstatt-Block. Rechter Bereich:
  Feldänderungen und Systemhinweise standardmäßig ausgeblendet, Knopf
  „Verlauf zeigen“ blendet sie ein (gilt für alle Datensätze, im Browser gemerkt).
* 20.0.1.6.1 – Gelber Fall-Block mit ``role="status"`` (Odoo meldete sonst
  eine Barrierefreiheits-Warnung beim Laden der Ansicht).
* 20.0.1.6.0 – Kilometerstand im Auftrag (mit Datum in die Rad-Akte); Block
  „Leasing · Versicherung · Garantie“ im Werkstatt-Bereich (Fall-/Schadennummer,
  Schadenart, Freigabe-Code, Rad-Angaben), gelb hervorgehoben, sobald eine
  Position nicht der Kunde zahlt; Rad und Fall auf der Rechnung. Korrektur:
  Zahlt ein Dritter alle Positionen, geht die Rechnung an ihn (vorher an den Kunden).
* 20.0.1.5.0 – Werkstatt-Block im Auftrag unter den Kundendaten (Fahrrad,
  Auftragsart, Kunde wartet, Größe, Termin, Mechaniker, Tagesleiste); Gültigkeit
  und Lieferdatum bei Werkstattaufträgen ausgeblendet; Mechaniker „vorbelegt“;
  grün nur an Tagen mit offenem Laden, sonst grau („Ausnahme“).
* 20.0.1.4.0 – Kapazität nach Arbeitszeit und Abwesenheit des Mitarbeiters,
  Hinweis „Laden zu“; hängt jetzt an ``hr``.
* 20.0.1.3.2 – Neuer Mechaniker bekommt sofort seinen Spaltennamen.
* 20.0.1.3.1 – „Ohne Termin“ steht in der Spalte oben.
* 20.0.1.3.0 – Tafel mit Spalte je Mechaniker und Tagesüberschriften statt
  eigener Plan-Seite; geschlossene Tage buchbar.
* 20.0.1.2.1 – Plan: Positionen ohne Text brachen das Board ab.
* 20.0.1.2.0 – Werkstattplanung: Termin, Mechaniker, Kunde wartet, Größe,
  Tagesleiste, Board „Plan“.
* 20.0.1.1.1 – Spalte „Zahlt“ breiter (Namen lesbar).
* 20.0.1.1.0 – Werkstatt-Status und Pausengründe, App Werkstatt.
* 20.0.1.0.0 – erste Version.
