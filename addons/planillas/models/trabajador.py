import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")
ALNUM_RE = re.compile(r"^[A-Za-z0-9]+$")
CELLPHONE_RE = re.compile(r"^9\d{8}$")


class Trabajador(models.Model):
    """Dato maestro del personal. Es propiedad del squad Personal (D-09)."""

    _name = "pla.trabajador"
    _description = "Trabajador"
    _order = "apellido_paterno, apellido_materno, nombres"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company",
        string="Empresa",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    name = fields.Char(string="Trabajador", compute="_compute_name", store=True)
    tipo_documento_id = fields.Many2one(
        "pla.tipo_documento",
        string="Tipo de documento",
        required=True,
        domain="[('active', '=', True)]",
    )
    num_documento = fields.Char(string="Número de documento", required=True)
    nombres = fields.Char(string="Nombres", required=True)
    apellido_paterno = fields.Char(string="Apellido paterno", required=True)
    apellido_materno = fields.Char(string="Apellido materno")
    fecha_nacimiento = fields.Date(string="Fecha de nacimiento", required=True)
    sexo = fields.Selection(
        [("M", "Masculino"), ("F", "Femenino")],
        string="Sexo",
        required=True,
    )
    nacionalidad = fields.Char(string="Nacionalidad", size=3, default="PER")
    direccion = fields.Char(string="Dirección")
    telefono = fields.Char(string="Teléfono")
    email = fields.Char(string="Correo electrónico")
    active = fields.Boolean(string="Activo", default=True)
    estado_laboral = fields.Selection(
        [("activo", "Activo"), ("baja", "Dado de baja")],
        string="Estado laboral",
        compute="_compute_estado_laboral",
        store=True,
    )
    tipo_trabajador_id = fields.Many2one(
        "pla.tipo_trabajador",
        string="Tipo de trabajador",
        domain="[('active', '=', True)]",
    )
    regimen_pensionario_id = fields.Many2one(
        "pla.regimen_pensionario",
        string="Régimen pensionario",
        domain="[('active', '=', True)]",
    )
    regimen_salud_id = fields.Many2one(
        "pla.regimen_salud",
        string="Régimen de salud",
        domain="[('active', '=', True)]",
    )
    cuspp = fields.Char(string="CUSPP", size=12)
    contrato_ids = fields.One2many(
        "pla.contrato", "trabajador_id", string="Contratos", readonly=True
    )
    contrato_count = fields.Integer(
        string="Número de contratos", compute="_compute_contrato_count"
    )
    suspension_ids = fields.One2many(
        "pla.suspension", "trabajador_id", string="Suspensiones", readonly=True
    )
    baja_ids = fields.One2many(
        "pla.baja", "trabajador_id", string="Bajas", readonly=True
    )

    _sql_constraints = [
        (
            "documento_uniq",
            "unique (company_id, tipo_documento_id, num_documento)",
            "Ya existe un trabajador con ese tipo y número de documento en la empresa.",
        ),
    ]

    @api.depends("baja_ids", "baja_ids.state")
    def _compute_estado_laboral(self):
        for record in self:
            tiene_baja = any(baja.state == "registrada" for baja in record.baja_ids)
            record.estado_laboral = "baja" if tiene_baja else "activo"

    def _accion_historial(self, xmlid, campo):
        self.ensure_one()
        action = self.env.ref(xmlid).read()[0]
        action["domain"] = [(campo, "=", self.id)]
        action["context"] = {
            "default_trabajador_id": self.id,
            "default_company_id": self.company_id.id,
        }
        return action

    def action_ver_contratos(self):
        return self._accion_historial("planillas.action_contrato", "trabajador_id")

    def action_ver_suspensiones(self):
        return self._accion_historial("planillas.action_suspension", "trabajador_id")

    def action_ver_bajas(self):
        return self._accion_historial("planillas.action_baja", "trabajador_id")

    @api.depends("contrato_ids")
    def _compute_contrato_count(self):
        for record in self:
            record.contrato_count = len(record.contrato_ids)

    @api.depends("nombres", "apellido_paterno", "apellido_materno")
    def _compute_name(self):
        for record in self:
            apellidos = " ".join(
                part for part in (record.apellido_paterno, record.apellido_materno) if part
            )
            record.name = ", ".join(part for part in (apellidos, record.nombres) if part)

    @api.constrains("num_documento", "tipo_documento_id")
    def _check_num_documento(self):
        for record in self:
            numero = (record.num_documento or "").strip()
            tipo = record.tipo_documento_id
            if not numero or not tipo:
                continue

            codigo = tipo.code
            if codigo == "01" and not re.fullmatch(r"\d{8}", numero):
                raise ValidationError(_("El DNI debe tener exactamente 8 dígitos."))
            if codigo == "R6":
                raise ValidationError(_("El RUC no es válido como documento del trabajador."))
            if tipo.tipo_caracter == "N" and not numero.isdigit():
                raise ValidationError(
                    _("El documento '%s' debe contener solo números.") % tipo.name
                )
            if tipo.tipo_caracter == "A" and not ALNUM_RE.fullmatch(numero):
                raise ValidationError(
                    _("El documento '%s' debe ser alfanumérico.") % tipo.name
                )
            if tipo.tipo_longitud == "F" and len(numero) != tipo.longitud:
                raise ValidationError(
                    _("El documento '%s' debe tener %s caracteres.")
                    % (tipo.name, tipo.longitud)
                )
            if tipo.tipo_longitud == "V" and len(numero) > tipo.longitud:
                raise ValidationError(
                    _("El documento '%s' admite máximo %s caracteres.")
                    % (tipo.name, tipo.longitud)
                )

    @api.constrains("fecha_nacimiento")
    def _check_fecha_nacimiento(self):
        for record in self:
            if record.fecha_nacimiento and record.fecha_nacimiento > fields.Date.today():
                raise ValidationError(_("La fecha de nacimiento no puede ser futura."))

    @api.constrains("telefono", "email")
    def _check_datos_contacto(self):
        for record in self:
            if record.telefono and not CELLPHONE_RE.fullmatch(record.telefono):
                raise ValidationError(_("El teléfono debe tener 9 dígitos y empezar con 9."))
            if record.email and not EMAIL_RE.fullmatch(record.email):
                raise ValidationError(_("El correo electrónico no tiene un formato válido."))

    @api.constrains("cuspp", "regimen_pensionario_id")
    def _check_cuspp(self):
        for record in self:
            regimen = record.regimen_pensionario_id
            if regimen and regimen.sistema == "SPP" and not record.cuspp:
                raise ValidationError(
                    _("Un trabajador afiliado a SPP (AFP) requiere CUSPP.")
                )
