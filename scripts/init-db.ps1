# Crea/inicializa la base de datos e instala el módulo planillas desde Windows.
# Uso: .\scripts\init-db.ps1 [-DBName fsi_planilla]
param(
    [string]$DBName = $env:DB_NAME
)

if ([string]::IsNullOrWhiteSpace($DBName)) {
    $DBName = "fsi_planilla"
}

docker compose run --rm odoo -d $DBName -i planillas --stop-after-init @args

if ($LASTEXITCODE -ne 0) {
    throw "No se pudo inicializar la base de datos."
}

Write-Host "Base '$DBName' inicializada con el módulo planillas."
