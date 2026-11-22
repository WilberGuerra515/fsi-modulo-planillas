# Pruebas y evidencia

## Estado general

| Tipo de prueba | Estado | Evidencia |
| --- | --- | --- |
| Sintaxis Python, XML, CSV, coherencia de vistas y compatibilidad Odoo 18 | **Ejecutado** | `scripts/validar_estatico.py` |
| Pruebas ORM automatizadas del módulo | **Ejecutado: 22 pruebas, 0 fallos, 0 errores** | `docker compose run ... --test-enable` |
| Inicio de contenedores e instalación con datos demo | **Ejecutado** | `docker compose up -d --build` y `scripts/init-db.ps1` |
| Permisos, campos confidenciales y aislamiento por empresa | **Ejecutado por ORM** | `addons/planillas/tests/test_security.py` |
| Persistencia tras `docker compose down` + `up` | **Pendiente** (volumen `pgdata` ya configurado) | Comandos en la sección 5 |
| Revisión visual de los cuatro roles en el navegador | **Pendiente** | Usuarios demo de `docs/seguridad.md` |

Docker Desktop 4.99.0 se instaló en el entorno de trabajo y el motor Docker
respondió con la versión 29.9.3. El archivo `.env` local se generó con
contraseñas aleatorias y está ignorado por Git: nunca se versionó.

## 1. Validación estática (ejecutada)

Comando:

```powershell
python scripts/validar_estatico.py
```

Salida real:

```text
Python OK: 17 archivos compilados
Compatibilidad Odoo 18 OK: company_id, fechas y estados buscables
Manifest OK: 18.0.1.0.0
Archivos del manifest OK: 12
XML OK: 11 archivos, 154 records
ACL OK: 66 filas, 17 modelos
Grupos OK: 5 definidos
Record rules OK: 5 modelos
Dashboard OK: 6 campos, 5 acciones
Usuarios demo OK: 4 sin contraseñas
Pruebas ORM OK: 6 módulos
Secretos OK: .env.example usa placeholders

VALIDACIÓN ESTÁTICA OK
```

Qué comprueba el script:

- Compila todos los archivos Python del módulo y del propio script.
- Rechaza `check_company=True` en `company_id`, `fields.Date.max` y estados
  calculados sin `search`, tres problemas detectados durante la instalación
  real en Odoo 18.
- Lee el manifest con `ast.literal_eval` y verifica versión e `installable`.
- Confirma que existen todos los archivos declarados en `data`, `demo` y
  `assets`.
- Parsea los XML, detecta IDs duplicados y valida las reglas por empresa.
- Verifica ACLs, grupos referenciados y modelos existentes.
- Comprueba que los campos y botones de la vista dashboard existan en el
  modelo.
- Confirma que los cuatro usuarios demo no tengan contraseñas versionadas.
- Confirma que los seis módulos de pruebas estén importados.
- Verifica que `.env.example` use placeholders.

## 2. Pruebas ORM automatizadas (ejecutadas)

Ubicación: `addons/planillas/tests/`.

| Módulo | Casos cubiertos |
| --- | --- |
| `test_catalogos.py` | Código único, rango de vigencia y `name_get`. |
| `test_trabajador.py` | DNI, teléfono, correo, CUSPP y unicidad por empresa. |
| `test_contrato.py` | Plazo fijo, solapamientos, finalización y búsqueda de próximos a vencer. |
| `test_eventos.py` | Datos bancarios, CCI, solapamiento de suspensiones y baja que cierra contrato. |
| `test_security.py` | ACL por rol, campos confidenciales, aislamiento por empresa y `check_company`. |
| `test_dashboard.py` | Indicadores por empresa y dominios de las acciones rápidas. |

Comando ejecutado sobre la base ya instalada:

```powershell
docker compose run --rm odoo -d fsi_planilla -u planillas --test-enable --stop-after-init
```

Resultado:

```text
odoo.tests.stats: planillas: 34 tests 3.18s 3575 queries
odoo.tests.result: 0 failed, 0 error(s) of 22 tests when loading database 'fsi_planilla'
ODOO_EXIT=0
```

Los mensajes `duplicate key value violates unique constraint` que aparecen en
el log corresponden a los casos negativos de unicidad. Odoo los captura dentro
de las pruebas y el resumen final es `0 errores`. El código de salida del
proceso Odoo es `0`.

## 3. Arranque e instalación reales (ejecutados)

Comandos:

