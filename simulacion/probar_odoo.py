"""Ejecutar mediante odoo shell en una base demo y con el mock local."""
import json
import os

from odoo.exceptions import AccessError


def probar(env):
    for modulo in ("ASISTENCIA", "ACTIVOS"):
        if os.environ.get(modulo + "_URL") != "http://simulador:8080":
            raise RuntimeError("Esta prueba requiere los mocks locales.")
    jefe = env.ref("planillas.user_jefe_planillas")
    ana = env.ref("planillas.worker_demo_001").with_user(jefe)
    modelo = env["pla.integracion"].with_user(jefe)
    try:
        modelo.with_user(env.ref("planillas.user_consulta_planillas")).create({})
    except AccessError:
        pass
    else:
        raise AssertionError("Perfil de consulta con acceso al asistente")

    asistente = modelo.create({"trabajador_id": ana.id})
    asistente.action_sincronizar()
    alta, replica = json.loads(asistente.detalle)
    assert alta["http"] == replica["http"] == 200, asistente.detalle
    assert alta["respuesta"]["tipo_documento"] == "1"
    assert alta["respuesta"]["estado"] == "A"
    assert replica["respuesta"]["fecha_cese"] is None
    asistente.action_resumen()
    filas = json.loads(asistente.detalle)[0]["respuesta"]
    assert any(f["trabajador_id"] == ana.id and f["min_extra"] == 60 for f in filas)
    asistente.action_resumen()
    guardados = modelo.create({"periodo": "202601"})
    guardados.action_guardados()
    assert not guardados.detalle
    assert sum(f["trabajador_id"] == ana.id for f in guardados.panel["filas"]) == 1
    resumen = env["pla.asistencia.periodo"].with_user(jefe)
    otra_empresa = resumen.with_user(env.ref("planillas.user_admin_planillas")).with_context(
        allowed_company_ids=[env.ref("planillas.company_demo_b").id],
    )
    assert not otra_empresa.search_count([("company_id", "=", ana.company_id.id)])
    asistente.periodo = "202602"
    asistente.action_resumen()
    assert json.loads(asistente.detalle)[0]["http"] == 409
    assert not resumen._leer("202602")
    asistente.action_activos()
    assert json.loads(asistente.detalle)[0]["respuesta"][0]["custodio_id"] == ana.id
    baja = env["pla.baja"].with_user(jefe).create({
        "trabajador_id": ana.id, "motivo_baja_id": env.ref("planillas.baja_01").id,
    })
    assert baja.contrato_id.finalizado
    asistente.action_sincronizar()
    maestro, custodio, cese = json.loads(asistente.detalle)
    assert cese["metodo"] == "PATCH" and cese["respuesta"]["estado"] == "I"
    for traza in (maestro, custodio, cese):
        assert traza["respuesta"]["fecha_cese"] == baja.fecha_baja.isoformat()
    print("OK: permisos, alta, resumen cerrado/abierto, custodia y baja")


try:
    probar(env)
finally:
    env.cr.rollback()
