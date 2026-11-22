# Catálogos SUNAT cargados en el MVP

Los códigos se transcriben del archivo `planillas_tregistro_propuesta.sql`
entregado por el squad. No se han inventado códigos oficiales.

> **Estado de validación:** en esta entrega **ningún código ha sido contrastado
> oficialmente** contra la versión vigente del Anexo 2 de la Planilla Electrónica
> ni contra las tablas del PLE. Por eso todos los registros se cargan con
> `validado = False`. El campo solo debe marcarse cuando alguien haya hecho esa
> comprobación y la haya anotado en `nota_validacion`.

## Alcance: 10 catálogos de Planilla Electrónica y 3 del PLE

### Planilla Electrónica (T-Registro / PLAME)

| # | Tabla | Modelo | Códigos cargados | Estado |
| --- | --- | --- | --- | --- |
| 1 | Tabla 3 — Tipo de documento | `pla.tipo_documento` | `01`, `04`, `07`, `11`, `R6` | Transcrito del SQL. `R6` es código interno (ver nota 3). |
| 2 | Tabla 8 — Tipo de trabajador | `pla.tipo_trabajador` | `19`, `20`, `21`, `67` | Transcrito del SQL; sin validar. |
| 3 | Tabla 11 — Régimen pensionario | `pla.regimen_pensionario` | `02`, `21`, `23`, `24`, `25` | Transcrito del SQL; sin validar. |
| 4 | Tabla 12 — Tipo de contrato | `pla.tipo_contrato` | `01`, `02`, `03`, `04`, `09`, `14` | Transcrito del SQL; sin validar. |
| 5 | Tabla 13 — Periodicidad | `pla.periodicidad` | `1`, `2`, `3`, `4`, `5` | Transcrito del SQL; sin validar. |
| 6 | Tabla 16 — Tipo de pago | `pla.tipo_pago` | `1`, `2`, `3` | Transcrito del SQL; sin validar. |
| 7 | Tabla 17 — Motivo de baja | `pla.motivo_baja` | `01` … `09` | **Marcada `[VALIDAR]` por el squad.** |
| 8 | Tabla 21 — Tipo de suspensión | `pla.tipo_suspension` | `05`, `07`, `20`, `21`, `23`, `26` | **Marcada `[VALIDAR]` por el squad.** |
| 9 | Tabla 22 — Conceptos | `pla.concepto` | 15 conceptos base | Solo referencia; sin cálculo. Sin validar. |
| 10 | Tabla 32 — Régimen de salud | `pla.regimen_salud` | `00`, `01` | Transcrito del SQL; sin validar. |

### PLE (Programa de Libros Electrónicos)

| # | Tabla | Modelo | Observación |
| --- | --- | --- | --- |
| 1 | Tabla 2 — Tipo de documento | `pla.tipo_documento` (campo `cod_ple`) | **Compartido** con Planilla Tabla 3; no tiene modelo propio. |
| 2 | Tabla 3 — Entidad financiera | `pla.entidad_financiera` | Códigos `02`, `03`, `09`, `11`, `18`, `99`. `cod_tabla36` queda vacío. |
| 3 | Tabla 4 — Moneda | `res.currency` (nativo de Odoo) | Se activan `PEN` y `USD` con `data/currencies.xml`. |

## Catálogos compartidos y nativos de Odoo

| Catálogo | Origen | Dónde vive | Motivo |
| --- | --- | --- | --- |
| Tipo de documento | Planilla 3 + PLE 2 | `pla.tipo_documento` | Mismo concepto con dos codificaciones; se guarda una sola tabla con `code` y `cod_ple`. |
| Entidad financiera | PLE 3 | `pla.entidad_financiera` | Compartido con Tesorería/Contabilidad. |
| Moneda | PLE 4 | `res.currency` | Odoo ya trae ISO 4217; no se duplica. |
| Centro de costos | Acuerdo de tribu | `account.analytic.account` | Odoo ya lo trae con el módulo `account`. |

## Relación PLE Tabla 2 ↔ Planilla Tabla 3

