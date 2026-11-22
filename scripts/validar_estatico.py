"""Validación estática del módulo planillas sin requerir Odoo ni PostgreSQL."""

from __future__ import annotations

import ast
import csv
import pathlib
import py_compile
import re
import sys
from xml.etree import ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
MOD = ROOT / "addons" / "planillas"
ERRORS: list[str] = []


def falla(mensaje: str) -> None:
    ERRORS.append(mensaje)


def xml_records(path: pathlib.Path) -> list[ET.Element]:
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        falla(f"XML malformado {path.relative_to(ROOT)}: {exc}")
        return []
    return [node for node in root.iter("record")]


# ---------------------------------------------------------------- Python
archivos_py = sorted(MOD.rglob("*.py"))
for archivo in archivos_py:
    try:
        py_compile.compile(str(archivo), doraise=True)
    except py_compile.PyCompileError as exc:
        falla(f"Error de sintaxis en {archivo.relative_to(ROOT)}: {exc}")
print(f"Python OK: {len(archivos_py)} archivos compilados")

fuentes_py = {archivo: archivo.read_text(encoding="utf-8") for archivo in archivos_py}

# ------------------------------------------------- Compatibilidad Odoo 18
for archivo, contenido in fuentes_py.items():
    for coincidencia in re.finditer(
        r"\bcompany_id\s*=\s*fields\.Many2one\((.*?)\)", contenido, re.S
    ):
        if "check_company=True" in coincidencia.group(1):
            falla(
                "company_id no debe llevar check_company=True: "
                f"{archivo.relative_to(ROOT)}"
            )
    if "fields.Date.max" in contenido:
        falla(f"fields.Date.max no existe en Odoo 18: {archivo.relative_to(ROOT)}")

fuente_eventos = fuentes_py[MOD / "models" / "eventos.py"]
if 'search="_search_estado"' not in fuente_eventos:
    falla("El estado de suspensiones debe ser buscable en Odoo 18")
print("Compatibilidad Odoo 18 OK: company_id, fechas y estados buscables")

# ---------------------------------------------------------------- Manifest
manifest_path = MOD / "__manifest__.py"
try:
    manifest = ast.literal_eval(manifest_path.read_text(encoding="utf-8"))
except (SyntaxError, ValueError) as exc:
    falla(f"Manifest inválido: {exc}")
    manifest = {}
if not str(manifest.get("version", "")).startswith("18.0."):
    falla(f"Versión de manifest inesperada: {manifest.get('version')}")
if not manifest.get("installable"):
    falla("El módulo no es instalable")
print(f"Manifest OK: {manifest.get('version')}")

# ---------------------------------------------------------------- Archivos declarados
declarados = list(manifest.get("data", [])) + list(manifest.get("demo", []))
for rel in declarados:
    if not (MOD / rel).exists():
        falla(f"Falta archivo declarado en el manifest: {rel}")
for rel in manifest.get("assets", {}).get("web.assets_backend", []):
    nombre = rel.split("/", 1)[1] if rel.startswith("planillas/") else rel
    if not (MOD / nombre).exists():
        falla(f"Falta asset declarado: {rel}")
print(f"Archivos del manifest OK: {len(declarados)}")

# ---------------------------------------------------------------- XML e IDs
archivos_xml = sorted(MOD.rglob("*.xml"))
vistos: dict[str, str] = {}
total_records = 0
for archivo in archivos_xml:
    for record in xml_records(archivo):
        total_records += 1
        rid = record.get("id")
        if not rid:
            continue
        origen = str(archivo.relative_to(ROOT))
        if rid in vistos:
            falla(f"ID duplicado '{rid}': {vistos[rid]} y {origen}")
        vistos[rid] = origen
print(f"XML OK: {len(archivos_xml)} archivos, {total_records} records")

# ---------------------------------------------------------------- Modelos y ACL
modelos = set()
for contenido in fuentes_py.values():
    modelos.update(re.findall(r"^\s*_name\s*=\s*[\"']([^\"']+)[\"']", contenido, re.M))
refs_modelo = {"model_" + nombre.replace(".", "_") for nombre in modelos}

acl_path = MOD / "security" / "ir.model.access.csv"
with acl_path.open(newline="", encoding="utf-8") as handle:
    acl_rows = list(csv.DictReader(handle))
acl_ids = [fila["id"] for fila in acl_rows]
if len(acl_ids) != len(set(acl_ids)):
    falla("IDs duplicados en ir.model.access.csv")
acl_model_refs = {fila["model_id:id"] for fila in acl_rows}
for ref in acl_model_refs - refs_modelo:
    falla(f"ACL referencia un modelo inexistente: {ref}")
modelos_sin_acl = {
    ref
    for ref in refs_modelo
    if ref.startswith("model_pla_") and not ref.endswith("_mixin")
} - acl_model_refs
for ref in modelos_sin_acl:
    falla(f"Modelo del módulo sin ACL: {ref}")
