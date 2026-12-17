# 0003 Rechnungsempfänger je Auftragsposition

Jede Position eines Verkaufs- oder Werkstattauftrags hat einen eigenen Rechnungsempfänger. Abgerechnet wird je Empfänger, der Kundenanteil läuft über die Kasse. Modul `ebh_auftrag`.

## Status

Angenommen (Wolfgang, 17.12.2026)

## Kontext

Ein Werkstattauftrag hat oft mehrere Zahler: Leasinggesellschaft (Inspektion), Kunde (Verschleiß über Budget, Eigenanteil), Versicherung (Schaden), Hersteller (Garantie). In Cycly gibt es einen Rechnungsempfänger pro Auftrag; der Zahler steht im Positionstext („Zahlt: Kunde“) und der Auftrag wird beim Bezahlen geteilt. Odoo-Standard kennt ebenfalls nur einen Rechnungsempfänger (`partner_invoice_id`) pro Auftrag.

## Entscheidung

1. Feld **Rechnungsempfänger** (`ebh_rechnungsempfaenger_id`) an jeder Position, Vorgabe = Rechnungsadresse des Auftrags. Ändert sich die Rechnungsadresse, ziehen die Positionen mit, die auf der alten standen.
2. **Auswahl:** Oben die passenden Empfänger mit Rolle – Kunde, Leasinggesellschaft, Versicherung und Hersteller (über die Marke) aus der Rad-Akte am Auftrag; darunter alle Kontakte (Vorgabe Wolfgang). Hat ein Partner „Rechnungen gehen an“, wird diese Firma vorgeschlagen.
3. **Abrechnung:** Bei mehreren Empfängern erzeugt „Rechnung erstellen“ je Empfänger außer dem Kunden eine eigene Rechnung; Abschnitte kommen nur mit, wenn sie eigene Positionen enthalten. Der **Kunde zahlt seinen Teil an der Kasse** (Vorgabe Wolfgang): Die Kasse lädt aus dem Auftrag nur die Kundenpositionen. Mit nur einem Empfänger bleibt alles wie im Standard.
4. Am Partner ein kurzer Hinweis **„So rechnen wir ab“** (Portal, Mail, Token). Ausführliche Abläufe bleiben im Partner-Handbuch (eine Quelle für Details); Claude erledigt die Abrechnung im Nachgang danach.

## Folgen

- Der Umweg über „Zahlt: …“ im Positionstext entfällt.
- Versicherungen ohne Leasing (Alteos, Fahrsicherung) bekommen keine eigene Rechnung: Dort zahlt laut Handbuch der Kunde, die Position bleibt auf dem Kunden.
- Offen: Werkstatt-Status, Diagnosepauschale, automatische Vorgaben je Leasinggesellschaft (z. B. Inspektion → Leasing), Pflichtangaben auf Rechnungen (Schaden-/Leasingnummer).
