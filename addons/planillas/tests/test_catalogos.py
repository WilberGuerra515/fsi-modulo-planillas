from psycopg2.errors import UniqueViolation

from odoo.exceptions import ValidationError

from .common import PlanillasCommon


class TestCatalogos(PlanillasCommon):
    def test_codigo_unico(self):
        with self.assertRaises(UniqueViolation):
            self.env["pla.tipo_documento"].create({
                "code": "01",
                "name": "Código duplicado",
                "longitud": 8,
            })

    def test_vigencia_invalida(self):
        with self.assertRaises(ValidationError):
            self.env["pla.periodicidad"].create({
                "code": "TEST-PER",
                "name": "Periodo inválido",
                "vigente_desde": "2026-01-01",
                "vigente_hasta": "2025-01-01",
            })

    def test_name_get_incluye_codigo(self):
        nombre = self.tipo_dni.name_get()[0][1]
        self.assertTrue(nombre.startswith("01 - "))
