# Odoo-Zugang für Claude (MCP) auf einem Büro-PC einrichten

Stand 17.12.2026 – zuerst für **DEV** (odoo-dev.ebike-haus.de). Gleiches Muster wie
Paperless und NAS (lokale MCP-Server in der Claude-Desktop-App auf `ebh-ws`).

## Bausteine
- Odoo-Benutzer **„ClaudIA Silbermeier“**, Login `ki@eBike-Haus.de` (DEV, id 10; von Wolfgang neu angelegt).
  Gruppen: Verkauf (alle Belege), Lager, Rechnungen, Kasse, Projekt – keine
  Einstellungen/Administration.
- MCP-Server **`odoo-mcp`** (PyPI, MIT, github.com/erpipe-org/mcp-odoo): kein
  Odoo-Zusatzmodul nötig, Odoo 19+ über die neue JSON-2-Schnittstelle (Odoo 20
  hat sie; die alte XML-/JSON-RPC ist in 20 abgekündigt). Schreiben ist
  standardmäßig **aus**; mit Freigabe läuft jedes Schreiben über Vorschau →
  Prüfung → Bestätigung, mit Protokolldatei.

## Schritte
1. **Wolfgang:** In Odoo DEV als admin unter Einstellungen › Benutzer › Claudia
   ein Passwort setzen (selbst eintippen, Passwortmanager) – erledigt, falls schon beim Anlegen gesetzt.
2. **Wolfgang:** In einem privaten Fenster als `ki@eBike-Haus.de` anmelden → Mein Profil ›
   Sicherheit › **API-Schlüssel** „Claude MCP ebh-ws“ erzeugen. Schlüssel nicht in
   Chat oder Mail kopieren.
3. **Code-Sitzung auf dem PC** (Desktop-App, lokal auf ebh-ws) öffnen und
   schreiben: „Richte den Odoo-Zugang nach docs/odoo-mcp-einrichten.md ein.“
   Die Sitzung:
   - prüft `%USERPROFILE%\.local\bin\uvx.exe` (ist für das NAS schon da),
   - testet `uvx odoo-mcp --help`,
   - bestimmt die richtige `claude_desktop_config.json` (Store-Installation:
     `%LOCALAPPDATA%\Packages\Claude_*\LocalCache\Roaming\Claude\`, sonst
     `%APPDATA%\Claude\`) – siehe NAS-Skill, gleiche Falle,
   - schreibt ein Hilfsskript, das nach dem Beenden der App einträgt
     (Sicherungskopie, alle anderen Einträge behalten, UTF-8 ohne BOM):
     ```json
     "odoo-dev": {
       "command": "C:\\Users\\<NAME>\\.local\\bin\\uvx.exe",
       "args": ["odoo-mcp"],
       "env": {
         "ODOO_URL": "https://odoo-dev.ebike-haus.de",
         "ODOO_DB": "dev_db",
         "ODOO_TRANSPORT": "json2",
         "ODOO_JSON2_DATABASE_HEADER": "1",
         "ODOO_USERNAME": "ki@eBike-Haus.de",
         "ODOO_PASSWORD": "<API-Schlüssel, trägt Wolfgang selbst ein>",
         "ODOO_API_KEY": "<derselbe API-Schlüssel>",
         "ODOO_MCP_ENABLE_WRITES": "1",
         "ODOO_MCP_AUDIT_LOG": "C:\\Users\\<NAME>\\.config\\odoo-mcp\\audit.jsonl"
       }
     }
     ```
   - Den API-Schlüssel setzt Wolfgang selbst in die Datei ein (Notepad), die
     Sitzung zeigt ihm die Stelle.
4. Claude-App beenden (Taskleiste › Rechtsklick › Beenden), startet neu.
   Kontrolle: Einstellungen › Desktop-App › Lokale MCP-Server › `odoo-dev` „Läuft“.
5. Test im neuen Chat: „Zeig mir die offenen Werkstattaufträge in Odoo DEV.“

## Stolperfallen (17.12.2026)
- **odoo-mcp 1.3.0** liest die Umgebungsvariablen nur, wenn `ODOO_URL`, `ODOO_DB`,
  `ODOO_USERNAME` **und** `ODOO_PASSWORD` alle gesetzt sind – auch bei JSON-2.
  Sonst „No Odoo configuration found“. `ODOO_PASSWORD` = API-Schlüssel.
- **Konfigurationsdatei:** Die aktuelle Desktop-App (Store-Version 19.x) liest
  nicht mehr `LocalCache\Roaming\Claude\claude_desktop_config.json`. Richtig ist
  die Datei, in der die übrigen Server (z. B. `paperless`) stehen – am sichersten
  über „Konfiguration bearbeiten“ in der App öffnen und prüfen. Erweiterungen
  liegen unter `%LOCALAPPDATA%\Claude-Data\claude_<id>\`.
- Änderungen nur bei **beendeter** App speichern, sonst überschreibt die App sie.
- API-Schlüssel normaler Benutzer gelten max. 30 Tage; länger über eine Gruppe
  mit längerer „API Keys maximum duration“ (geplant: Gruppe „KI-Zugang“, 365 Tage).

## Hinweise
- Name `odoo-dev` kurz halten (Werkzeugnamen max. 64 Zeichen).
- Für PROD später eigener Eintrag `odoo` mit eigenem Schlüssel.
- Der Schlüssel steht im Klartext in der Konfigurationsdatei auf dem PC – wie bei
  den anderen lokalen Diensten; nur auf Büro-PCs einrichten.
- Verlauf in Odoo zeigt Claudes Änderungen als „ClaudIA Silbermeier“.

## Freigabe für eigene Methoden (KI-Zusammenfassung)

odoo-mcp blockiert unbekannte Methoden mit Nebenwirkung. Für den Kasten „Was steht an“
muss ClaudIA diese beiden aufrufen dürfen – in der Richtliniendatei
(`ODOO_MCP_POLICY_FILE`, Standard `odoo_mcp_policy.json` im Startordner) oder per
Umgebungsvariable in der Konfiguration:

```json
"ODOO_MCP_ALLOWED_SIDE_EFFECT_METHODS": "sale.order.ebh_zusammenfassung_offen,sale.order.ebh_zusammenfassung_setzen"
```

`ebh_zusammenfassung_offen` liest nur; `ebh_zusammenfassung_setzen` schreibt ausschließlich
die drei KI-Felder (ohne Feldänderungs-Protokoll).

**Eingetragen 17.12.2026 abends** (Wolfgang, Konfiguration auf ebh-ws) und getestet.
Achtung JSON-2: eigene Methoden nur mit **kwargs** aufrufen, Datensatz-IDs als `ids`
(z. B. `{"ids": [5], "text": "…", "naechster_schritt": "…"}`); Positionsargumente lehnt
odoo-mcp ab.

Geplante Aufgabe „Odoo DEV: Werkstatt ‚Was steht an' zusammenfassen“: Mo–Sa 10–18 Uhr
stündlich (Minute 23), läuft auf ebh-ws, schreibt nur die drei KI-Felder, keine Meldungen.
