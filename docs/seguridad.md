# Seguridad y multiempresa

## Perfiles

Los cuatro perfiles se definieron en los acuerdos preliminares y se
implementan como grupos de Odoo:

| Grupo | Alcance |
| --- | --- |
| `planillas.group_planillas_consulta` | Solo lectura de trabajadores, contratos, suspensiones y bajas. |
| `planillas.group_planillas_analista` | Alta, edición y archivado de personal; gestiona contratos, suspensiones y bajas. Ve la remuneración básica. |
| `planillas.group_planillas_jefe` | Lo anterior y acceso a **Datos de pago**, incluidos campos bancarios. |
| `planillas.group_planillas_admin` | Catálogos, usuarios, permisos y todos los datos del módulo. |

La jerarquía es `admin → jefe → analista → consulta`, por lo que un perfil
superior hereda los permisos de los inferiores. El grupo nativo
`base.group_system` (administrador de Odoo) hereda el perfil de administrador
del módulo.

## Campos confidenciales

| Dato | Protección |
| --- | --- |
| `pla.contrato.remuneracion_basica` | Visible solo desde analista en adelante (`groups="planillas.group_planillas_analista"`). La pestaña completa está restringida. |
| `pla.datos_pago.entidad_financiera_id`, `numero_cuenta`, `cci` | Visibles solo para jefe y administrador. El menú **Datos de pago** también está restringido a jefe. |
| Contraseñas de usuarios demo | No se versionan. Se asignan manualmente desde la interfaz de Odoo. |

## Reglas por empresa

Se definen reglas `ir.rule` globales sobre los cinco modelos con
`company_id`: trabajadores, contratos, datos de pago, suspensiones y bajas.

```python
[('company_id', 'in', company_ids)]
```

`company_ids` contiene las empresas seleccionadas por el usuario en el widget
multiempresa de Odoo 18. Por tanto, un usuario no puede leer ni modificar
registros de una empresa que no tenga activa, aunque conozca su ID.

Además, los modelos usan `_check_company_auto = True` y relaciones con
`check_company=True` para impedir vínculos entre registros de empresas
distintas (por ejemplo, un contrato de la empresa A con un trabajador de la B).

## Usuarios de demostración

| Login | Perfil | Empresa asignada |
| --- | --- | --- |
| `admin_planillas` | Administrador del ERP | Empresa Demo A y Demo B |
| `jefe_planillas` | Jefe de Personal | Empresa Demo A |
| `analista_planillas` | Analista de Planillas | Empresa Demo A |
| `consulta_planillas` | Usuario de Consulta | Empresa Demo B |

El usuario de consulta permite comprobar el aislamiento: solo debe ver los
datos de la Empresa Demo B, mientras que jefe y analista solo ven la Demo A.
