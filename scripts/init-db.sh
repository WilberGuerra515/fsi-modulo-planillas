#!/usr/bin/env bash
# Crea/inicializa la base de datos e instala el módulo planillas.
# Uso: bash scripts/init-db.sh [opciones_extra_de_odoo]
set -euo pipefail

DB_NAME="${DB_NAME:-fsi_planilla}"

docker compose run --rm odoo \
    -d "$DB_NAME" \
    -i planillas \
    --stop-after-init \
    "$@"

echo "Base '$DB_NAME' inicializada con el módulo planillas."
