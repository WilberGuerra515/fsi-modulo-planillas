# FSI-Planilla

[![CI](https://github.com/WilberGuerra515/fsi-modulo-planillas/actions/workflows/ci.yml/badge.svg)](https://github.com/WilberGuerra515/fsi-modulo-planillas/actions/workflows/ci.yml)

Sistema de Gestión de Personal y Planillas desarrollado para el proyecto de
Ingeniería de Sistemas de la Universidad Nacional de San Agustín de Arequipa
(UNSA).

| Dato | Valor |
| --- | --- |
| Repositorio | <https://github.com/WilberGuerra515/fsi-modulo-planillas> |
| Rama principal | `main` |
| Módulo | `addons/planillas` (`18.0.1.0.0`) |
| Stack | Odoo Community 18.0, Python 3, PostgreSQL 16, Docker Compose |
| URL local tras el arranque | <http://localhost:8069> |
| Estado | Alcance del MVP documentado; integración y verificación pendientes en este repositorio |

> Este repositorio incorpora progresivamente los archivos del proyecto
> original. El alcance descrito corresponde al MVP acordado por el equipo. La
> instalación, las pruebas y la aprobación final quedan pendientes de la
> integración de los archivos de los demás integrantes.

## Objetivo

Proporcionar una primera versión funcional, multiempresa y segura para
registrar y consultar el personal, sirviendo de base para futuras
funcionalidades de cálculo de planillas.

## Inicio rápido (Windows con Docker Desktop)

```powershell
git clone https://github.com/WilberGuerra515/fsi-modulo-planillas.git
cd fsi-modulo-planillas
Copy-Item .env.example .env
notepad .env
docker compose up -d --build
.\scripts\init-db.ps1 -DBName fsi_planilla
```

Reemplace los valores `cambiar_password_local` de `.env` por contraseñas
locales. `.env` está ignorado por Git y nunca se versiona.

Instrucciones completas, instalación manual desde el navegador y solución de
problemas: [`docs/instalacion.md`](docs/instalacion.md).

## Documentación

- [Análisis de la documentación entregada](docs/analisis_documentacion.md)
- [Arquitectura](docs/arquitectura.md)
- [Catálogos SUNAT](docs/catalogos_sunat.md)
- [Seguridad y multiempresa](docs/seguridad.md)
- [Instalación](docs/instalacion.md)
- [Pruebas y evidencia](docs/pruebas.md)
- [Integración continua (DevOps)](docs/devops.md)
- [Mejoras futuras](docs/roadmap.md)

## Estructura principal

```text
fsi-modulo-planillas/
├── addons/planillas/
│   ├── data/           # Catálogos SUNAT y activación de monedas
│   ├── demo/           # Empresas, trabajadores y usuarios ficticios
│   ├── models/         # Modelos ORM y dashboard
│   ├── security/       # Grupos, ACL e ir.rule por empresa
│   ├── static/src/scss/# Estilos del dashboard
│   ├── tests/          # Pruebas ORM
│   ├── views/          # Vistas, acciones y menús
│   ├── __manifest__.py
│   └── README.md
├── config/             # odoo.conf
├── docker/             # entrypoint.sh
├── docs/               # Documentación técnica
├── scripts/            # init-db.ps1, init-db.sh y validar_estatico.py
├── docker-compose.yml
├── Dockerfile
├── .env.example
└── README.md
```

## Qué incluye el MVP

| Área | Funcionalidad |
| --- | --- |
| Dashboard | Indicadores de trabajadores y contratos con acceso rápido a listados. |
| Trabajadores | CRUD, validación de documento/contacto/CUSPP, unicidad por empresa y archivado lógico. |
| Contratos | CRUD, estados calculados, control de solapamientos y finalización preservando historial. |
| Pagos | Periodicidad, medio de pago y datos bancarios restringidos. |
| Eventos | Suspensiones y bajas; la baja cierra el contrato vigente. |
| Catálogos | Tablas SUNAT versionadas en XML; se reutilizan `res.currency` y centros de costo nativos. |
| Seguridad | Cuatro perfiles, campos confidenciales y reglas `ir.rule` por empresa. |
| Multiempresa | `company_id`, `check_company=True` y `_check_company_auto` en los modelos operativos. |

### Perfiles

| Login demo | Perfil | Empresa |
| --- | --- | --- |
| `admin_planillas` | Administrador del ERP | Demo A y Demo B |
| `jefe_planillas` | Jefe de Personal | Demo A |
| `analista_planillas` | Analista de Planillas | Demo A |
| `consulta_planillas` | Usuario de Consulta | Demo B |

Las contraseñas no se versionan; asígnelas manualmente desde Odoo. Detalles en
[`docs/seguridad.md`](docs/seguridad.md).

## Validación pendiente en este repositorio

La validación completa depende de que se incorporen los archivos de código,
configuración y pruebas asignados a otros integrantes. Cuando el repositorio
esté integrado, ejecutar:

```powershell
python scripts/validar_estatico.py
docker compose run --rm odoo -d fsi_planilla -u planillas --test-enable --stop-after-init
```

Hasta ese momento no se afirma que las pruebas o la instalación hayan sido
verificadas en este repositorio.

## Fuera de alcance

No se implementan cálculo de planilla, aportes, impuestos, CTS,
gratificaciones, PLAME/T-Registro oficial, contabilización ni pagos bancarios.
Tampoco se ejecutó el SQL entregado: usa sintaxis MySQL e incluye sentencias
destructivas. Ver [`docs/roadmap.md`](docs/roadmap.md) y
[`docs/analisis_documentacion.md`](docs/analisis_documentacion.md).

## Autoría

Squad Personal — FSI UNSA. Documentación del producto incorporada por
`jigreda` (`jigreda@unsa.edu.pe`), Product Owner. Licencia del módulo:
AGPL-3.
