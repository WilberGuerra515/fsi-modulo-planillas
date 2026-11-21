from odoo import fields, models


class TipoDocumento(models.Model):
    """Planilla Electrónica Tabla 3 / PLE Tabla 2 (catálogo homologado)."""

    _name = "pla.tipo_documento"
    _description = "Tipo de documento de identidad"
    _inherit = "pla.catalogo.mixin"
    _order = "code"

    cod_ple = fields.Char(string="Código PLE", size=1, index=True)
    longitud = fields.Integer(string="Longitud", required=True)
    tipo_longitud = fields.Selection(
        [("F", "Fija"), ("V", "Variable")],
        string="Tipo de longitud",
        default="F",
        required=True,
    )
    tipo_caracter = fields.Selection(
        [("N", "Numérico"), ("A", "Alfanumérico")],
        string="Tipo de carácter",
        default="N",
        required=True,
    )

    _sql_constraints = [
        ("code_uniq", "unique (code)", "El código T-Registro debe ser único."),
        ("cod_ple_uniq", "unique (cod_ple)", "El código PLE debe ser único."),
    ]


class TipoTrabajador(models.Model):
    """Planilla Electrónica Tabla 8."""

    _name = "pla.tipo_trabajador"
    _description = "Tipo de trabajador"
    _inherit = "pla.catalogo.mixin"
    _order = "code"


class RegimenPensionario(models.Model):
    """Planilla Electrónica Tabla 11."""

    _name = "pla.regimen_pensionario"
    _description = "Régimen pensionario"
    _inherit = "pla.catalogo.mixin"
    _order = "code"

    sistema = fields.Selection(
        [("SNP", "SNP / ONP"), ("SPP", "SPP / AFP")],
        string="Sistema",
        required=True,
        default="SNP",
    )


class TipoContrato(models.Model):
    """Planilla Electrónica Tabla 12."""

    _name = "pla.tipo_contrato"
    _description = "Tipo de contrato"
    _inherit = "pla.catalogo.mixin"
    _order = "code"

    plazo_fijo = fields.Boolean(string="Requiere fecha de fin", default=False)


class Periodicidad(models.Model):
    """Planilla Electrónica Tabla 13."""

    _name = "pla.periodicidad"
    _description = "Periodicidad de pago"
    _inherit = "pla.catalogo.mixin"
    _order = "code"


class TipoPago(models.Model):
    """Planilla Electrónica Tabla 16."""

    _name = "pla.tipo_pago"
    _description = "Tipo de pago"
    _inherit = "pla.catalogo.mixin"
    _order = "code"


class MotivoBaja(models.Model):
    """Planilla Electrónica Tabla 17 (pendiente de validación)."""

    _name = "pla.motivo_baja"
    _description = "Motivo de baja"
    _inherit = "pla.catalogo.mixin"
    _order = "code"


class TipoSuspension(models.Model):
    """Planilla Electrónica Tabla 21 (pendiente de validación)."""

    _name = "pla.tipo_suspension"
    _description = "Tipo de suspensión laboral"
    _inherit = "pla.catalogo.mixin"
    _order = "code"

    tipo = fields.Selection(
        [("SP", "Suspensión perfecta"), ("SI", "Suspensión imperfecta")],
        string="Clase de suspensión",
        required=True,
        default="SP",
    )


class Concepto(models.Model):
    """Planilla Electrónica Tabla 22. Solo catálogo, sin cálculo en el MVP."""

    _name = "pla.concepto"
    _description = "Concepto de ingreso, tributo o descuento"
    _inherit = "pla.catalogo.mixin"
    _order = "code"

    tipo_concepto = fields.Selection(
        [
            ("I", "Ingreso"),
            ("D", "Descuento"),
            ("T", "Aporte del trabajador"),
            ("E", "Aporte del empleador"),
        ],
        string="Tipo de concepto",
        required=True,
        default="I",
    )
    afecto_essalud = fields.Boolean(string="Afecto a EsSalud", default=False)
    afecto_onp = fields.Boolean(string="Afecto a ONP", default=False)
    afecto_afp = fields.Boolean(string="Afecto a AFP", default=False)
    afecto_quinta = fields.Boolean(string="Afecto a 5ª categoría", default=False)


class RegimenSalud(models.Model):
    """Planilla Electrónica Tabla 32."""

    _name = "pla.regimen_salud"
    _description = "Régimen de salud"
    _inherit = "pla.catalogo.mixin"
    _order = "code"


class EntidadFinanciera(models.Model):
    """PLE Tabla 3. Catálogo compartido con Tesorería/Contabilidad."""

    _name = "pla.entidad_financiera"
    _description = "Entidad financiera"
    _inherit = "pla.catalogo.mixin"
    _order = "code"

    cod_tabla36 = fields.Char(string="Código Tabla 36", size=3)
