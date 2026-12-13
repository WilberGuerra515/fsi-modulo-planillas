from odoo import http
from odoo.http import request


class Personal(http.Controller):
    """El cliente web usa la sesión y los clientes externos una clave de API de Odoo."""

    @http.route("/api/v1/planillas/trabajador", type="http", methods=["GET"], auth="bearer")
    def trabajador(self, **params):
        return self._consultar(params)

    @http.route("/planillas/simulacion/trabajador", type="http", methods=["GET"], auth="user")
    def simulacion(self, **params):
        return self._consultar(params)

    def _consultar(self, params):
        def responder(datos, estado=200):
            return request.make_json_response(datos, status=estado, headers=[("Cache-Control", "no-store")])

        env = request.env
        if not env.user.has_group("planillas.group_planillas_jefe"):
            return responder({"error": "Sin acceso al directorio de personal."}, 403)
        empresa = params.get("empresa_id", "")
        if not empresa.isdecimal() or int(empresa) not in env.user.company_ids.ids:
            return responder({"error": "Empresa no autorizada."}, 403)
        dominio = [("company_id", "=", int(empresa))]
        tid = params.get("trabajador_id", "").strip()
        numero = params.get("numero_documento", "").strip()
        if tid.isdecimal() and not numero and 0 < int(tid) <= 2147483647:
            dominio.append(("id", "=", int(tid)))
        elif not tid and numero and len(numero) <= 15:
            dominio.append(("num_documento", "=", numero))
            if params.get("tipo_documento"):
                dominio.append(("tipo_documento_id.cod_ple", "=", params["tipo_documento"]))
        else:
            return responder({"error": "Indique el número de documento o el ID del trabajador."}, 400)
        persona = env["pla.trabajador"].with_context(
            active_test=False, allowed_company_ids=[int(empresa)]
        ).search(dominio, limit=2)
        if not persona:
            return responder({"error": "No se encontró al empleado en esta empresa."}, 404)
        if len(persona) > 1:
            return responder({"error": "Documento ambiguo. Indique el tipo o consulte por ID."}, 409)
        if not persona.tipo_documento_id.cod_ple:
            return responder({"error": "Tipo de documento sin equivalencia PLE."}, 422)
        baja = persona.baja_ids.filtered(lambda b: b.state == "registrada")
        contratos = persona.contrato_ids.sorted("fecha_inicio")
        contrato = baja.contrato_id or contratos.filtered("es_vigente") or contratos[-1:]
        return responder({
            "empresa_id": persona.company_id.id, "trabajador_id": persona.id,
            "tipo_documento": persona.tipo_documento_id.cod_ple,
            "numero_documento": persona.num_documento, "nombre": persona.name,
            "area_id": contrato.centro_costo_id.id or None,
            "fecha_cese": baja.fecha_baja.isoformat() if baja else None,
        })
