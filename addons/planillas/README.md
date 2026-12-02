# planillas

Módulo instalable de Odoo Community 18.0 para el proyecto
`fsi-modulo-planillas`.

## Propósito

Gestionar los datos maestros del personal: trabajadores, contratos, datos de
pago, suspensiones, bajas y catálogos SUNAT. La lógica de cálculo de planillas
no forma parte de este módulo en el MVP.

## Estructura

```text
planillas/
├── controllers/    # Controladores HTTP (sin uso en el MVP)
├── data/           # Catálogos y datos base
├── demo/           # Datos ficticios de demostración
├── models/         # Modelos ORM
├── security/       # Grupos, ACL y reglas multiempresa
├── static/         # SCSS del dashboard
├── tests/          # Pruebas automatizadas
└── views/          # Vistas y menús XML
```

## Instalación

Desde la raíz del repositorio:

```powershell
docker compose up -d --build
.\scripts\init-db.ps1 -DBName fsi_planilla
```

También se puede instalar/actualizar manualmente:

```powershell
docker compose run --rm odoo -d fsi_planilla -i planillas --stop-after-init
docker compose run --rm odoo -d fsi_planilla -u planillas --stop-after-init
```

## Modelos principales

| Modelo | Descripción |
| --- | --- |
| `pla.trabajador` | Dato maestro del personal. |
| `pla.contrato` | Historial contractual con estados calculados. |
| `pla.datos_pago` | Configuración de pago y campos bancarios. |
| `pla.suspension` | Suspensiones laborales. |
| `pla.baja` | Bajas y cierre del contrato vigente. |
| `pla.dashboard` | Indicadores temporales del panel. |
| `pla.*` catálogos | Tablas SUNAT versionadas. |

## Convenciones

- Prefijo de modelos: `pla.`.
- Toda la interfaz está en español.
- Los códigos SUNAT se cargan desde datos versionados, no desde código Python.
- Los catálogos `Tabla 17` y `Tabla 21` se marcan como pendientes de validación.
- No se versionan contraseñas ni datos personales reales.
