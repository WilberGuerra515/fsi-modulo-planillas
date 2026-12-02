from odoo import fields
from odoo.exceptions import ValidationError

from .common import PlanillasCommon


class TestEventos(PlanillasCommon):
    def test_deposito_requiere_datos_bancarios(self):
        trabajador = self.crear_trabajador(numero="66666601")
        contrato = self.crear_contrato(trabajador)
        with self.assertRaises(ValidationError):
            self.env["pla.datos_pago"].create({
                "company_id": self.company_a.id,
                "contrato_id": contrato.id,
                "periodicidad_id": self.periodicidad.id,
                "tipo_pago_id": self.tipo_pago_deposito.id,
            })

    def test_cci_solo_digitos(self):
        trabajador = self.crear_trabajador(numero="66666602")
        contrato = self.crear_contrato(trabajador)
        with self.assertRaises(ValidationError):
            self.env["pla.datos_pago"].create({
                "company_id": self.company_a.id,
                "contrato_id": contrato.id,
                "periodicidad_id": self.periodicidad.id,
                "tipo_pago_id": self.tipo_pago_deposito.id,
                "entidad_financiera_id": self.banco.id,
                "cci": "ABC123",
            })

    def test_suspensiones_no_se_solapan(self):
        trabajador = self.crear_trabajador(numero="66666603")
        vals = {
            "company_id": self.company_a.id,
            "trabajador_id": trabajador.id,
            "tipo_suspension_id": self.tipo_suspension.id,
            "fecha_inicio": "2027-01-01",
            "fecha_fin": "2027-01-05",
        }
        self.env["pla.suspension"].create(vals)
        with self.assertRaises(ValidationError):
            self.env["pla.suspension"].create(dict(vals, fecha_inicio="2027-01-03"))

    def test_baja_cierra_contrato_vigente(self):
        trabajador = self.crear_trabajador(numero="66666604")
        contrato = self.crear_contrato(trabajador)
        baja = self.env["pla.baja"].create({
            "company_id": self.company_a.id,
            "trabajador_id": trabajador.id,
            "motivo_baja_id": self.motivo_baja.id,
            "fecha_baja": fields.Date.today(),
        })
        self.assertEqual(trabajador.estado_laboral, "baja")
        self.assertTrue(contrato.finalizado)
        self.assertEqual(baja.contrato_id, contrato)
