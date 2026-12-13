"""Réplicas en memoria para una demostración local con datos ficticios."""
import json
import re
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlsplit


TRABAJADORES = {}
CUSTODIOS = {}
BIENES = {}
MAESTRO = "/api/trabajador"
CUSTODIO = "/api/v1/activos/custodio"
RESUMEN = "/api/v1/asistencia/resumen"
COMUN = {"empresa_id", "tipo_documento", "numero_documento", "fecha_cese"}
CAMPOS_ASISTENCIA = COMUN | {
    "id", "codigo", "apellidos_nombres", "fecha_ingreso",
    "establecimiento_id", "centro_costo_id", "estado",
}
CAMPOS_ACTIVOS = COMUN | {"trabajador_id", "nombre", "area_id"}


def exigir(condicion, mensaje):
    if not condicion:
        raise ValueError(mensaje)


def positivo(valor):
    return type(valor) is int and valor > 0


def texto(valor, limite):
    return isinstance(valor, str) and valor.strip() and len(valor) <= limite


def fecha(valor):
    dia = date.fromisoformat(valor)
    exigir(dia.isoformat() == valor, "Se espera AAAA-MM-DD")
    return dia


def sincronizar(datos, asistencia):
    campos = CAMPOS_ASISTENCIA if asistencia else CAMPOS_ACTIVOS
    exigir(isinstance(datos, dict) and datos.keys() == campos, "Campos de réplica incorrectos")
    tabla = TRABAJADORES if asistencia else CUSTODIOS
    identificador = datos["id" if asistencia else "trabajador_id"]
    empresa = datos["empresa_id"]
    exigir(positivo(identificador) and positivo(empresa), "Identificadores inválidos")
    tipo, numero = datos["tipo_documento"], datos["numero_documento"]
    exigir(tipo in ("0", "1", "4", "6", "7", "A") and texto(numero, 15), "Documento inválido")
    if tipo in ("1", "6"):
        patron = r"[0-9]{8}" if tipo == "1" else r"[0-9]{11}"
        exigir(re.fullmatch(patron, numero), "DNI o RUC inválido")
    cese = fecha(datos["fecha_cese"]) if datos["fecha_cese"] is not None else None
    if asistencia:
        ingreso = fecha(datos["fecha_ingreso"])
        exigir(not cese or cese >= ingreso, "Cese anterior al ingreso")
        exigir(datos["estado"] in ("A", "I", "*"), "Estado inválido")
        exigir(texto(datos["codigo"], 11) and texto(datos["apellidos_nombres"], 100),
               "Código o nombre inválido")
        exigir(positivo(datos["establecimiento_id"]) and positivo(datos["centro_costo_id"]),
               "Sede y centro obligatorios")
    else:
        exigir(texto(datos["nombre"], 200), "Nombre inválido")
        exigir(datos["area_id"] is None or positivo(datos["area_id"]), "Área inválida")
    for clave, otro in tabla.items():
        if clave == identificador:
            if otro["empresa_id"] != empresa:
                return 409, {"error": "Identificador de otra empresa"}
        elif otro["empresa_id"] == empresa:
            if (otro["tipo_documento"], otro["numero_documento"]) == (tipo, numero):
                return 409, {"error": "Documento duplicado"}
            if asistencia and otro["codigo"] == datos["codigo"]:
                return 409, {"error": "Código duplicado"}
    if not asistencia and identificador not in tabla and numero[-1] in "13579":
        BIENES[identificador] = [{
            "activo_fijo_id": identificador,
            "codigo_patrimonial": f"EQ-{identificador:06d}",
            "descripcion": "Laptop de oficina", "custodio_id": identificador, "situacion": "A",
        }]
    tabla[identificador] = datos
    return 200, datos


def resumen(empresa, periodo):
    exigir(re.fullmatch(r"[0-9]{4}(0[1-9]|1[0-2])", periodo), "Periodo AAAAMM inválido")
    if periodo == "202602":
        return 409, {"estado": "ABI", "error": "Periodo abierto"}
    if periodo != "202601":
        return 404, {"error": "Periodo no configurado"}
    filas = []
    for t in TRABAJADORES.values():
        if t["empresa_id"] != empresa:
            continue
        # Turno ficticio L-V, salvo el feriado del 1 de enero.
        dias = sum(
            dia.weekday() < 5 and t["fecha_ingreso"] <= dia.isoformat()
            <= (t["fecha_cese"] or "2026-01-31")
            for dia in (date(2026, 1, d) for d in range(2, 32))
        )
        if not dias:
            continue
        faltas = int(dias >= 10)
        vacaciones = 2 if dias >= 15 else 0
        trabajados = dias - faltas - vacaciones
        filas.append({
            "empresa_id": empresa, "periodo": periodo, "trabajador_id": t["id"],
            "centro_costo_id": t["centro_costo_id"], "dias_laborables": dias,
            "dias_trabajados": trabajados, "num_tardanzas": 1, "min_tardanza": 12,
            "dias_falta": faltas, "dias_falta_just": 0, "dias_permiso": 0,
            "dias_vacaciones": vacaciones, "dias_desc_medico": 0,
            "min_trabajados": trabajados * 480 - 12 + 60, "min_extra": 60,
            "cerrado_en": "2026-02-01T09:00:00-05:00",
        })
    return 200, filas


def atender(metodo, ruta, datos):
    if metodo == "POST" and ruta in (MAESTRO, CUSTODIO):
        return sincronizar(datos, ruta == MAESTRO)
    if metodo == "PATCH" and ruta == MAESTRO + "/cese":
        exigir(datos.keys() == {"empresa_id", "id", "fecha_cese", "estado"}
               and positivo(datos["id"]) and positivo(datos["empresa_id"])
               and datos["estado"] == "I" and datos["fecha_cese"], "Cese inválido")
        actual = TRABAJADORES.get(datos["id"])
        if not actual or actual["empresa_id"] != datos["empresa_id"]:
            return 404, {"error": "Trabajador no sincronizado"}
        return sincronizar(actual | datos, True)
    if metodo == "GET":
        empresa = int(datos["empresa_id"])
        exigir(positivo(empresa), "Empresa inválida")
        if ruta == RESUMEN:
            return resumen(empresa, datos["periodo"])
        match = re.fullmatch(CUSTODIO + r"/([0-9]+)", ruta)
        if match:
            clave = int(match[1])
            custodio = CUSTODIOS.get(clave)
            if not custodio or custodio["empresa_id"] != empresa:
                return 404, {"error": "Custodio no sincronizado"}
            # La fecha de cese no equivale a devolución.
            return 200, BIENES.get(clave, [])
    return 404, {"error": "Ruta no encontrada"}


class Simulador(BaseHTTPRequestHandler):
    def procesar(self):
        url = urlsplit(self.path)
        datos = dict(parse_qsl(url.query))
        try:
            if self.command != "GET":
                longitud = int(self.headers["Content-Length"])
                exigir(0 < longitud <= 16384, "Longitud inválida")
                datos = json.loads(self.rfile.read(longitud))
                exigir(isinstance(datos, dict), "Se espera un objeto JSON")
            estado, resultado = atender(self.command, url.path, datos)
        except (ValueError, TypeError, KeyError) as exc:
            estado, resultado = 400, {"error": str(exc)}
        print(json.dumps({"metodo": self.command, "ruta": url.path, "envio": datos,
                          "http": estado, "respuesta": resultado}, ensure_ascii=False))
        cuerpo = json.dumps(resultado).encode()
        self.send_response(estado)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    do_GET = do_POST = do_PATCH = procesar


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Simulador).serve_forever()