Un mismo documento tiene un código de dos dígitos en T-Registro y uno de un
carácter en el PLE. El modelo guarda ambos en el mismo registro:

| Documento | `code` (Planilla T3) | `cod_ple` (PLE T2) | Longitud | Observación |
| --- | --- | --- | --- | --- |
| DNI | `01` | `1` | 8 fija, numérico | — |
| Carné de extranjería | `04` | `4` | 12 variable, alfanumérico | — |
| Pasaporte | `07` | `7` | 12 variable, alfanumérico | — |
| Partida de nacimiento | `11` | *(vacío)* | 15 variable, alfanumérico | El SQL no le asigna código PLE. |
| RUC | `R6` | `6` | 11 fija, numérico | Solo existe en el PLE; no es documento del trabajador. |

Reglas:

- `code` es único (restricción `code_uniq`).
- `cod_ple` es único cuando tiene valor (restricción `cod_ple_uniq`; PostgreSQL
  permite varios vacíos).
- Para reportes de planilla se usa `code`; para libros electrónicos, `cod_ple`.

## Estructura común (`pla.catalogo.mixin`)

Todos los catálogos propios incluyen:

- `code`: código SUNAT o código interno acordado. Es de solo lectura en la
  interfaz (acuerdo D-07) y único por catálogo.
- `name`: descripción.
- `active`: permite desactivar sin borrar, conservando el historial.
- `vigente_desde`, `vigente_hasta`: vigencia; la fecha de fin no puede ser
  anterior a la de inicio.
- `validado`: por defecto `False`; indica que el código fue contrastado con la
  norma vigente.
- `nota_validacion`: observación sobre el estado del código.

Los registros se muestran como `código - descripción` (por ejemplo,
`01 - DOCUMENTO NACIONAL DE IDENTIDAD (DNI)`) y se pueden buscar por código o
por descripción.

## Códigos pendientes de validación

Lista de trabajo para quien haga el contraste con el Anexo 2 vigente:

1. **Tabla 17 (motivo de baja):** `01` a `09`. Revisar si la versión vigente
   tiene más códigos que el MVP necesite y si las descripciones coinciden.
2. **Tabla 21 (tipo de suspensión):** `05`, `07`, `20`, `21`, `23`, `26`.
   Revisar la descripción y la clase (perfecta / imperfecta) de cada uno.
3. **Tabla 3, código `R6`:** no es un código de la Tabla 3; es un código interno
   que el squad usó para registrar el RUC y poder homologarlo con el PLE.
   Confirmar con el equipo si debe mantenerse o retirarse del catálogo de
   documentos del trabajador.
4. **Tabla 12, código `14`:** confirmar que corresponde al contrato
   administrativo de servicios (D. Leg. 1057).
5. **PLE Tabla 3, código `99`:** confirmar la descripción "Otros / efectivo" y el
   valor de `cod_tabla36` de cada banco.
6. **Tabla 22:** confirmar las afectaciones (EsSalud, ONP, AFP, 5.ª categoría)
   de los 15 conceptos antes de usarlas en cualquier cálculo futuro.
7. **Tablas 8, 11, 13, 16 y 32:** contrastar las descripciones con la versión
   vigente.

## Advertencias

1. **Tabla 17 y Tabla 21:** el squad las marcó `[VALIDAR]`. Antes de cualquier
   uso normativo oficial deben contrastarse con el Anexo 2 vigente de la
   Planilla Electrónica.
2. **Mismo dato, dos códigos:** el DNI es `1` en el PLE y `01` en T-Registro. Se
   mantiene una sola tabla con ambos códigos, tal como recomendó el squad.
3. **Entidad financiera `99`:** corresponde a "Otros / efectivo" según el SQL
   entregado. No se usa para pagos reales en este MVP.
4. **Conceptos:** la Tabla 22 se carga únicamente como referencia. No se calculan
   montos ni se generan asientos.
5. **Datos con `noupdate="1"`:** los catálogos no se sobrescriben al actualizar
   el módulo. Si se corrige un código, hay que hacerlo con una migración o desde
   la interfaz, no solo editando el XML.
