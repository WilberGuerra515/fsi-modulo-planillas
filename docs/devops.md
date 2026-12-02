# Integración continua (DevOps)

Cada push a `main`, cada Pull Request y cada ejecución manual (**Actions → CI →
Run workflow**) ejecutan el workflow `.github/workflows/ci.yml`.

## Jobs

| Job | Qué hace | Falla si |
| --- | --- | --- |
| Validación estática | Ejecuta `scripts/validar_estatico.py` con Python 3.12. | Hay errores de sintaxis, XML, ACL, reglas, manifest, dashboard o secretos. |
| Pruebas ORM | Construye la imagen del `Dockerfile`, levanta PostgreSQL 16 con `docker compose`, instala `planillas` en una base nueva y ejecuta `--test-tags /planillas`. | El log no contiene `0 failed, 0 error(s)`. |

El segundo job solo corre si el primero pasa. El log completo de Odoo queda como
artefacto `odoo-tests-log` en cada ejecución.

## Decisiones

- **Mismo entorno que en local:** el CI usa el mismo `docker-compose.yml` y el
  mismo `Dockerfile` que el equipo; no hay una configuración aparte que pueda
  desalinearse.
- **Credenciales efímeras:** el `.env` se genera desde `.env.example` con una
  contraseña por ejecución. La base se destruye al final (`down -v`). No se
  necesitan *secrets* del repositorio.
- **Verificación por log:** Odoo puede terminar con código 0 aunque una prueba
  falle, por eso el resultado se valida con `grep` sobre `odoo.tests.result`.
- **Ejecuciones canceladas:** un push nuevo a la misma rama cancela la ejecución
  anterior (`concurrency`).
- **Dependabot:** revisa una vez al mes las versiones de las GitHub Actions y de
  la imagen base `odoo:18.0`.
- **Sin binarios en git:** se quitaron del índice los `__pycache__/*.pyc` que se
  habían versionado; `.gitignore` ya los excluía.

## Reproducir el CI en local

```bash
cp .env.example .env        # y cambiar las contraseñas
docker compose build odoo
docker compose up -d --wait db
docker compose run --rm -T odoo -d fsi_ci -i planillas \
  --test-enable --test-tags /planillas --stop-after-init
docker compose down -v      # borra también la base de prueba
```

## Recomendación para el Scrum Master

Activar la protección de `main` (**Settings → Branches**): exigir PR y que pasen
los checks **Validación estática** y **Pruebas ORM (Odoo 18 + PostgreSQL 16)**
antes de fusionar. Solo un administrador del repositorio puede hacerlo.
