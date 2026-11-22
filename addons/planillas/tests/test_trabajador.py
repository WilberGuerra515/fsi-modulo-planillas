from psycopg2.errors import UniqueViolation

from odoo.exceptions import ValidationError

from .common import PlanillasCommon


class TestTrabajador(PlanillasCommon):
    def test_dni_debe_tener_ocho_digitos(self):
        with self.assertRaises(ValidationError):
            self.crear_trabajador(numero="123")

    def test_telefono_invalido(self):
        with self.assertRaises(ValidationError):
            self.crear_trabajador(numero="88888801", telefono="12345678")

    def test_email_invalido(self):
        with self.assertRaises(ValidationError):
            self.crear_trabajador(numero="88888802", email="correo-sin-dominio")

    def test_spp_requiere_cuspp(self):
        with self.assertRaises(ValidationError):
            self.crear_trabajador(
                numero="88888803", regimen_pensionario_id=self.regimen_spp.id
            )

    def test_documento_unico_por_empresa(self):
        self.crear_trabajador(self.company_a, "88888804")
        # El mismo documento puede existir en otra empresa.
        self.crear_trabajador(self.company_b, "88888804")
        with self.assertRaises(UniqueViolation):
            self.crear_trabajador(self.company_a, "88888804")
