# Mejoras futuras (fuera del MVP)

## Estado del MVP

El alcance del MVP comprende dashboard, trabajadores, contratos, datos de pago,
suspensiones, bajas, catálogos, cuatro perfiles y reglas multiempresa, además de
los datos ficticios de demostración. Su integración y verificación en este
repositorio están pendientes de la incorporación de los archivos asignados a
los demás integrantes.

Las siguientes funcionalidades quedan documentadas deliberadamente fuera de la
primera versión funcional, según los acuerdos D-02 y el backlog PLA-018/PLA-019.

| Funcionalidad | Estado | Comentario |
| --- | --- | --- |
| Cálculo automático de remuneraciones netas | Pendiente | Requiere motores de cálculo parametrizables por empresa. |
| Aportes AFP / ONP / EsSalud | Pendiente | El SQL entregado tiene tasas de ejemplo marcadas `[VALIDAR]`; no se usarán sin validación. |
| Renta de quinta categoría | Pendiente | Requiere acumulados históricos y tramos vigentes. |
| CTS y gratificaciones | Pendiente | Requiere reglas por régimen laboral y empresa. |
| Asignación familiar | Pendiente | Requiere derechohabientes y parámetros vigentes. |
| Generación oficial de PLAME / T-Registro | Pendiente | Depende de formatos vigentes de SUNAT. |
| Libros electrónicos PLE | Pendiente | Fuera de alcance del squad. |
| Asientos contables automáticos | Pendiente | Requiere mapa de cuentas y conceptos validados. |
| Transferencias bancarias | Pendiente | No se implementan pagos reales. |
| Integraciones complejas con otros módulos | Pendiente | Se expone el modelo `pla.trabajador` como dato maestro para futura lectura. |
| Auditoría detallada de cambios (PLA-016) | Pendiente | Odoo registra auditoría básica; se requiere reporte dedicado. |
| Validación normativa de Tablas 17 y 21 | Pendiente | Bloqueante para uso oficial; no para el MVP académico. |

## Priorización propuesta (MoSCoW)

La siguiente clasificación es una **propuesta del Product Owner** y requiere la
aprobación del equipo antes de considerarse definitiva.

| Categoría | Funcionalidades |
| --- | --- |
| **Must Have** | Trabajadores, contratos, datos de pago, suspensiones, bajas, 13 catálogos SUNAT, dashboard, cuatro perfiles, reglas multiempresa y datos ficticios de demostración. |
| **Should Have** | Validación normativa de las Tablas 17 y 21, reporte de auditoría detallada y mejoras de usabilidad sobre el dashboard. |
| **Could Have** | Integraciones de solo lectura con otros módulos y exportaciones simples para análisis interno. |
| **Won't Have (ciclo actual)** | Cálculo de planillas, aportes, impuestos, CTS, gratificaciones, PLAME/T-Registro oficial, libros PLE, contabilización y pagos bancarios. |

La administración de GitHub Projects, Issues y Pull Requests corresponde al
Scrum Master, Wilber Guerra. Esta propuesta no modifica esos elementos.

## Criterio para incorporarlas

Toda nueva funcionalidad debe cumplir las reglas de genericidad del squad:

1. sin valores fijos en código;
2. catálogos y parámetros con vigencia;
3. separación de la capa normativa peruana del núcleo;
4. multiempresa por diseño;
5. campos sensibles protegidos por grupo y por regla de acceso.
