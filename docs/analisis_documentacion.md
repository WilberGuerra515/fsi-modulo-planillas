# Análisis de la documentación entregada

Este documento resume la revisión de los cuatro insumos ubicados originalmente en
`Downloads/FSI-Planilla/`. Las conclusiones sirven para delimitar el MVP y evitar
suposiciones sobre códigos normativos.

## 1. Fuentes revisadas

| Archivo | Tipo | Uso en el MVP |
| --- | --- | --- |
| `Acuerdos_Preliminares_Squad_Personal.pdf` | PDF, 1 página | Define tecnología base, alcance y dueño de los datos. |
| `Planificacion_Personal_Planillas (Acuerdos).docx` | DOCX | Registro de decisiones, catálogos, perfiles y backlog. |
| `planillas_tregistro_propuesta.sql` | SQL | Referencia de campos, relaciones y códigos de catálogos. **No se ejecuta tal cual.** |
| `Tribu_Planillas_Tablas_SUNAT.pdf` | PDF, 3 páginas | Contexto normativo, Tablas SUNAT y advertencias de validación. |

## 2. Decisiones que delimitan el MVP

- **Plataforma:** Odoo Community + PostgreSQL en Docker.
- **Versión seleccionada:** Odoo Community 18.0 y PostgreSQL 16. La documentación
  entregada dejó la versión "por acordar"; se elige 18.0 porque es una rama estable
  con imagen oficial publicada y mantenida al momento de este MVP. Las vistas se
  escriben con el tag `<list>` exigido por Odoo 18.
- **Alcance acordado (D-02):** CRUD de Trabajador, Contrato, Datos de pago,
  Suspensiones, Bajas y catálogos. El cálculo de planilla queda para una épica futura.
- **Propiedad del dato (D-09):** el squad Personal es el único dueño de los modelos
  `Trabajador` y `Contrato`. Otros módulos los consumirán en solo lectura.
- **Prefijo de modelos (D-06):** `pla.` para los modelos propios del squad.
- **Baja lógica (D-11):** archivar en lugar de borrar físicamente.
- **Genericidad (D-03):** nada de tasas o reglas fijas en el código; los valores
  normativos viven en catálogos con vigencia y estado.
- **Localización (D-14):** interfaz en español; moneda configurable por empresa.
- **Datos sensibles (D-10):** permisos por rol y campos salariales/bancarios restringidos.
- **Catálogos marcados `[VALIDAR]` (D-08):** Tabla 17 (motivo de baja) y Tabla 21
  (suspensión laboral) se cargan, pero se marcan como pendientes de validación.

## 3. Hallazgo importante sobre el archivo SQL

Aunque el archivo se llama `planillas_tregistro_propuesta.sql`, su cabecera indica:

> Motor: MySQL 8.0.19 o superior (versión MySQL del script PostgreSQL)

Además, contiene `DROP DATABASE IF EXISTS erp;`, `AUTO_INCREMENT`, `TINYINT`,
`DATETIME` y `REGEXP` con sintaxis MySQL. **No es un script PostgreSQL ejecutable
sin adaptación y, mucho menos, un esquema Odoo.**

Por ese motivo el MVP implementa los modelos mediante el ORM de Odoo. El SQL se usa
únicamente como referencia para:

- tipos y longitudes de campos;
- relaciones entre trabajador, período/contrato, condición laboral y suspensiones;
- códigos de catálogos propuestos por el squad;
- validaciones de formato (DNI de 8 dígitos, celular `9xxxxxxxx`, correo, CUSPP).

No se importan las tablas PLAME de cálculo (`pla_planilla`, `pla_planilla_trabajador`,
`pla_planilla_detalle`, `pla_acumulado_5ta`) porque están fuera del alcance del MVP.

## 4. Catálogos reconocidos

El documento exige 13 catálogos: 10 de la Planilla Electrónica y 3 del PLE.
Se evita duplicar conceptos ya resueltos por Odoo:

