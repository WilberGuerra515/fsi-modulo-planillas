from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.osv import expression


class DatosPago(models.Model):
    """Datos bancarios y de periodicidad asociados a un contrato."""

    _name = "pla.datos_pago"
    _description = "Datos de pago del contrato"
    _order = "contrato_id desc, id desc"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    contrato_id = fields.Many2one(
        "pla.contrato",
        string="Contrato",
        required=True,
        check_company=True,
        ondelete="restrict",
    )
    trabajador_id = fields.Many2one(
        "pla.trabajador",
        string="Trabajador",
        related="contrato_id.trabajador_id",
        store=True,
        readonly=True,
    )
    name = fields.Char(string="Datos de pago", compute="_compute_name", store=True)
    periodicidad_id = fields.Many2one(
        "pla.periodicidad",
        string="Periodicidad",
        required=True,
        domain="[('active', '=', True)]",
    )
    tipo_pago_id = fields.Many2one(
        "pla.tipo_pago",
        string="Tipo de pago",
        required=True,
        domain="[('active', '=', True)]",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Moneda",
        required=True,
        default=lambda self: self.env.company.currency_id,
        domain="[('active', '=', True)]",
    )
    entidad_financiera_id = fields.Many2one(
        "pla.entidad_financiera",
        string="Entidad financiera",
        domain="[('active', '=', True)]",
        groups="planillas.group_planillas_jefe",
    )
    numero_cuenta = fields.Char(
        string="Número de cuenta",
        groups="planillas.group_planillas_jefe",
    )
    cci = fields.Char(string="CCI", size=20, groups="planillas.group_planillas_jefe")
    activo = fields.Boolean(string="Activo", default=True)
    fecha_registro = fields.Date(string="Fecha de registro", default=fields.Date.today, readonly=True)

    @api.depends("trabajador_id", "periodicidad_id")
    def _compute_name(self):
        for record in self:
            who = record.trabajador_id.name or "Sin trabajador"
            cuando = record.periodicidad_id.name or "Sin periodicidad"
            record.name = "%s - %s" % (who, cuando)

    @api.constrains("tipo_pago_id", "entidad_financiera_id", "numero_cuenta", "cci")
    def _check_deposito(self):
        for record in self:
            if not record.tipo_pago_id or record.tipo_pago_id.code != "2":
                continue
            if not record.entidad_financiera_id:
                raise ValidationError(
                    _("El pago por depósito requiere una entidad financiera.")
                )
            if not (record.numero_cuenta or record.cci):
                raise ValidationError(
                    _("El pago por depósito requiere número de cuenta o CCI.")
                )

    @api.constrains("cci", "numero_cuenta")
    def _check_cuenta(self):
        for record in self:
            if record.cci and not record.cci.isdigit():
                raise ValidationError(_("El CCI debe contener solo dígitos."))
            if record.cci and len(record.cci) != 20:
                raise ValidationError(_("El CCI debe tener 20 dígitos."))
            if record.numero_cuenta and not record.numero_cuenta.isalnum():
                raise ValidationError(
                    _("El número de cuenta solo admite letras y números.")
                )


