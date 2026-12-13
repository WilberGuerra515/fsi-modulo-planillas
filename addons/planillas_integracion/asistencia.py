from datetime import datetime, timezone
import re

from odoo import api, fields, models


METRICAS = (
    "dias_laborables", "dias_trabajados", "num_tardanzas", "min_tardanza",
    "dias_falta", "dias_falta_just", "dias_permiso", "dias_vacaciones",
    "dias_desc_medico", "min_trabajados", "min_extra",
)


class AsistenciaPeriodo(models.Model):
    _name = "pla.asistencia.periodo"
    _description = "Resumen de asistencia importado"
    _order = "periodo desc, trabajador_id"
    _check_company_auto = True

    company_id = fields.Many2one("res.company", required=True, index=True)
    trabajador_id = fields.Many2one("pla.trabajador", required=True, check_company=True,
                                    ondelete="restrict")
    periodo = fields.Char(required=True, size=6)
    centro_costo_id = fields.Integer(required=True, string="ID de centro en Asistencia")
    cerrado_en = fields.Datetime(required=True)
    dias_laborables = fields.Integer()
    dias_trabajados = fields.Integer()
    num_tardanzas = fields.Integer()
    min_tardanza = fields.Integer()
    dias_falta = fields.Integer()
    dias_falta_just = fields.Integer()
    dias_permiso = fields.Integer()
    dias_vacaciones = fields.Integer()
    dias_desc_medico = fields.Integer()
    min_trabajados = fields.Integer()
    min_extra = fields.Integer()

    _sql_constraints = [
        ("resumen_unico", "unique(company_id, periodo, trabajador_id)",
         "Ya existe un resumen para el trabajador en ese periodo."),
    ]

    @api.model
    def _guardar(self, periodo, filas):
        """Valida el lote completo antes de escribir. Solo la importación puede modificarlo."""
        if not re.fullmatch(r"[0-9]{4}(0[1-9]|1[0-2])", periodo or ""):
            raise ValueError("Periodo inválido.")
        empresa = self.env.company.id
        lote = {}
        for f in filas:
            if not isinstance(f, dict) or f.get("empresa_id") != empresa or f.get("periodo") != periodo:
                raise ValueError("La respuesta no corresponde a la empresa y periodo solicitados.")
            tid = f.get("trabajador_id")
            if type(tid) is not int or tid <= 0 or tid in lote:
                raise ValueError("Trabajador inválido o repetido en el resumen.")
            if type(f.get("centro_costo_id")) is not int or f["centro_costo_id"] <= 0:
                raise ValueError("Centro de costo inválido.")
            for k in METRICAS:
                limite = 44640 if k.startswith("min_") else 31
                if type(f.get(k)) is not int or not 0 <= f[k] <= limite:
                    raise ValueError(f"Valor inválido para {k}.")
            try:
                cierre = datetime.fromisoformat(f.get("cerrado_en"))
                if not cierre.tzinfo:
                    raise ValueError
            except (TypeError, ValueError) as exc:
                raise ValueError("La respuesta no acredita el cierre del periodo.") from exc
            lote[tid] = {
                **{k: f[k] for k in METRICAS}, "centro_costo_id": f["centro_costo_id"],
                "cerrado_en": cierre.astimezone(timezone.utc).replace(tzinfo=None),
            }
        personal = self.env["pla.trabajador"].with_context(active_test=False).search([
            ("company_id", "=", empresa), ("id", "in", list(lote)),
        ])
        if set(personal.ids) != lote.keys():
            raise ValueError("El resumen contiene empleados ajenos o desconocidos.")
        existentes = self.search([("company_id", "=", empresa), ("periodo", "=", periodo)])
        for registro in existentes:
            valores = lote.pop(registro.trabajador_id.id, None)
            if valores:
                registro.sudo().write(valores)
        if lote:
            self.sudo().create([
                dict(valores, company_id=empresa, trabajador_id=tid, periodo=periodo)
                for tid, valores in lote.items()
            ])

    @api.model
    def _leer(self, periodo):
        registros = self.search([("company_id", "=", self.env.company.id), ("periodo", "=", periodo)])
        return [{
            **{k: r[k] for k in METRICAS}, "trabajador_id": r.trabajador_id.id,
            "centro_costo_id": r.centro_costo_id, "cerrado_en": fields.Datetime.to_string(r.cerrado_en),
        } for r in registros]
