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
         "ODOO_API_KEY": "<trägt Wolfgang selbst ein>",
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

## Hinweise
- Name `odoo-dev` kurz halten (Werkzeugnamen max. 64 Zeichen).
- Für PROD später eigener Eintrag `odoo` mit eigenem Schlüssel.
- Der Schlüssel steht im Klartext in der Konfigurationsdatei auf dem PC – wie bei
  den anderen lokalen Diensten; nur auf Büro-PCs einrichten.
- Verlauf in Odoo zeigt Claudes Änderungen als „ClaudIA Silbermeier“.