| # | Origen | Contenido | Implementación en el MVP |
| --- | --- | --- | --- |
| 1 | Planilla Tabla 3 | Tipo de documento | `pla.tipo_documento` (homologa PLE Tabla 2) |
| 2 | Planilla Tabla 8 | Tipo de trabajador | `pla.tipo_trabajador` |
| 3 | Planilla Tabla 11 | Régimen pensionario | `pla.regimen_pensionario` |
| 4 | Planilla Tabla 12 | Tipo de contrato | `pla.tipo_contrato` |
| 5 | Planilla Tabla 13 | Periodicidad | `pla.periodicidad` |
| 6 | Planilla Tabla 16 | Tipo de pago | `pla.tipo_pago` |
| 7 | Planilla Tabla 17 | Motivo de baja | `pla.motivo_baja` `[VALIDAR]` |
| 8 | Planilla Tabla 21 | Suspensión laboral | `pla.tipo_suspension` `[VALIDAR]` |
| 9 | Planilla Tabla 22 | Ingresos, tributos y descuentos | `pla.concepto` (solo catálogo, sin cálculo) |
| 10 | Planilla Tabla 32 | Régimen de salud | `pla.regimen_salud` |
| 11 | PLE Tabla 2 | Tipo de documento | Reutiliza `pla.tipo_documento` |
| 12 | PLE Tabla 3 | Entidad financiera | `pla.entidad_financiera` |
| 13 | PLE Tabla 4 | Moneda | Reutiliza `res.currency` de Odoo |

El centro de costos no se duplica: se reutiliza `account.analytic.account`
(definido en el módulo oficial `account` de Odoo Community).

## 5. Códigos tomados del archivo entregado

Los siguientes códigos se transcriben del SQL facilitado por el squad. No se
inventaron códigos nuevos. Los valores de las Tablas 17 y 21 se marcan como
**pendientes de validación** en la interfaz.

- Tipos de documento (T-Registro / PLE): `01/1`, `04/4`, `07/7`, `11/-`, `R6/6`.
- Tipos de trabajador: `19`, `20`, `21`, `67`.
- Regímenes pensionarios: `02`, `21`, `23`, `24`, `25`.
- Tipos de contrato: `01`, `02`, `03`, `04`, `09`, `14`.
- Periodicidad: `1` a `5`.
- Tipos de pago: `1`, `2`, `3`.
- Motivos de baja: `01` a `09` `[VALIDAR]`.
- Tipos de suspensión: `05`, `07`, `20`, `21`, `23`, `26` `[VALIDAR]`.
- Regímenes de salud: `00`, `01`.
- Entidades financieras PLE: `02`, `03`, `09`, `11`, `18`, `99`.
- Monedas: `PEN`, `USD` (ISO 4217, ya presentes en Odoo).

El detalle completo quedará documentado en `catalogos_sunat.md`, archivo
pendiente de incorporación.

## 6. Perfiles derivados de los acuerdos

| Perfil | Grupo Odoo | Alcance previsto |
| --- | --- | --- |
| Administrador del ERP | `planillas.group_planillas_admin` | Catálogos, usuarios, permisos y todos los datos. |
| Jefe de Personal | `planillas.group_planillas_jefe` | Todo lo del analista + datos de pago y catálogo de conceptos. |
| Analista de Planillas | `planillas.group_planillas_analista` | Trabajadores, contratos, suspensiones y bajas. |
| Usuario de Consulta | `planillas.group_planillas_consulta` | Solo lectura de datos no sensibles. |

## 7. Fuera de alcance confirmado

- Cálculo de remuneraciones netas, aportes, AFP/ONP/EsSalud y renta de quinta categoría.
- CTS, gratificaciones y asignaciones familiares calculadas.
- Generación oficial de PLAME / T-Registro / libros PLE.
- Asientos contables automáticos.
- Transferencias bancarias o integraciones de pago.
- Cálculo de parámetros y tramos (la Tabla 22 se carga solo como catálogo de referencia).

Estos puntos se documentan en [`roadmap.md`](roadmap.md).
