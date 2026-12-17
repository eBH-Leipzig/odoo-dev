# Kasse und TSE in Odoo Community (Recherche 17.12.2026)

Keine Steuerberatung – vor der Entscheidung mit Sandra/Steuerberatung abstimmen.

## Pflicht
- Elektronische Kassen brauchen eine zertifizierte TSE (KassenSichV, § 146a AO).
- Seit 1.1.2025 Meldepflicht über „Mein ELSTER“: neue Kassensysteme innerhalb
  eines Monats nach Anschaffung melden, außer Betrieb genommene ebenso
  (gilt auch beim Wechsel von Cycly).

## Odoo
- Odoos eigene Lösung `l10n_de_pos_cert` (Cloud-TSE fiskaly) gibt es **nur in
  Enterprise**, nicht in Community (in unserem Odoo-20-Quellcode nicht enthalten).
- Fremdmodule für Community:
  - **initOS** (Hamburg-Umland): Cloud-TSE über fiskaly, DSFinV-K-Export als
    eigenes Modul; Versionen 15–19 genannt, **20 nicht**; nur mit Vertrag +
    Wartungsvertrag; Preis auf Anfrage. https://www.initos.com/en/tse-module/
  - **Intero Technologies**: TSE-Modul mit fiskaly (Edition/Version unklar).
  - **DAHMANI LIMITED** „Germany KassenSichV DSFinV-K TSE Pro“: 149 $ einmalig,
    OPL-1, Odoo 17–20, Adapter für fiskaly/Swissbit Cloud/Deutsche Fiskal
    (eigener TSE-Vertrag nötig), keine Bewertungen. Unbekannter Anbieter.
- fiskaly Cloud-TSE kostet laut Forumsbeitrag ca. 15 € je Kasse/Monat
  (nicht offiziell geprüft); braucht Internet.

## Optionen
1. Odoo Enterprise (Lizenz je Nutzer) – offizielle Lösung.
2. Community + initOS – erst klären, ob/wann Odoo 20 geht und was es kostet.
3. Community + günstiges Fremdmodul – Risiko (Anbieter, Pflege, Prüfung).
4. Übergang: Kasse bleibt vorerst in Cycly/separater zertifizierter Kasse,
   Odoo für Werkstatt/WaWi – doppelte Erfassung.