class Suspension(models.Model):
    """Suspensión laboral con historial por trabajador."""

    _name = "pla.suspension"
    _description = "Suspensión laboral"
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
    tipo_suspension_id = fields.Many2one(
        "pla.tipo_suspension",
        string="Tipo de suspensión",
        required=True,
        domain="[('active', '=', True)]",
    )
    fecha_inicio = fields.Date(string="Fecha de inicio", required=True, default=fields.Date.today)
    fecha_fin = fields.Date(string="Fecha de fin", required=True)
    observacion = fields.Text(string="Observación")
    estado = fields.Selection(
        [("programada", "Programada"), ("activa", "Activa"), ("finalizada", "Finalizada")],
        string="Estado",
        compute="_compute_estado",
        search="_search_estado",
    )

    @api.depends("fecha_inicio", "fecha_fin")
    @api.depends_context("today")
    def _compute_estado(self):
        hoy = fields.Date.today()
        for record in self:
            if record.fecha_inicio > hoy:
                record.estado = "programada"
            elif record.fecha_fin < hoy:
                record.estado = "finalizada"
            else:
                record.estado = "activa"

    def _search_estado(self, operator, value):
        if operator not in ("=", "!=") or value not in (
            "programada", "activa", "finalizada"
        ):
            raise ValidationError(_("Búsqueda por estado de suspensión no válida."))
        hoy = fields.Date.today()
        dominios = {
            "programada": [("fecha_inicio", ">", hoy)],
            "activa": [("fecha_inicio", "<=", hoy), ("fecha_fin", ">=", hoy)],
            "finalizada": [("fecha_fin", "<", hoy)],
        }
        dominio = dominios[value]
        if operator == "!=":
            return ["!"] + expression.normalize_domain(dominio)
        return dominio

    @api.constrains("fecha_inicio", "fecha_fin")
    def _check_fechas(self):
        for record in self:
            if record.fecha_fin < record.fecha_inicio:
                raise ValidationError(
                    _("La fecha de fin no puede ser anterior a la fecha de inicio.")
                )

    @api.constrains("trabajador_id", "company_id", "fecha_inicio", "fecha_fin")
    def _check_solapamiento(self):
        for record in self:
            otros = self.search([
                ("trabajador_id", "=", record.trabajador_id.id),
                ("company_id", "=", record.company_id.id),
                ("id", "!=", record.id),
            ])
            for otro in otros:
                if record.fecha_inicio <= otro.fecha_fin:
                    if otro.fecha_inicio <= record.fecha_fin:
                        raise ValidationError(
                            _("El trabajador ya tiene una suspensión en ese período.")
                        )


class Baja(models.Model):
    """Baja laboral del trabajador. Cierra el contrato vigente."""

    _name = "pla.baja"
    _description = "Baja laboral"
    _order = "fecha_baja desc, id desc"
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
    contrato_id = fields.Many2one(
        "pla.contrato",
        string="Contrato cerrado",
        readonly=True,
        check_company=True,
        help="Contrato que se finalizó al registrar la baja.",
    )
    motivo_baja_id = fields.Many2one(
        "pla.motivo_baja",
        string="Motivo de baja",
        required=True,
        domain="[('active', '=', True)]",
    )
    fecha_baja = fields.Date(string="Fecha de baja", required=True, default=fields.Date.today)
    observacion = fields.Text(string="Observación")
    state = fields.Selection(
        [("registrada", "Registrada"), ("anulada", "Anulada")],
        string="Estado",
        default="registrada",
        required=True,
    )
    fecha_anulacion = fields.Date(string="Fecha de anulación", readonly=True)

    @api.constrains("trabajador_id", "company_id", "state")
    def _check_baja_unica(self):
        for record in self:
            if record.state != "registrada":
                continue
            otra = self.search([
                ("trabajador_id", "=", record.trabajador_id.id),
                ("company_id", "=", record.company_id.id),
                ("state", "=", "registrada"),
                ("id", "!=", record.id),
            ], limit=1)
            if otra:
                raise ValidationError(
                    _("El trabajador ya tiene una baja registrada en esta empresa.")
                )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            if record.state == "registrada":
                record._cerrar_contrato_vigente()
        return records

    def write(self, vals):
        resultado = super().write(vals)
        if vals.get("state") == "registrada":
            for record in self:
                record._cerrar_contrato_vigente()
        return resultado

    def _cerrar_contrato_vigente(self):
        self.ensure_one()
        if self.contrato_id:
            return
        hoy = fields.Date.today()
        contrato = self.env["pla.contrato"].search([
            ("trabajador_id", "=", self.trabajador_id.id),
            ("company_id", "=", self.company_id.id),
            ("finalizado", "=", False),
            ("fecha_inicio", "<=", hoy),
            "|",
            ("fecha_fin", "=", False),
            ("fecha_fin", ">=", hoy),
        ], limit=1)
        if contrato:
            contrato.action_finalizar()
            self.write({"contrato_id": contrato.id})

    def action_anular(self):
        for record in self:
            if record.state == "anulada":
                continue
            record.write({
                "state": "anulada",
                "fecha_anulacion": fields.Date.today(),
            })
        return True
