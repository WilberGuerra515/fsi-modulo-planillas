import json

from odoo import api, fields, models
from odoo.exceptions import UserError

from .asistencia import METRICAS
from .servicios import consultar, replicas


class Integracion(models.TransientModel):
    _name = "pla.integracion"
    _description = "Integración ERP"

    company_id = fields.Many2one("res.company", default=lambda self: self.env.company,
                                 readonly=True, required=True, string="Empresa")
    trabajador_id = fields.Many2one("pla.trabajador", string="Trabajador")
    establecimiento = fields.Integer(string="ID de establecimiento", default=1)
    centro = fields.Integer(string="ID de centro si falta en contrato", default=1)
    periodo = fields.Char(string="Periodo (AAAAMM)", default="202601")
    resultado = fields.Text(readonly=True)
    detalle = fields.Text(readonly=True)
    panel = fields.Json(readonly=True)
    seccion = fields.Selection([
        ("inicio", "Integración ERP"), ("asistencia", "Control de Asistencia"),
        ("activos", "Activos Fijos"),
    ], default="inicio", required=True, readonly=True)

    def _abrir(self):
        return {
            "type": "ir.actions.act_window", "name": dict(self._fields["seccion"].selection)[self.seccion],
            "res_model": self._name, "res_id": self.id, "view_mode": "form", "target": "new",
        }

    def _navegar(self, seccion):
        self._validar(False)
        self.write({"seccion": seccion, "resultado": False, "detalle": False, "panel": False})
        return self._abrir()

    def action_inicio(self):
        return self._navegar("inicio")

    def action_asistencia(self):
        return self._navegar("asistencia")

    def action_directorio(self):
        return self._navegar("activos")

    @api.onchange("trabajador_id", "periodo", "establecimiento", "centro")
    def _limpiar_resultado(self):
        self.resultado = False
        self.detalle = False
        self.panel = False

    def _validar(self, requiere_trabajador=True):
        self.ensure_one()
        self.check_access("write")
        if self.company_id != self.env.company:
            raise UserError("Vuelva a abrir el asistente en la empresa actual.")
        if requiere_trabajador:
            if not self.trabajador_id or self.trabajador_id.company_id != self.company_id:
                raise UserError("Seleccione un trabajador de la empresa actual.")
            self.trabajador_id.check_access("read")

    def _mostrar(self, mensaje, trazas, panel=None):
        self.write({
            "resultado": mensaje,
            "panel": panel or {"tipo": "estado", "error": any("error" in t for t in trazas)},
            "detalle": json.dumps(trazas, ensure_ascii=False, indent=2) if trazas else False,
        })
        return self._abrir()

    def action_sincronizar(self):
        self._validar()
        try:
            asistencia, custodio = replicas(self.trabajador_id, self.establecimiento, self.centro)
        except ValueError as exc:
            raise UserError(str(exc)) from exc
        trazas = [
            consultar("ASISTENCIA", "POST", "/api/trabajador", asistencia),
            consultar("ACTIVOS", "POST", "/api/v1/activos/custodio", custodio),
        ]
        if asistencia["fecha_cese"] and "error" not in trazas[0]:
            cese = {k: asistencia[k] for k in ("empresa_id", "id", "fecha_cese", "estado")}
            trazas.append(consultar("ASISTENCIA", "PATCH", "/api/trabajador/cese", cese))
        errores = [t["modulo"] for t in trazas if "error" in t]
        mensaje = "Falló: " + ", ".join(errores) if errores else "Réplicas sincronizadas."
        return self._mostrar(mensaje, trazas)

    def action_activos(self):
        self._validar()
        ruta = f"/api/v1/activos/custodio/{self.trabajador_id.id}"
        traza = consultar("ACTIVOS", "GET", ruta, {"empresa_id": self.company_id.id})
        bienes = traza.get("respuesta")
        mensaje = "No se pudo verificar la custodia. Revise el detalle técnico."
        if traza.get("http") == 404:
            mensaje = "Custodio no encontrado. Sincronice al trabajador antes de consultar."
        if "error" not in traza and isinstance(bienes, list) and all(
            isinstance(b, dict) and b.get("custodio_id") == self.trabajador_id.id
            and b.get("situacion") == "A" for b in bienes
        ):
            mensaje = ("Pendiente de devolución o reasignación" if bienes else "Sin bienes pendientes")
            return self._mostrar(mensaje, [traza], {
                "tipo": "activos", "filas": bienes, "nombre": self.trabajador_id.name,
                "documento": self.trabajador_id.num_documento,
            })
        return self._mostrar(mensaje, [traza], {"tipo": "estado", "error": True})

    def _filas_asistencia(self, filas):
        ids = [f["trabajador_id"] for f in filas]
        trabajadores = self.env["pla.trabajador"].with_context(active_test=False).search([
            ("id", "in", ids), ("company_id", "=", self.company_id.id),
        ])
        nombres = {t.id: t.name for t in trabajadores}
        centros = self.env["account.analytic.account"].search([
            ("id", "in", [f["centro_costo_id"] for f in filas]),
            ("company_id", "in", [False, self.company_id.id]),
        ])
        areas = {c.id: c.name for c in centros}
        return [
            dict(f, nombre=nombres.get(f["trabajador_id"], f"ID {f['trabajador_id']}"),
                 centro=areas.get(f["centro_costo_id"], f"ID {f['centro_costo_id']}"))
            for f in filas
        ]

    def action_resumen(self):
        self._validar(False)
        datos = {"empresa_id": self.company_id.id, "periodo": self.periodo}
        traza = consultar("ASISTENCIA", "GET", "/api/v1/asistencia/resumen", datos)
        filas = traza.get("respuesta")
        mensaje = {
            400: "Indique un periodo en formato AAAAMM, por ejemplo 202601.",
            404: "No hay un periodo registrado para ese mes.",
            409: "Periodo abierto. Asistencia debe cerrarlo antes de emitir el resumen.",
        }.get(traza.get("http"), "Resumen no disponible. Revise el detalle técnico.")
        if "error" not in traza and isinstance(filas, list):
            try:
                self.env["pla.asistencia.periodo"]._guardar(self.periodo, filas)
            except ValueError as exc:
                mensaje = str(exc)
            else:
                return self._resumen_guardado(filas, f"Periodo cerrado · {len(filas)} guardados", [traza])
        return self._mostrar(mensaje, [traza], {"tipo": "estado", "error": True})

    def _resumen_guardado(self, filas, mensaje, trazas):
        return self._mostrar(mensaje, trazas, {
            "tipo": "asistencia", "filas": self._filas_asistencia(filas),
            "periodo": self.periodo,
            "totales": {k: sum(f[k] for f in filas) for k in METRICAS},
        })

    def action_guardados(self):
        self._validar(False)
        filas = self.env["pla.asistencia.periodo"]._leer(self.periodo)
        if not filas:
            return self._mostrar("No hay registros guardados para este periodo.", [],
                                 {"tipo": "estado", "error": True})
        return self._resumen_guardado(filas, "Guardado en Planillas", [])
