# Konzept Kommunikation am Werkstattauftrag (Entwurf 17.12.2026)

Grundlage: Antworten Wolfgang 17.12.2026, Konzept von ihm freigegeben.

**Stand 17.12.2026 abends (DEV, ebh_auftrag 20.0.1.8.0):** Umbau rechter Bereich, KI-Kasten, Eskalation, Werkstattzettel gebaut (siehe Entscheidungen unten); geplante Aufgabe für ClaudIA folgt. Vorher (20.0.1.7.0): Verlauf ausgeblendet mit Knopf
„Verlauf zeigen“, Feld „Was ist zu tun“. Zum Ansehen: Testauftrag S00005 (angeheftete
Notiz, Was ist zu tun). Noch nicht gebaut: Abholbereit-Abfrage, „Kunde fragen“,
Herstellertickets über Aktivitäten, WhatsApp-Warteschlange, bevorzugter Kanal.

## Vorgaben Wolfgang
1. Kanäle zum Kunden: **Mail, SMS, WhatsApp**. WhatsApp zunächst ohne API über
   Claudes Browsersteuerung (WhatsApp Web) – ob das so bleibt, ist offen.
2. **Abholbereit:** Beim Setzen kommt eine kurze Frage, ob die Info raus soll –
   manchmal soll sie (noch) nicht raus.
3. **Hersteller/Portale:** Claude kann Tickets einreichen, aber der Mitarbeiter
   entscheidet per Abfrage. Will er nicht, behält Claude die Daten trotzdem im
   Blick und trägt Case-Nummer usw. nach.
4. **Intern:** Den rechten Bereich (Verlauf) gemeinsam ansehen: was es gibt, was
   wir anpassen, ob wir etwas Neues bauen. Muss übersichtlich bleiben.

## Was der rechte Bereich in Odoo 20 schon kann
| Funktion | Wofür bei uns |
|---|---|
| **Nachricht senden** (an Kunde/Abonnenten, per Mail) | Rückfragen, Abholbereit, KV an den Kunden |
| **Notiz hinterlassen** (nur intern, mit @Erwähnung → Benachrichtigung) | Interne Absprachen, „@Jan bitte Akku prüfen“ |
| **Angeheftete Nachrichten** | Wichtige Hinweise oben halten („nur nachmittags erreichbar“) |
| **Aktivitäten** (Aufgabe mit Fälligkeit und Zuständigem) | Rückruf, KV nachfassen, Aufgaben für Claude |
| **Anhänge** (eigene Ansicht, hochladen) | Fotos, KV, Kaufbeleg, Portal-PDFs |
| **Suche im Verlauf**, Abonnenten | – |
| **Änderungsprotokoll** (Status, Termin, Mechaniker …) | **zu präsent** – das ist das Problem |

## Vorschlag rechter Bereich
- Standardansicht zeigt nur **Gespräch**: Nachrichten mit dem Kunden (egal über
  welchen Kanal) und interne Notizen. Feldänderungen (Status, Termin, Mechaniker)
  werden **ausgeblendet** und nur über einen Schalter „Verlauf zeigen“ sichtbar.
- Wichtige Notizen **anheften** statt eigenem Feld.
- Fotos/Dokumente über **Anhänge** (oben im Bereich, nicht im Nachrichtenstrom).
- Im Auftrag selbst (links) nur ein Textfeld **„Was ist zu tun“** (Kundenschilderung,
  wird auf Werkstattzettel/Bon gedruckt). Alles Interne läuft über Notizen.
- Alternative, falls das zu voll bleibt: rechten Bereich unter den Auftrag
  setzen (Odoo kann das je Ansicht) und nur bei Bedarf aufklappen.

## Kanäle
- **Mail:** Odoo kann das direkt (eigenes Postfach für Odoo ist geplant, kd@).
- **SMS:** Odoo-SMS kostet Guthaben bei Odoo (IAP). Alternative: **sipgate** hat
  eine SMS-Schnittstelle und ihr nutzt sipgate schon – prüfen.
- **WhatsApp:** Odoo legt die Nachricht als „zu senden über WhatsApp“ ab, Claude
  verschickt sie per WhatsApp Web und trägt Antworten des Kunden wieder in den
  Verlauf ein. Je Kunde ein Feld **„bevorzugter Kanal“** (+ Zustimmung WhatsApp).

## Abläufe
1. **Abholbereit:** Status „Abholbereit“ → Fenster „Kunde informieren?“ mit
   vorgeschlagenem Kanal und Text → *Jetzt senden* / *Später* / *Nicht senden*.
   „Später“ legt eine Aktivität an. Gesendetes steht im Verlauf.
2. **Rückfrage an den Kunden:** Knopf „Kunde fragen“ → Textvorschlag (Claude
   kann formulieren), Mitarbeiter schickt selbst ab.