```powershell
docker compose up -d --build
.\scripts\init-db.ps1 -DBName fsi_planilla
docker compose ps
(Invoke-WebRequest -Uri http://localhost:8069/web/login -UseBasicParsing).StatusCode
```

Evidencia:

```text
NAME                IMAGE               STATUS                    PORTS
fsi-planilla-db     postgres:16-alpine  Up (healthy)              5432/tcp
fsi-planilla-odoo   fsi-planilla-odoo   Up                        0.0.0.0:8069->8069/tcp

HTTP 200
Base 'fsi_planilla' inicializada con el módulo planillas.
```

Consulta ORM de verificación:

```text
WORKERS 4 CONTRATOS 5 USUARIOS 4 REGLAS 5
```

`WORKERS 4` son los trabajadores activos; el quinto registro demo está
archivado y se cuenta con `active_test=False`.

### Incidencias corregidas durante la instalación real

- `company_id` llevaba `check_company=True`; Odoo 18 intentaba resolver un
  dominio sobre `res.company.company_id` y abortaba la carga. Se quitó solo en
  el campo `company_id`, manteniéndolo en las relaciones multiempresa.
- `fields.Date.max` no existe en Odoo 18. Se reemplazó por `date.max` en la
  validación de solapamientos de contratos.
- El `estado` calculado de `pla.suspension` no era buscable y las filas de
  búsqueda fallaban. Se agregó `search="_search_estado"`.
- El contrato demo de plazo fijo `contrato_demo_003` no tenía `fecha_fin`. Se
  completó para que la demo cargue sin errores.
- Los iconos Font Awesome del dashboard necesitaban `title`. Se agregó a los
  cinco spans.
- Tres pruebas esperaban excepciones distintas a las reales de Odoo 18:
  `UserError` para `check_company` y `UniqueViolation` para restricciones SQL
  duplicadas.

## 4. Checklist manual

### Arranque y conexión

- [x] `docker compose up -d --build` termina sin errores.
- [x] `docker compose ps` muestra `db` healthy y `odoo` up.
- [x] `docker compose logs` no muestra errores de conexión a PostgreSQL.
- [x] `http://localhost:8069` responde con HTTP 200.

### Instalación

- [x] Crear base `fsi_planilla` con datos de demostración.
- [x] Instalar **Planillas FSI** desde línea de comandos con `-i planillas`.
- [x] El manifest cargó vistas, acciones y menús de Dashboard, Trabajadores,
      Contratos, Datos de pago, Suspensiones, Bajas y Catálogos.
- [ ] Confirmar visualmente cada entrada del menú **Planillas** en el navegador.

### CRUD y validaciones

- [x] Validaciones de documento, contacto, CUSPP y unicidad cubiertas por ORM.
- [x] Plazo fijo, solapamientos, finalización y búsqueda de contratos cubiertos
      por ORM.
- [x] Datos bancarios, CCI, suspensiones y baja cubiertos por ORM.
- [ ] Repetir creación, edición, archivado y reactivación desde la UI.

### Roles

- [x] ACL por rol, remuneración oculta para consulta y cuenta bancaria oculta
      para analista verificados por ORM.
- [x] Aislamiento por empresa verificado por ORM.
- [ ] Asignar contraseñas manualmente a `admin_planillas`, `jefe_planillas`,
      `analista_planillas` y `consulta_planillas`.

### Multiempresa y persistencia

- [x] Con `jefe_planillas` (Demo A) no aparecen trabajadores de Demo B en ORM.
- [x] Con `consulta_planillas` (Demo B) solo aparecen datos de Demo B en ORM.
- [x] El dashboard calcula indicadores por empresa y aplica dominios por
      empresa en sus acciones rápidas.
- [ ] `docker compose down` + `docker compose up -d` conserva los datos.
- [ ] `docker compose down -v` borra los volúmenes (no ejecutar salvo prueba destructiva).

## 5. Prueba de persistencia pendiente

Cuando se quiera verificar la persistencia sin borrar datos:

```powershell
docker compose down
docker compose up -d
docker compose exec -T db psql -U fsi_user -d fsi_planilla -c "select count(*) from pla_trabajador;"
```

El valor esperado es `5`. Solo después de comprobarlo se podría ejecutar
`docker compose down -v` como prueba destructiva.

## 6. Commit de evidencia

La corrección real de instalación y pruebas está disponible en `main`:

```text
24df4c8 fix: corregir instalacion real de Odoo 18 y pruebas ORM
e16aa3f docs: finalizar README, arquitectura y estado del MVP
```

Repositorio: <https://github.com/WilberGuerra515/fsi-modulo-planillas>
