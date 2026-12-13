from datetime import timedelta

from odoo import fields

from ..models.contrato import DIAS_PROXIMO_VENCIMIENTO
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

    def test_bajas_archivados_y_ventana_de_vencimiento(self):
        hoy = fields.Date.today()
        activo = self.crear_trabajador(self.company_a, "55555501")
        con_baja = self.crear_trabajador(self.company_a, "55555502")
        limite = self.crear_trabajador(self.company_a, "55555503")
        fuera = self.crear_trabajador(self.company_a, "55555504")
        archivado = self.crear_trabajador(self.company_a, "55555505")
        self.crear_contrato(activo, fecha_inicio=hoy - timedelta(days=60))
        self.crear_contrato(con_baja, fecha_inicio=hoy - timedelta(days=60))
        self.crear_contrato(
            limite,
            fecha_inicio=hoy - timedelta(days=60),
            fecha_fin=hoy + timedelta(days=DIAS_PROXIMO_VENCIMIENTO),
            tipo_contrato_id=self.tipo_plazo_fijo.id,
        )
        self.crear_contrato(
            fuera,
            fecha_inicio=hoy - timedelta(days=60),
            fecha_fin=hoy + timedelta(days=DIAS_PROXIMO_VENCIMIENTO + 1),
            tipo_contrato_id=self.tipo_plazo_fijo.id,
        )
        self.crear_contrato(
            archivado,
            fecha_inicio=hoy - timedelta(days=60),
            fecha_fin=hoy - timedelta(days=1),
            tipo_contrato_id=self.tipo_plazo_fijo.id,
        )
        archivado.active = False
        self.env["pla.baja"].create({
            "company_id": self.company_a.id,
            "trabajador_id": con_baja.id,
            "motivo_baja_id": self.motivo_baja.id,
        })

        dashboard = (
            self.env["pla.dashboard"]
            .with_context(allowed_company_ids=[self.company_a.id])
            .create({})
        )

        # Archivado excluido; la baja cierra su contrato y el vencido no cuenta.
        self.assertEqual(dashboard.total_trabajadores, 4)
        self.assertEqual(dashboard.trabajadores_activos, 3)
        self.assertEqual(dashboard.trabajadores_baja, 1)
        self.assertEqual(
            dashboard.total_trabajadores,
            dashboard.trabajadores_activos + dashboard.trabajadores_baja,
        )
        self.assertEqual(dashboard.contratos_vigentes, 3)
        self.assertEqual(dashboard.contratos_proximos, 1)

        action = dashboard.action_ver_proximos()
        contratos = self.env["pla.contrato"].search(action["domain"])
        self.assertEqual(contratos.trabajador_id, limite)

    def test_varias_empresas(self):
        self.crear_trabajador(self.company_a, "66666601")
        self.crear_trabajador(self.company_b, "66666602")

        dashboard = (
            self.env["pla.dashboard"]
            .with_context(allowed_company_ids=[self.company_a.id, self.company_b.id])
            .create({})
        )

        self.assertEqual(dashboard.total_trabajadores, 2)

    def test_vista_y_acciones_para_consulta(self):
        usuario = self.crear_usuario(
            "dashboard_consulta", ["planillas.group_planillas_consulta"], self.company_a
        )
        self.crear_trabajador(self.company_a, "66666603")
        dashboard = self.env["pla.dashboard"].with_user(usuario).create({})

        vista = dashboard.get_views([(self.env.ref("planillas.view_dashboard_form").id, "form")])
        campos = vista["models"]["pla.dashboard"]["fields"]
        for campo in (
            "total_trabajadores", "trabajadores_activos", "trabajadores_baja",
            "contratos_vigentes", "contratos_proximos", "fecha_calculo",
        ):
            self.assertIn(campo, campos)

        self.assertEqual(dashboard.total_trabajadores, 1)
        for metodo in (
            "action_ver_total", "action_ver_activos", "action_ver_bajas",
            "action_ver_vigentes", "action_ver_proximos",
        ):
            action = getattr(dashboard, metodo)()
            self.env[action["res_model"]].with_user(usuario).search(action["domain"])
