# Konzept Kommunikation am Werkstattauftrag (Entwurf 17.12.2026)

Grundlage: Antworten Wolfgang 17.12.2026, Konzept von ihm freigegeben.

**Stand 17.12.2026 (DEV, ebh_auftrag 20.0.1.7.0):** Verlauf ausgeblendet mit Knopf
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