3. **Ticket beim Hersteller/Portal:** Sobald ein Hersteller oder eine
   Versicherung/Leasing zahlt bzw. Pausengrund „Garantie-/Versicherungsfreigabe
   warten“ → Frage „Soll Claude den Fall einreichen?“
   - *Ja:* Aktivität für den Benutzer „Claudia“ → Claude reicht ein (Partner-
     Handbuch), trägt Fallnummer ein, schreibt eine Notiz.
   - *Nein:* Claude beobachtet (Portal, Mails wie Prophete-Feeds) und trägt
     Fallnummer/Status nach.
4. **Aufgaben für Claude** generell als Aktivitäten am Benutzer „Claudia“ –
   Odoo-Standard, sichtbar, abhakbar. Claudes geplante Aufgabe arbeitet sie ab.

## Offene Fragen (Sandra)
- Textvorlagen: Abholbereit, KV-Freigabe, Teile verzögert.
- WhatsApp-Zustimmung: wie und wo erfasst (siehe Idee QR-Code bei Radabgabe)?
- Benutzer „Claudia“ in Odoo anlegen (technischer Benutzer, eingeschränkte Rechte).

## Entscheidungen 17.12.2026 (Abend, Wolfgang)
- **Notizen-Regel:** Links „Interne Notizen“ = was zu tun ist (aktueller Stand, wird geändert).
  Rechts „Notiz hinterlassen“ = was passiert ist (wer, wann; @Erwähnung benachrichtigt).
  „Nachricht senden“ geht an den Kunden → bei Werkstattaufträgen umbenennen („An Kunde senden“).
- **Kundenhinweise bleiben am Auftrag** (angeheftet oder in „Interne Notizen“), nicht am Kontakt.
- **Werkstattzettel:** nur Kundenname und Auftragsnummer (Werkstatt arbeitet am PC).
- **KI-Kasten „Was steht an“** oben im rechten Bereich (über den Aktivitäten): Zusammenfassung
  aus Status, Pausengrund, internen Notizen, Notizen rechts und offenen Aktivitäten, klar als KI
  mit Uhrzeit gekennzeichnet, nur bei Aufträgen mit mehr als 2–3 Einträgen.
  **Ohne Claude-API in Odoo** (Wolfgang: sonst müssten Skills an zwei Stellen gepflegt werden):
  ClaudIA schreibt die Zusammenfassung über die MCP-Anbindung (geplante Aufgabe, nur geänderte
  Aufträge; PC mit Claude-App muss laufen). Dazu „Nächster Schritt“ als Zeile auf den Karten
  der Werkstattübersicht (Vorschlag Claude).
- **Gebündelt ausrollen:** Kleinigkeiten sammeln, nicht einzeln deployen (Deploy dauert).
- **Umbau rechter Bereich (Wolfgang, 17.12. abends):** Ein Ort für alles, Feld „Interne Notizen“
  links fällt wieder weg. Knöpfe in dieser Reihenfolge: **„Neue Notiz“** (statt „Notiz
  hinterlassen“, zuerst), **„Nachricht senden“** (an den Kunden), **„Aktion planen“** (statt
  „Aktivität“). Keine Avatare, Name klein und farbig mit Uhrzeit wie im WhatsApp-Gruppenchat –
  der Inhalt zählt, nicht wer es geschrieben hat. Abonnenten/Suche ausblenden.
  **Kein Anheften-oben:** würde ohne Automatik keiner nutzen, zu viel neben dem KI-Kasten.
  Kundenschilderung und Hinweise stehen als Notiz im Verlauf und fließen in „Was steht an“ ein.

## Mails – Weg für den Start (Wolfgang, 17.12.2026 spät)
„Ich muss am Ende alles kapieren und jeder im Team – wenn ich schon zweifle, ist das zu heikel.“
- **Thunderbird bleibt der einzige Posteingang** (leipzig@, Schlagwörter, Mail-Bearbeitung durch ClaudIA).
- **Odoo verschickt nur** (Fertig-Meldung, Angebote, Rechnungen, Rückfragen) – Absender und
  Antwortadresse leipzig@ (Strato, `mail.default.from`/`mail.catchall.alias` = leipzig),
  Auftragsnummer im Betreff.
- **Antworten:** ClaudIA erkennt die Auftragsnummer und legt bei der Mail-Bearbeitung eine Notiz
  im Auftrag an (Skill mails-bearbeiten ergänzen, sobald PROD läuft).
- **Gesendet-Kopie:** Odoo legt jede verschickte Mail per IMAP in „Sent Items“ von leipzig@ ab
  (nächstes Paket).
- Kein eigenes Odoo-Postfach vorerst; später entscheiden. Odoos automatische Adressen
  (kasse-laden@, sales@ …) entfernen (nächstes Paket).
