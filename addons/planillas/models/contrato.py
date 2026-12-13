from datetime import date, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.osv import expression

DIAS_PROXIMO_VENCIMIENTO = 30


class Contrato(models.Model):
    """Contrato laboral de un trabajador. Solo un vigente por trabajador/empresa."""

    _name = "pla.contrato"
    _description = "Contrato laboral"
    _order = "fecha_inicio desc, id desc"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    trabajador_id = fields.Many2one(
        "pla.trabajador",
        string="Trabajador",
        required=True,
        check_company=True,
        ondelete="restrict",
    )
    name = fields.Char(string="Contrato", compute="_compute_name", store=True)
    tipo_contrato_id = fields.Many2one(
        "pla.tipo_contrato",
        string="Tipo de contrato",
        required=True,
        domain="[('active', '=', True)]",
    )
    cargo = fields.Char(string="Cargo", required=True)
    fecha_inicio = fields.Date(string="Fecha de inicio", required=True, default=fields.Date.today)
    fecha_fin = fields.Date(string="Fecha de finalización")
    fecha_finalizacion_real = fields.Date(
        string="Fecha real de finalización",
        readonly=True,
        help="Se registra al usar la acción 'Finalizar contrato'.",
    )
    finalizado = fields.Boolean(string="Finalizado manualmente", default=False, readonly=True)
    currency_id = fields.Many2one(
        "res.currency",
        string="Moneda",
        related="company_id.currency_id",
        store=True,
        readonly=True,
    )
    remuneracion_basica = fields.Monetary(
        string="Remuneración básica",
        currency_field="currency_id",
        required=True,
        groups="planillas.group_planillas_analista",
    )
    centro_costo_id = fields.Many2one(
        "account.analytic.account",
        string="Centro de costos",
        domain="[('company_id', 'in', [False, company_id])]",
        check_company=True,
    )
    estado = fields.Selection(
        [
            ("programado", "Programado"),
            ("vigente", "Vigente"),
            ("proximo", "Próximo a vencer"),
            ("vencido", "Vencido"),
            ("finalizado", "Finalizado"),
        ],
        string="Estado",
        compute="_compute_estado",
        search="_search_estado",
    )
    es_vigente = fields.Boolean(string="Es vigente", compute="_compute_estado")
    proximo_vencimiento = fields.Boolean(
        string="Próximo a vencer", compute="_compute_estado"
    )
    observaciones = fields.Text(string="Observaciones")

    _sql_constraints = [
        (
            "salario_positivo",
            "check (remuneracion_basica > 0)",
            "La remuneración básica debe ser mayor que cero.",
        ),
    ]

    @api.depends("trabajador_id", "cargo")
    def _compute_name(self):
        for record in self:
            trabajador = record.trabajador_id.name or "Sin trabajador"
            record.name = "%s - %s" % (trabajador, record.cargo or "Sin cargo")

    @api.depends(
        "finalizado", "fecha_inicio", "fecha_fin", "fecha_finalizacion_real"
    )
    @api.depends_context("today")
    def _compute_estado(self):
        hoy = fields.Date.today()
        limite = hoy + timedelta(days=DIAS_PROXIMO_VENCIMIENTO)
        for record in self:
            if record.finalizado or record.fecha_finalizacion_real:
                estado = "finalizado"
            elif record.fecha_inicio > hoy:
                estado = "programado"
            elif record.fecha_fin and record.fecha_fin < hoy:
                estado = "vencido"
            elif record.fecha_fin and record.fecha_fin <= limite:
                estado = "proximo"
            else:
                estado = "vigente"
            record.estado = estado
            record.es_vigente = estado in ("vigente", "proximo")
            record.proximo_vencimiento = estado == "proximo"

    def _search_estado(self, operator, value):
        if operator not in ("=", "!=") or not isinstance(value, str):
            raise ValidationError(_("La búsqueda por estado no es compatible."))
        hoy = fields.Date.today()
        negar = operator == "!="
        domains = {
            "finalizado": [("finalizado", "=", True)],
            "programado": [
                ("finalizado", "=", False),
                ("fecha_finalizacion_real", "=", False),
                ("fecha_inicio", ">", hoy),
            ],
        }
        if value == "vigente":
            domain = [
                ("finalizado", "=", False),
                ("fecha_finalizacion_real", "=", False),
                ("fecha_inicio", "<=", hoy),
                "|",
                ("fecha_fin", "=", False),
                ("fecha_fin", ">=", hoy),
            ]
        elif value == "vencido":
            domain = [
                ("finalizado", "=", False),
                ("fecha_finalizacion_real", "=", False),
                ("fecha_fin", "<", hoy),
            ]
        elif value == "proximo":
            domain = [
                ("finalizado", "=", False),
                ("fecha_finalizacion_real", "=", False),
                ("fecha_inicio", "<=", hoy),
                ("fecha_fin", ">=", hoy),
                ("fecha_fin", "<=", hoy + timedelta(days=DIAS_PROXIMO_VENCIMIENTO)),
            ]
        elif value in domains:
            domain = domains[value]
        else:
            raise ValidationError(_("Estado de contrato desconocido: %s") % value)
        if negar:
            return ["!"] + expression.normalize_domain(domain)
        return domain

    @api.constrains("fecha_inicio", "fecha_fin", "fecha_finalizacion_real")
    def _check_fechas(self):
        for record in self:
            if record.fecha_fin and record.fecha_fin < record.fecha_inicio:
                raise ValidationError(
                    _("La fecha de finalización no puede ser anterior al inicio.")
                )
            if (
                record.fecha_finalizacion_real
                and record.fecha_finalizacion_real < record.fecha_inicio
            ):
                raise ValidationError(
                    _("La fecha real de finalización no puede ser anterior al inicio.")
                )

    @api.constrains("tipo_contrato_id", "fecha_fin")
    def _check_plazo_fijo(self):
        for record in self:
            if record.tipo_contrato_id and record.tipo_contrato_id.plazo_fijo:
                if not record.fecha_fin and not record.fecha_finalizacion_real:
                    raise ValidationError(
                        _("Este tipo de contrato requiere fecha de finalización.")
                    )

    @api.constrains(
        "trabajador_id", "company_id", "fecha_inicio", "fecha_fin",
        "fecha_finalizacion_real", "finalizado",
    )
    def _check_solapamiento(self):
        for record in self:
            if not record.trabajador_id or not record.fecha_inicio:
                continue
            inicio = record.fecha_inicio
            fin = record.fecha_finalizacion_real or record.fecha_fin or date.max
            otros = self.search([
                ("trabajador_id", "=", record.trabajador_id.id),
                ("company_id", "=", record.company_id.id),
                ("id", "!=", record.id),
            ])
            for otro in otros:
                fin_otro = (
                    otro.fecha_finalizacion_real
                    or otro.fecha_fin
                    or date.max
                )
                if inicio <= fin_otro and otro.fecha_inicio <= fin:
                    raise ValidationError(
                        _(
                            "El trabajador ya tiene un contrato que se solapa en este "
                            "período (%s)."
                        )
                        % otro.name
                    )

    def action_finalizar(self):
        """Cierra el contrato conservando el historial."""
        hoy = fields.Date.today()
        for record in self:
            if record.finalizado:
                continue
            fecha_real = min(hoy, record.fecha_finalizacion_real or hoy)
            if record.fecha_inicio > hoy:
                raise ValidationError(
                    _("No se puede finalizar un contrato que aún no ha iniciado.")
                )
            record.write({
                "finalizado": True,
                "fecha_finalizacion_real": fecha_real,
            })
        return True
