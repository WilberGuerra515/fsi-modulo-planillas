from odoo import api, fields, models

from .contrato import DIAS_PROXIMO_VENCIMIENTO


class Dashboard(models.TransientModel):
    """Indicadores administrativos del panel. No almacena datos de negocio."""

    _name = "pla.dashboard"
    _description = "Dashboard de Planillas"

    fecha_calculo = fields.Datetime(
        string="Fecha de cálculo", default=fields.Datetime.now, readonly=True
    )
    total_trabajadores = fields.Integer(
        string="Total de trabajadores", compute="_compute_indicadores"
    )
    trabajadores_activos = fields.Integer(
        string="Trabajadores activos", compute="_compute_indicadores"
    )
    trabajadores_baja = fields.Integer(
        string="Trabajadores dados de baja", compute="_compute_indicadores"
    )
    contratos_vigentes = fields.Integer(
        string="Contratos vigentes", compute="_compute_indicadores"
    )
    contratos_proximos = fields.Integer(
        string="Contratos próximos a vencer",
        compute="_compute_indicadores",
        help="Contratos vigentes cuya fecha de fin cae dentro de los próximos %s días."
        % DIAS_PROXIMO_VENCIMIENTO,
    )

    # ------------------------------------------------------------ Dominios

    def _dominio_empresa(self):
        """Empresas marcadas en el selector multiempresa (allowed_company_ids)."""
        return [("company_id", "in", self.env.companies.ids)]

    def _dominio_total(self):
        # Los trabajadores archivados (baja lógica, D-11) no se cuentan.
        return self._dominio_empresa() + [("active", "=", True)]

    def _dominio_activos(self):
        return self._dominio_total() + [("estado_laboral", "=", "activo")]

    def _dominio_bajas(self):
        return self._dominio_total() + [("estado_laboral", "=", "baja")]

    def _dominio_vigentes(self):
        # El estado 'vigente' de pla.contrato incluye a los próximos a vencer.
        return self._dominio_empresa() + [("estado", "=", "vigente")]

    def _dominio_proximos(self):
        return self._dominio_empresa() + [("estado", "=", "proximo")]

    # ---------------------------------------------------------- Indicadores

    @api.depends_context("allowed_company_ids")
    def _compute_indicadores(self):
        Trabajador = self.env["pla.trabajador"]
        Contrato = self.env["pla.contrato"]
        valores = {
            "total_trabajadores": Trabajador.search_count(self._dominio_total()),
            "trabajadores_activos": Trabajador.search_count(self._dominio_activos()),
            "trabajadores_baja": Trabajador.search_count(self._dominio_bajas()),
            "contratos_vigentes": Contrato.search_count(self._dominio_vigentes()),
            "contratos_proximos": Contrato.search_count(self._dominio_proximos()),
        }
        for record in self:
            record.update(valores)

    # ------------------------------------------------------ Acciones rápidas

    def _accion_listado(self, xmlid, dominio):
        action = self.env["ir.actions.act_window"]._for_xml_id(xmlid)
        action["domain"] = dominio
        # Se descartan los filtros por defecto del menú: el dominio ya define el listado.
        action["context"] = {"default_company_id": self.env.company.id}
        return action

    def action_ver_total(self):
        return self._accion_listado("planillas.action_trabajador", self._dominio_total())

    def action_ver_activos(self):
        return self._accion_listado("planillas.action_trabajador", self._dominio_activos())

    def action_ver_bajas(self):
        return self._accion_listado("planillas.action_trabajador", self._dominio_bajas())

    def action_ver_vigentes(self):
        return self._accion_listado("planillas.action_contrato", self._dominio_vigentes())

    def action_ver_proximos(self):
        return self._accion_listado("planillas.action_contrato", self._dominio_proximos())
