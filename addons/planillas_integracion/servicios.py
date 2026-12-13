import os

import requests


def replicas(trabajador, establecimiento, centro_respaldo):
    """Adapta pla.trabajador a core.trabajador y ple.trabajador."""
    contratos = trabajador.contrato_ids.sorted("fecha_inicio")
    if not contratos:
        raise ValueError("Registre un contrato para determinar la fecha de ingreso.")
    baja = trabajador.baja_ids.filtered(lambda b: b.state == "registrada")
    vigente = contratos.filtered("es_vigente")
    contrato = baja.contrato_id or vigente or contratos[-1]
    centro = contrato.centro_costo_id.id or centro_respaldo
    if establecimiento <= 0 or centro <= 0:
        raise ValueError("Indique los identificadores de establecimiento y centro de costo.")
    tipo = trabajador.tipo_documento_id.cod_ple
    if tipo not in ("0", "1", "4", "6", "7", "A"):
        raise ValueError("El documento no tiene equivalencia SUNAT admitida por Asistencia.")
    ingreso = contratos[0].fecha_inicio
    if baja and baja.fecha_baja < ingreso:
        raise ValueError("La baja es anterior al ingreso.")
    comun = {
        "empresa_id": trabajador.company_id.id,
        "tipo_documento": tipo,
        "numero_documento": trabajador.num_documento,
        "fecha_cese": baja.fecha_baja.isoformat() if baja else None,
    }
    asistencia = dict(
        comun, id=trabajador.id, codigo=str(trabajador.id),
        apellidos_nombres=trabajador.name, fecha_ingreso=ingreso.isoformat(),
        establecimiento_id=establecimiento, centro_costo_id=centro,
        estado="A" if trabajador.active and vigente and not baja else "I",
    )
    custodio = dict(comun, trabajador_id=trabajador.id, nombre=trabajador.name, area_id=centro)
    return asistencia, custodio


def consultar(modulo, metodo, ruta, datos):
    base = os.getenv(f"{modulo}_URL", "").rstrip("/")
    traza = {"modulo": modulo, "metodo": metodo, "ruta": ruta, "envio": datos}
    if not base:
        return dict(traza, error=f"Configure {modulo}_URL.")
    opciones = {"params": datos} if metodo == "GET" else {"json": datos}
    try:
        respuesta = requests.request(
            metodo, base + ruta, timeout=5, allow_redirects=False, **opciones
        )
        traza["http"] = respuesta.status_code
        traza["respuesta"] = respuesta.json()
        if not 200 <= respuesta.status_code < 300:
            traza["error"] = "Solicitud rechazada"
    except requests.exceptions.RequestException as exc:
        traza["error"] = f"Error HTTP o JSON: {type(exc).__name__}"
    return traza
