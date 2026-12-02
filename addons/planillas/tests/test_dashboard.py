from datetime import timedelta

from odoo import fields

from .common import PlanillasCommon


class TestDashboard(PlanillasCommon):
    def test_indicadores_y_acciones(self):
        hoy = fields.Date.today()
        self.crear_trabajador(self.company_a, "44444401")
        self.crear_trabajador(self.company_a, "44444402")
        self.crear_trabajador(self.company_b, "44444403")
        self.crear_contrato(
            self.env["pla.trabajador"].search([("num_documento", "=", "44444401")]),
            fecha_inicio=hoy,
            fecha_fin=hoy + timedelta(days=10),
            tipo_contrato_id=self.tipo_plazo_fijo.id,
        )

        dashboard = (
            self.env["pla.dashboard"]
            .with_context(allowed_company_ids=[self.company_a.id])
            .create({})
        )

        self.assertEqual(dashboard.total_trabajadores, 2)
        self.assertEqual(dashboard.trabajadores_activos, 2)
        self.assertEqual(dashboard.trabajadores_baja, 0)
        self.assertEqual(dashboard.contratos_vigentes, 1)
        self.assertEqual(dashboard.contratos_proximos, 1)

        action = dashboard.action_ver_total()
        self.assertIn(("company_id", "in", [self.company_a.id]), action["domain"])
