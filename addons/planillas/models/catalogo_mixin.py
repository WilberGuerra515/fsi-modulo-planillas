from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CatalogoMixin(models.AbstractModel):
    """Estructura común de los catálogos normativos del MVP."""

    _name = "pla.catalogo.mixin"
    _description = "Estructura común de catálogos SUNAT"
    _abstract = True

    code = fields.Char(string="Código", required=True, readonly=True, index=True)
    name = fields.Char(string="Descripción", required=True, translate=True)
    active = fields.Boolean(string="Activo", default=True)
    vigente_desde = fields.Date(string="Vigente desde")
    vigente_hasta = fields.Date(string="Vigente hasta")
    validado = fields.Boolean(
        string="Código validado",
        default=True,
        help="Indica si el código fue verificado contra la norma vigente.",
    )
    nota_validacion = fields.Text(string="Observación de validación")

    _sql_constraints = [
        ("code_uniq", "unique (code)", "El código del catálogo debe ser único."),
    ]

    @api.constrains("vigente_desde", "vigente_hasta")
    def _check_vigencia(self):
        for record in self:
            if (
                record.vigente_desde
                and record.vigente_hasta
                and record.vigente_hasta < record.vigente_desde
            ):
                raise ValidationError(
                    _("La fecha 'Vigente hasta' no puede ser anterior a 'Vigente desde'.")
                )

    def name_get(self):
        result = []
        for record in self:
            result.append((record.id, "%s - %s" % (record.code, record.name)))
        return result
