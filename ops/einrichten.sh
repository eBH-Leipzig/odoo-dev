#!/usr/bin/env bash
# Richtet eine Odoo-Datenbank nach docs/EINRICHTUNG.md ein (Apps, Firma, Buchhaltung,
# Lager, Kasse, Partner, Benutzer, Werkstatt). Läuft im Checkout der Umgebung auf dem VPS:
#
#   bash ops/einrichten.sh dev
#   EBH_IBAN=DE.. bash ops/einrichten.sh prod     # IBAN optional, steht nicht im Repo
#
# Voraussetzung: Die Datenbank existiert (ops/deploy.sh hat -i base gemacht).
# Darf mehrfach laufen; Vorhandenes wird nicht doppelt angelegt. Testdaten gibt es keine.
# Ablauf: (PROD: Sicherung) → Odoo stoppen → Phase „vor“ → Apps installieren →
# Phase „nach“ → Odoo starten. Die Logik steht in ops/einrichtung.py.
set -euo pipefail

ENV="${1:-}"
case "$ENV" in
    dev) DB=dev_db ;;
    prod) DB=prod_db ;;
    *)
        echo "Aufruf: $0 dev|prod" >&2
        exit 2
        ;;
esac

cd "$(dirname "$0")/.."

WEB="odoo-$ENV"
# Echte Kunden-Mails/SMS nur auf PROD (sonst Umleitung an leipzig@)
if [ "$ENV" = prod ]; then
    export EBH_LIVE=1
fi
ADDONS_PATH=/mnt/extra-addons,/usr/lib/python3/dist-packages/odoo/addons
APPS="ebh_base,pos_sale,base_automation,project,hr,hr_holidays,ebh_fahrrad,ebh_auftrag,ebh_veloconnect"
if [ -f custom_addons/ebh_mail/__manifest__.py ]; then
    APPS="$APPS,ebh_mail"
fi

ODOO_VERSION="$(sed -n 's/^ODOO_VERSION=//p' .env.example | tr -d '\r')"
export ODOO_VERSION

compose() {
    docker compose --profile "$ENV" "$@"
}

odoo_run() {
    # Eigener Container ohne HTTP, Repo schreibgeschützt unter /mnt/repo
    compose run --rm -T --no-deps --label traefik.enable=false \
        -v "$PWD:/mnt/repo:ro" -e EBH_REPO=/mnt/repo -e EBH_PHASE -e EBH_IBAN -e EBH_LIVE \
        "$WEB" "$@"
}

if [ "$ENV" = prod ]; then
    echo "== Sicherung vor der Einrichtung"
    bash ops/backup.sh prod vor-einrichtung
fi

echo "== Odoo stoppen ($WEB)"
compose stop "$WEB"

echo "== Phase vor: Sprache, Firma"
EBH_PHASE=vor odoo_run odoo shell --addons-path="$ADDONS_PATH" -d "$DB" --no-http \
    <ops/einrichtung.py

echo "== Apps installieren: $APPS"
odoo_run odoo --addons-path="$ADDONS_PATH" -d "$DB" --no-http --stop-after-init -i "$APPS"

echo "== Phase nach: Einrichtung"
EBH_PHASE=nach odoo_run odoo shell --addons-path="$ADDONS_PATH" -d "$DB" --no-http \
    <ops/einrichtung.py

echo "== Odoo starten ($WEB)"
compose up -d "$WEB"
echo "Einrichtung $ENV fertig. Meldungen oben prüfen und in docs/AENDERUNGSPROTOKOLL.md eintragen."
