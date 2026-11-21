from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CatalogoMixin(models.AbstractModel):
    """Estructura común de los catálogos normativos del MVP."""

    _name = "pla.catalogo.mixin"
    _description = "Estructura común de catálogos SUNAT"
    _abstract = True
    # Permite buscar un registro del catálogo tanto por su código como por su descripción.
    _rec_names_search = ["code", "name"]

    code = fields.Char(string="Código", required=True, readonly=True, index=True)
    name = fields.Char(string="Descripción", required=True, translate=True)
    active = fields.Boolean(string="Activo", default=True)
    vigente_desde = fields.Date(string="Vigente desde")
    vigente_hasta = fields.Date(string="Vigente hasta")
    validado = fields.Boolean(
        string="Código validado",
        default=False,
        help="Marcar solo cuando el código haya sido contrastado contra la "
        "versión vigente del Anexo 2 de la Planilla Electrónica o de las "
        "tablas del PLE. Transcribirlo del SQL del squad no cuenta como validación.",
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

    @api.depends("code", "name")
    def _compute_display_name(self):
        # Odoo 17+ ya no usa name_get() para mostrar registros: se usa display_name.
        for record in self:
            record.display_name = (
                "%s - %s" % (record.code, record.name) if record.code else record.name
            )

    def name_get(self):
        """Compatibilidad con código y pruebas que aún llaman a name_get()."""
        return [(record.id, record.display_name) for record in self]