print(f"ACL OK: {len(acl_rows)} filas, {len(acl_model_refs)} modelos")

grupos_xml = MOD / "security" / "planillas_groups.xml"
grupos_definidos = {n.get("id") for n in xml_records(grupos_xml) if n.get("model") == "res.groups"}
grupos_usados = {
    fila["group_id:id"].split(".")[-1]
    for fila in acl_rows
    if fila["group_id:id"].startswith("planillas.")
}
for grupo in grupos_usados - grupos_definidos:
    falla(f"ACL referencia un grupo inexistente: {grupo}")
print(f"Grupos OK: {len(grupos_definidos)} definidos")

# ---------------------------------------------------------------- Reglas multiempresa
rules_path = MOD / "security" / "record_rules.xml"
reglas = xml_records(rules_path)
refs_regla = set()
for regla in reglas:
    campo_modelo = regla.find("field[@name='model_id']")
    campo_domain = regla.find("field[@name='domain_force']")
    if campo_modelo is not None:
        refs_regla.add(campo_modelo.get("ref"))
    if campo_domain is None or "company_ids" not in (campo_domain.text or ""):
        falla(f"Regla sin company_ids: {regla.get('id')}")
reglas_esperadas = {
    "model_pla_trabajador",
    "model_pla_contrato",
    "model_pla_datos_pago",
    "model_pla_suspension",
    "model_pla_baja",
}
if refs_regla != reglas_esperadas:
    falla(f"Reglas por empresa incorrectas: {sorted(refs_regla)}")
for ref in refs_regla - refs_modelo:
    falla(f"Regla referencia un modelo inexistente: {ref}")
print(f"Record rules OK: {len(refs_regla)} modelos")

# ---------------------------------------------------------------- Dashboard
vista_dashboard = MOD / "views" / "dashboard_views.xml"
records_dashboard = xml_records(vista_dashboard)
form_record = next((n for n in records_dashboard if n.get("id") == "view_dashboard_form"), None)
if form_record is None:
    falla("No existe la vista view_dashboard_form")
else:
    arch = next((n for n in form_record.iter("field") if n.get("name") == "arch"), None)
    if arch is None:
        falla("La vista de dashboard no tiene arch")
    else:
        campos_vista = {
            n.get("name") for n in arch.iter("field") if n is not arch and n.get("name")
        }
        botones_vista = {n.get("name") for n in arch.iter("button") if n.get("name")}
        fuente = fuentes_py[MOD / "models" / "dashboard.py"]
        campos_modelo = {
            linea.split("=")[0].strip()
            for linea in fuente.splitlines()
            if "= fields." in linea
        }
        metodos_modelo = {
            linea.strip().split("(")[0].replace("def ", "")
            for linea in fuente.splitlines()
            if linea.strip().startswith("def ")
        }
        for campo in campos_vista - campos_modelo:
            falla(f"Campo de vista sin modelo: {campo}")
        for boton in botones_vista - metodos_modelo:
            falla(f"Boton de vista sin método: {boton}")
        print(f"Dashboard OK: {len(campos_vista)} campos, {len(botones_vista)} acciones")

# ---------------------------------------------------------------- Usuarios demo
usuarios_archivo = MOD / "demo" / "usuarios_demo.xml"
usuarios = [
    n for n in xml_records(usuarios_archivo) if n.get("model") == "res.users"
]
if len(usuarios) != 4:
    falla(f"Se esperaban 4 usuarios demo, hay {len(usuarios)}")
for usuario in usuarios:
    if usuario.find("field[@name='password']") is not None:
        falla(f"Contraseña versionada en usuario demo: {usuario.get('id')}")
    if usuario.find("field[@name='login']") is None:
        falla(f"Usuario demo sin login: {usuario.get('id')}")
print(f"Usuarios demo OK: {len(usuarios)} sin contraseñas")

# ---------------------------------------------------------------- Pruebas ORM
test_files = sorted((MOD / "tests").glob("test_*.py"))
init_tests = fuentes_py[MOD / "tests" / "__init__.py"]
for archivo in test_files:
    if archivo.stem not in init_tests:
        falla(f"Prueba no importada en tests/__init__.py: {archivo.stem}")
if len(test_files) < 6:
    falla(f"Pocas pruebas ORM: {len(test_files)}")
print(f"Pruebas ORM OK: {len(test_files)} módulos")

# ---------------------------------------------------------------- Secretos
env_example = ROOT / ".env.example"
if env_example.exists() and "cambiar_password_local" not in env_example.read_text(encoding="utf-8"):
    falla(".env.example no usa placeholders")
print("Secretos OK: .env.example usa placeholders")

# ---------------------------------------------------------------- Resultado
if ERRORS:
    print("\nERRORES:")
    for error in ERRORS:
        print(f" - {error}")
    sys.exit(1)
print("\nVALIDACIÓN ESTÁTICA OK")
