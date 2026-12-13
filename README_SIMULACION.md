# Simulación de Planillas con Asistencia y Activos Fijos

El complemento opcional `planillas_integracion` añade **Planillas → Integración ERP**.
La primera tarjeta permite a Planillas solicitar y almacenar asistencia mensual.
La segunda simula un cliente de Activos Fijos que consulta la API de Planillas.
Use una base de demostración: el panel y los logs muestran documentos y nombres.

## Arranque local (Bash, Docker Compose)

Desde la raíz, si aún no tiene `.env`, ejecute `cp .env.example .env`. Cambie las
contraseñas locales; `POSTGRES_PASSWORD` y `DB_PASSWORD` deben coincidir.
Estos comandos usan el nombre de base predeterminado; sustitúyalo si corresponde.

```bash
dc() { docker compose -f docker-compose.yml -f docker-compose.simulacion.yml "$@"; }
dc stop odoo
dc build odoo
dc up -d db simulador
dc run --rm -T odoo -d fsi_planilla -i planillas_integracion --stop-after-init
dc up -d odoo
dc logs -f simulador
```

Si falta Buildx y Compose no termina de construir, sustituya `dc build odoo`
por `DOCKER_BUILDKIT=0 docker build -t "$(basename "$PWD")-odoo" .` usando el
nombre de proyecto predeterminado. Para actualizar un complemento ya instalado,
use `-u planillas_integracion` en lugar de `-i`. `Ctrl+C` sale de los logs.

Abra http://localhost:8069. En una base nueva con demo, entre como administrador
(`admin` / `admin` en la inicialización estándar por CLI). En Ajustes → Usuarios,
asigne contraseña a `jefe_planillas` e inicie sesión con esa cuenta en **Empresa
Demo A (ficticia)**. También sirve un administrador de Planillas con esa empresa
activa. Sin demo, use un trabajador ficticio con DNI de ocho dígitos terminado en
impar y contrato vigente iniciado antes de enero de 2026.

## Demostración

Abra **Planillas → Integración ERP**. Use **Volver a Integración ERP** para
cambiar de tarjeta. Si usa los datos de `YourCompany` de la demostración local,
pruebe `99010001` (sin cese) y `99010020` (con cese). Los siguientes ejemplos
usan los datos estándar de Empresa Demo A.

### Activos Fijos → Planillas

Abra **Activos Fijos**, escriba `99999991` y pulse **Consultar en Planillas**.
También puede buscar por el ID devuelto. El cliente web de simulación consulta
`GET /planillas/simulacion/trabajador` con la sesión de Odoo. Lee directamente
el maestro y no requiere sincronización ni que esté encendido el contenedor
`simulador`. El detalle muestra la solicitud y la respuesta de solo lectura.

Para un cliente externo, use el mismo contrato con la clave de API de un usuario
Odoo autorizado (Jefe de Personal o administrador). Genere la clave en Preferencias
→ Seguridad de la cuenta → Claves API y sustituya el ID de empresa si corresponde:

```bash
read -rs -p 'Clave API de Odoo: ' ODOO_API_KEY
curl -i -H "Authorization: Bearer $ODOO_API_KEY" \
  'http://localhost:8069/api/v1/planillas/trabajador?empresa_id=2&numero_documento=99999991'
unset ODOO_API_KEY
```

Se exige `empresa_id` autorizado y un único criterio: `trabajador_id` o
`numero_documento` (opcionalmente `tipo_documento` PLE para desambiguar).
El resultado contiene solo los siete campos de `ple.trabajador`. La consulta
devuelve `area_id: null` cuando no hay centro asignado. Empresa sin permiso:
403; empleado no encontrado: 404; documento ambiguo: 409.

### Planillas → Control de Asistencia

1. **Preparar el mock si está vacío.** Abra Control de Asistencia → Pruebas
   complementarias, seleccione a Ana María Quispe
   Rojas (`99999991`) y pulse **Sincronizar maestro y cese**. Compruebe los dos
   HTTP 200 y `fecha_cese: null`. Tras editar el trabajador o su contrato, repita
   la acción: se actualiza la misma clave. El selector también incluye archivados.
2. **Cierre mensual.** Pulse **Solicitar y guardar** para `202601` (CER). Se muestran
   todas las filas de la empresa sincronizadas con días laborables en enero, y el
   total de horas extra. Busque por nombre o centro de costo y despliegue el nombre
   para ver días laborables, tiempo trabajado, permisos y descansos médicos.
   La búsqueda filtra la tabla; los indicadores resumen todo el periodo.
   Para Ana se esperan 18 días trabajados, una falta, dos
   días de vacaciones, 12 minutos de tardanza y 60 extra. Pruebe `202602` (ABI):
   HTTP 409, sin filas. Otros meses válidos: 404; formato inválido: 400. Son
   periodos de prueba por empresa; el resumen simula un turno L–V de 8 horas y
   excluye el 1 de enero. No genera importes ni modifica la planilla.
