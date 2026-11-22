#!/bin/sh
# Genera la configuración de ejecución con los valores del entorno.
# Las credenciales nunca se versionan: se inyectan desde .env en el contenedor.
set -eu

umask 077

: "${DB_HOST:=db}"
: "${DB_PORT:=5432}"
: "${DB_NAME:=fsi_planilla}"
: "${DB_USER:=fsi_user}"
: "${DB_PASSWORD:?DB_PASSWORD debe definirse en el archivo .env}"

BASE_CONF="/etc/odoo/odoo.conf"
RUNTIME_CONF="/etc/odoo/odoo.runtime.conf"

cp "$BASE_CONF" "$RUNTIME_CONF"

{
    printf '\n# Parámetros inyectados en tiempo de ejecución\n'
    printf 'db_host = %s\n' "$DB_HOST"
    printf 'db_port = %s\n' "$DB_PORT"
    printf 'db_user = %s\n' "$DB_USER"
    printf 'db_password = %s\n' "$DB_PASSWORD"
    if [ -n "${ODOO_ADMIN_PASSWORD:-}" ]; then
        printf 'admin_passwd = %s\n' "$ODOO_ADMIN_PASSWORD"
    fi
} >> "$RUNTIME_CONF"

exec odoo --config="$RUNTIME_CONF" "$@"
