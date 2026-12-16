#!/usr/bin/env bash
# Deploy einer Umgebung auf dem VPS. Läuft im Checkout der Umgebung,
# nachdem GitHub Actions den Branch dort ausgecheckt hat:
#
#   /docker/odoo-dev   (Branch dev)  -> bash ops/deploy.sh dev
#   /docker/odoo-prod  (Branch main) -> bash ops/deploy.sh prod
#
# Ablauf: Image bauen, Datenbank starten, bei PROD vorher sichern,
# Odoo stoppen, eigene Module aktualisieren (-u), Odoo wieder starten.
# Eine leere Datenbank wird einmalig mit -i base angelegt.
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
DB_SERVICE="odoo-db-$ENV"
ADDONS_PATH=/mnt/extra-addons,/usr/lib/python3/dist-packages/odoo/addons

# Die Odoo-Version kommt aus Git (.env.example), nicht aus der .env auf dem Server.
# Exportiert hat sie Vorrang vor der .env, die docker compose sonst liest.
ODOO_VERSION="$(sed -n 's/^ODOO_VERSION=//p' .env.example | tr -d '\r')"
if [ -z "$ODOO_VERSION" ]; then
    echo "ODOO_VERSION fehlt in .env.example" >&2
    exit 2
fi
export ODOO_VERSION
echo "== Odoo-Version laut Git: $ODOO_VERSION"

compose() {
    docker compose --profile "$ENV" "$@"
}

# Alle eigenen Module; -u wirkt nur auf installierte, der Rest wird ignoriert
MODULES="$(find custom_addons -mindepth 2 -maxdepth 2 -name __manifest__.py \
    -exec dirname {} \; | xargs -n1 basename | sort | paste -sd, -)"

echo "== Image bauen ($WEB)"
compose build "$WEB"

echo "== Datenbank starten ($DB_SERVICE)"
compose up -d "$DB_SERVICE"
for _ in $(seq 1 30); do
    if compose exec -T "$DB_SERVICE" sh -c 'pg_isready -q -U "$POSTGRES_USER"'; then
        break
    fi
    sleep 2
done

INITIALIZED="$(compose exec -T "$DB_SERVICE" sh -c \
    "psql -U \"\$POSTGRES_USER\" -d $DB -tAc \
    \"select 1 from pg_tables where tablename = 'ir_module_module'\"" \
    2>/dev/null || true)"

# Odoo-Hauptversion der Datenbank (base-Modul, z. B. 19.0.1.3 -> 19) und des Images.
# Eine Datenbank lässt sich in der Community-Version nicht einfach auf die nächste
# Hauptversion heben (kein Upgrade-Dienst, OpenUpgrade erst später).
VERSION_SWITCH=""
if [ "$INITIALIZED" = 1 ]; then
    DB_MAJOR="$(compose exec -T "$DB_SERVICE" sh -c \
        "psql -U \"\$POSTGRES_USER\" -d $DB -tAc \
        \"select split_part(latest_version, '.', 1) from ir_module_module where name = 'base'\"")"
    IMAGE_MAJOR="$(compose run --rm --no-deps --label traefik.enable=false \
        --entrypoint python3 "$WEB" -c \
        'import odoo.release as r; print(r.version_info[0])' | tr -d '\r')"
    echo "== Datenbank $DB: Odoo $DB_MAJOR, Image: Odoo $IMAGE_MAJOR"
    if [ -n "$DB_MAJOR" ] && [ -n "$IMAGE_MAJOR" ] && [ "$DB_MAJOR" != "$IMAGE_MAJOR" ]; then
        if [ "$ENV" = prod ]; then
            echo "ABBRUCH: PROD-Datenbank ist Odoo $DB_MAJOR, Image ist Odoo $IMAGE_MAJOR." >&2
            echo "Versionswechsel in PROD nur von Hand, siehe docs/BETRIEB.md. Odoo läuft unverändert weiter." >&2
            exit 1
        fi
        VERSION_SWITCH="$DB_MAJOR"
    fi
fi

if [ "$ENV" = prod ] && [ "$INITIALIZED" = 1 ]; then
    echo "== Sicherung vor dem Deploy"
    bash ops/backup.sh prod vor-deploy
fi

echo "== Odoo stoppen ($WEB)"
compose stop "$WEB"

if [ -n "$VERSION_SWITCH" ]; then
    # Nur DEV: sichern, dann Datenbank und Dateiablage leeren; danach -i base.
    # Die Einrichtung steht in docs/EINRICHTUNG.md und wird neu geklickt.
    echo "== Versionswechsel DEV: Odoo $VERSION_SWITCH -> neue leere Datenbank"
    bash ops/backup.sh "$ENV" "vor-wechsel-odoo$VERSION_SWITCH"
    compose exec -T "$DB_SERVICE" sh -c \
        "dropdb -U \"\$POSTGRES_USER\" $DB && createdb -U \"\$POSTGRES_USER\" -O \"\$POSTGRES_USER\" $DB"
    docker run --rm -v "odoo-dev_odoo-web-data-$ENV:/data" alpine:3.20 \
        rm -rf "/data/filestore/$DB"
    INITIALIZED=""
fi

odoo_once() {
    # Eigener Container ohne HTTP; von Traefik ausgenommen
    compose run --rm --no-deps --label traefik.enable=false "$WEB" \
        odoo --addons-path="$ADDONS_PATH" -d "$DB" --no-http --stop-after-init "$@"
}

if [ "$INITIALIZED" = 1 ]; then
    echo "== Module aktualisieren: $MODULES"
    odoo_once -u "$MODULES"
else
    echo "== Leere Datenbank $DB: Grundinstallation (-i base)"
    odoo_once -i base
fi

echo "== Odoo starten ($WEB)"
# Ohne --remove-orphans: Im alten gemeinsamen Projekt "odoo-dev" liefen auch
# die PROD-Container, die dürfen hier nicht mit abgeräumt werden.
compose up -d "$WEB"
echo "Deploy $ENV fertig."
