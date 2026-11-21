# Instalación local (Windows con Docker Desktop)

## Requisitos previos

- Windows 10/11 con Docker Desktop y backend WSL2 habilitado.
- Git for Windows.
- Puertos libres: `8069` (Odoo).
- Opcional: Python 3 para ejecutar las validaciones estáticas del repositorio.

No es necesario instalar PostgreSQL ni Odoo directamente en Windows: ambos
ejecutan en contenedores.

## 1. Clonar el repositorio

```powershell
git clone https://github.com/WilberGuerra515/fsi-modulo-planillas.git
cd fsi-modulo-planillas
```

Si ya se tiene la carpeta, simplemente ubicarse en ella.

## 2. Crear el archivo de entorno

```powershell
Copy-Item .env.example .env
notepad .env
```

Reemplazar **todos** los valores `cambiar_password_local` por contraseñas locales
de su máquina. El archivo `.env` está ignorado por Git y nunca debe subirse.

Variables principales:

| Variable | Uso |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Base de datos del contenedor PostgreSQL. |
| `DB_NAME`, `DB_HOST`, `DB_USER`, `DB_PASSWORD` | Conexión de Odoo a PostgreSQL. |
| `ODOO_ADMIN_PASSWORD` | Contraseña maestra de Odoo (administración de bases). Opcional. |
| `ODOO_PORT` | Puerto publicado de Odoo. Por defecto `8069`. |

## 3. Construir y levantar los contenedores

```powershell
docker compose up -d --build
```

Comprobar el estado:

```powershell
docker compose ps
docker compose logs -f odoo
```

El servicio `db` tiene un healthcheck; Odoo espera a que PostgreSQL esté listo.

## 4. Crear la base e instalar el módulo

### Opción recomendada: script

```powershell
.\scripts\init-db.ps1 -DBName fsi_planilla
```

El script crea la base si no existe e instala el módulo `planillas` con datos
de demostración.

### Opción manual desde el navegador

1. Abrir <http://localhost:8069>.
2. Crear una base de datos:
   - Nombre: `fsi_planilla`.
   - **Activar "Cargar datos de demostración"**.
   - Contraseña del usuario administrador: elegir una local (no versionar).
3. Ingresar a **Aplicaciones**.
4. Actualizar la lista de aplicaciones.
5. Buscar **Planillas FSI** e instalarla.

También se puede instalar/actualizar por línea de comandos:

```powershell
docker compose run --rm odoo -d fsi_planilla -i planillas --stop-after-init
docker compose run --rm odoo -d fsi_planilla -u planillas --stop-after-init
```

## 5. Usuarios de demostración

El módulo crea cuatro usuarios de demostración. **No se versionan contraseñas**:
después de instalar, use el usuario administrador para asignar una contraseña a
cada uno desde *Configuración → Usuarios → Acción → Cambiar contraseña*.

| Login | Perfil | Empresa(s) |
| --- | --- | --- |
| `admin_planillas` | Administrador del ERP | Demo A y Demo B |
| `jefe_planillas` | Jefe de Personal | Demo A |
| `analista_planillas` | Analista de Planillas | Demo A |
| `consulta_planillas` | Usuario de Consulta | Demo B |

El usuario administrador de Odoo obtiene el perfil de administrador del módulo
por pertenecer a `base.group_system`. Las reglas por empresa se describen en
`docs/seguridad.md`: el usuario de consulta solo ve la Empresa Demo B, mientras
que jefe y analista solo ven la Demo A.

## 6. Persistencia y ciclo de vida

Los datos se guardan en volúmenes named de Docker:

- `pgdata`: base de datos PostgreSQL.
- `odoo_data`: filestore de Odoo.

Por eso la información sobrevive a:

```powershell
docker compose down
docker compose up -d
```

Solo se pierde si se ejecuta `docker compose down -v` (elimina volúmenes).

## 7. Comandos útiles

```powershell
# Ver logs
docker compose logs -f odoo

# Reiniciar Odoo tras cambiar código
docker compose restart odoo

# Detener sin borrar datos
docker compose down

# Detener y borrar volúmenes (DESTRUCTIVO)
docker compose down -v

# Acceder a PostgreSQL
docker compose exec db psql -U fsi_user -d fsi_planilla
```

## 8. Solución de problemas

| Síntoma | Acción |
| --- | --- |
| Odoo no encuentra el módulo | Verificar que `addons/planillas/__manifest__.py` exista y reiniciar el contenedor. |
| Error de conexión a PostgreSQL | Revisar que `DB_PASSWORD` y `POSTGRES_PASSWORD` sean idénticos y que `db` estéhealthy. |
| No aparecen datos de prueba | Crear la base con demo data o reinstalar el módulo con datos de demostración. |
| Cambios en XML no visibles | Actualizar el módulo (`-u planillas`) y limpiar caché del navegador. |
| Error de permisos al montar addons | En Docker Desktop, compartir la unidad donde está el proyecto en *Settings → Resources → File sharing*. |
