from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError

from .common import PlanillasCommon


class TestContrato(PlanillasCommon):
    def test_plazo_fijo_requiere_fecha_fin(self):
        trabajador = self.crear_trabajador(numero="77777701")
        with self.assertRaises(ValidationError):
            self.crear_contrato(
                trabajador, tipo_contrato_id=self.tipo_plazo_fijo.id
            )

    def test_no_permite_contratos_solapados(self):
        trabajador = self.crear_trabajador(numero="77777702")
        hoy = fields.Date.today()
        self.crear_contrato(trabajador, fecha_inicio=hoy - timedelta(days=30))
        with self.assertRaises(ValidationError):
            self.crear_contrato(trabajador, fecha_inicio=hoy)

    def test_finalizar_conserva_historial(self):
        trabajador = self.crear_trabajador(numero="77777703")
        contrato = self.crear_contrato(trabajador)
        contrato.action_finalizar()
        self.assertTrue(contrato.finalizado)
        self.assertEqual(contrato.estado, "finalizado")
        self.assertEqual(len(trabajador.contrato_ids), 1)

    def test_buscar_proximos_a_vencer(self):
        trabajador = self.crear_trabajador(numero="77777704")
        hoy = fields.Date.today()
        contrato = self.crear_contrato(
            trabajador,
            fecha_inicio=hoy,
            fecha_fin=hoy + timedelta(days=10),
            tipo_contrato_id=self.tipo_plazo_fijo.id,
        )
        encontrados = self.env["pla.contrato"].search([("estado", "=", "proximo")])
        self.assertIn(contrato, encontrados)

    def test_buscar_estado_distinto(self):
        trabajador = self.crear_trabajador(numero="77777705")
        hoy = fields.Date.today()
        contrato = self.crear_contrato(
            trabajador,
            fecha_inicio=hoy,
            fecha_fin=hoy + timedelta(days=10),
            tipo_contrato_id=self.tipo_plazo_fijo.id,
        )
        Contrato = self.env["pla.contrato"]
        self.assertIn(contrato, Contrato.search([("estado", "!=", "finalizado")]))
        self.assertNotIn(contrato, Contrato.search([("estado", "!=", "proximo")]))