3. **Persistencia.** Cierre y vuelva a abrir el asistente. Elija **Ver guardados**
   para leer `pla.asistencia.periodo` desde PostgreSQL sin llamar al servicio.
   Cada importación valida el lote y actualiza o crea por empresa, periodo y
   trabajador. No elimina datos anteriores si el mock devuelve menos filas.
   Los periodos abiertos y respuestas inválidas no se guardan.

### Pruebas complementarias de bajas

En **Activos Fijos → Pruebas complementarias**, seleccione a Ana y pulse **Consultar
   bienes**. La tabla muestra el código patrimonial, la descripción y la situación
   de una laptop en uso (`A`). Un documento
   terminado en dígito par devuelve `[]` tras sincronizarlo; un custodio desconocido
   devuelve 404. La consulta es informativa. Cierre el asistente, vaya a **Planillas
   → Bajas → Nuevo**, elija a Ana, motivo y fecha de hoy y guarde. Vuelva al
   asistente y sincronice a Ana. Revise `fecha_cese` en ambos POST y el PATCH
   de Asistencia con `estado: I`. El cese no acredita la devolución del bien.
   Si anula la baja en Odoo, vuelva a sincronizar para limpiar la fecha.

Cada acción reemplaza el detalle del panel. Despliegue **Detalle técnico** para
ver la solicitud y respuesta JSON, o **Pruebas complementarias** para cambiar
la sede y el centro de respaldo. `dc logs simulador` conserva las
peticiones y respuestas de la sesión. Si un destino falla, revise su traza y
repita la sincronización. `dc restart simulador` vacía las réplicas; no revierte
las bajas ni los resúmenes almacenados en Odoo. `dc down` detiene el entorno sin eliminar sus volúmenes.

## Prueba de integración

En una base demo recién instalada, antes de registrar la baja manual, ejecute
en la misma terminal donde definió `dc`:

```bash
dc exec -T odoo odoo shell -c /etc/odoo/odoo.runtime.conf -d fsi_planilla --no-http < simulacion/probar_odoo.py
dc restart simulador
```

La prueba usa el usuario jefe, comprueba permisos y los tres flujos por HTTP,
y revierte la transacción de Odoo. El reinicio limpia el cese enviado al mock.
También puede consultar el mock tras una sincronización manual, sustituyendo
los identificadores por los que aparecen en el JSON del asistente:

```bash
curl -i 'http://127.0.0.1:8080/api/v1/asistencia/resumen?empresa_id=2&periodo=202601'
curl -i 'http://127.0.0.1:8080/api/v1/activos/custodio/1?empresa_id=2'
```

## Contratos y adaptaciones

Las bases `ASISTENCIA_URL` y `ACTIVOS_URL` se configuran en `.env` (ambas por
defecto `http://simulador:8080`). Aplique cambios con `dc up -d --force-recreate
odoo`. Las rutas se añaden a la base. El mock se publica solo en localhost.

| Método y ruta | Datos |
|---|---|
| POST `/api/trabajador` | Alta/actualización de `core.trabajador` |
| PATCH `/api/trabajador/cese` | `id`, `empresa_id`, `fecha_cese`, `estado` |
| GET `/api/v1/asistencia/resumen` | `empresa_id`, `periodo` → lista de `asistencia.v_resumen_periodo` |
| POST `/api/v1/activos/custodio` | Alta/actualización de `ple.trabajador`, incluido cese |
| GET `/api/v1/activos/custodio/{id}` | `empresa_id` → bienes asignados, proyección UML de `ple.activo_fijo` |

El UML no fija la ruta de escritura de custodios ni el formato del acuse:
se usa el POST indicado y se devuelve la réplica guardada. El POST completo
permite comunicar una baja incluso sin sincronización previa. El PATCH es
idempotente. Se usan los campos completos de los diccionarios de `context/`
cuando el diagrama solo enumera un subconjunto.

- `company_id` → `empresa_id`; `tipo_documento_id.cod_ple` → `tipo_documento`
  (p. ej. `01` → `1`). Sin equivalencia admitida se informa el error. Se conserva
  `num_documento` como texto. `name` ya combina apellidos y nombres.
- El ORM no guarda `fecha_ingreso`: se toma el primer inicio contractual. Sin
  contrato no se publica. `fecha_cese` procede solo de una baja registrada.
  Se envía `A` con contrato vigente, trabajador no archivado y sin baja; si no, `I`.
- Convenciones de prueba por falta de correspondencias externas: `id` de Odoo
  como `codigo` textual y como `trabajador_id` de custodio (en el PDF es una
  identidad local); centro analítico como `area_id`. Se prioriza el contrato de
  la baja, luego el vigente y finalmente el último. La sede no existe en Planillas
  y el centro es opcional; el asistente ofrece IDs ficticios `1` editables.
  Para otros sistemas se requieren claves compartidas o correspondencias equivalentes.
