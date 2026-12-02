# Arquitectura

## Vista general

```text
Navegador
   |
   | http://localhost:8069
   v
┌──────────────────────────┐      ┌──────────────────────────┐
│ Contenedor odoo          │      │ Contenedor db            │
│ Odoo Community 18.0      │ ---> │ PostgreSQL 16            │
│ addons/planillas montado │      │ volumen pgdata           │
│ volumen odoo_data        │      │ healthcheck              │
└──────────────────────────┘      └──────────────────────────┘
```

`docker-compose.yml` define ambos servicios. El entrypoint
`docker/entrypoint.sh` genera un archivo de configuración runtime a partir de
variables de entorno, de modo que no hay credenciales versionadas.

## Módulo `planillas`

El módulo usa exclusivamente el ORM de Odoo. El SQL entregado se trató como
documento de referencia y no se ejecutó.

| Capa | Contenido |
| --- | --- |
| `models/` | `pla.trabajador`, `pla.contrato`, `pla.datos_pago`, `pla.suspension`, `pla.baja`, `pla.dashboard` y 11 catálogos con prefijo `pla.`. |
| `data/` | Códigos SUNAT y activación de monedas `PEN`/`USD`. |
| `demo/` | Dos empresas ficticias, cinco trabajadores, contratos, pagos, suspensiones, baja y cuatro usuarios de prueba. |
| `security/` | Cuatro grupos, ACL por modelo, cinco reglas `ir.rule` por empresa. |
| `views/` | Formularios, listas, búsquedas, acciones y menús en español. |
| `static/src/scss/` | Estilos del dashboard: azul oscuro, gris y blanco. |
| `tests/` | Pruebas ORM con `TransactionCase`. |

## Decisiones de modelo

- **Moneda:** se reutiliza `res.currency` en lugar de crear un catálogo propio.
- **Centro de costos:** se reutiliza `account.analytic.account`.
- **Catálogos normativos:** modelos propios `pla.*`, con `code`, vigencia,
  `validado` y `nota_validacion`.
- **Tablas 17 y 21:** cargadas con `validado=False` porque el acta las marca
  como pendientes de validación.
- **Dashboard:** `TransientModel` con campos calculados sobre los modelos
  operativos; no almacena datos de negocio.

## Seguridad

La seguridad se aplica en tres niveles:

1. **Grupos y ACL:** cuatro perfiles jerárquicos definidos en
   `security/planillas_groups.xml` y permisos por modelo en
   `ir.model.access.csv`.
2. **Campos sensibles:** `groups=` directo en remuneración y datos bancarios.
3. **Reglas por empresa:** `ir.rule` global con
   `[('company_id', 'in', company_ids)]` sobre los cinco modelos con empresa.

Además, los modelos con relaciones entre entidades usan
`_check_company_auto = True` y `check_company=True` para impedir cruces entre
empresas.

## Persistencia

| Volumen | Contenido |
| --- | --- |
| `pgdata` | Base de datos PostgreSQL. |
| `odoo_data` | Filestore de Odoo. |

`docker compose down` conserva los datos. `docker compose down -v` los elimina.

## Flujo de datos del dashboard

1. El usuario abre **Planillas → Dashboard**.
2. Odoo crea un registro temporal `pla.dashboard`.
3. `_compute_indicadores` lee `allowed_company_ids` del contexto.
4. Se cuentan trabajadores y contratos de esas empresas.
5. Cada tarjeta abre el listado correspondiente con un dominio de empresa.
