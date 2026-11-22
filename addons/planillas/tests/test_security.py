from odoo.exceptions import AccessError, UserError

from .common import PlanillasCommon


class TestSeguridad(PlanillasCommon):
    def setUp(self):
        super().setUp()
        self.consulta = self.crear_usuario(
            "test_consulta_planillas",
            ["planillas.group_planillas_consulta"],
            self.company_a,
        )
        self.analista = self.crear_usuario(
            "test_analista_planillas",
            ["planillas.group_planillas_analista"],
            self.company_a,
        )
        self.jefe = self.crear_usuario(
            "test_jefe_planillas",
            ["planillas.group_planillas_jefe"],
            self.company_a,
        )

    def test_consulta_no_puede_crear_trabajador(self):
        with self.assertRaises(AccessError):
            self.env["pla.trabajador"].with_user(self.consulta).create({
                "company_id": self.company_a.id,
                "tipo_documento_id": self.tipo_dni.id,
                "num_documento": "55555501",
                "nombres": "Sin permiso",
                "apellido_paterno": "Prueba",
                "fecha_nacimiento": "1990-01-01",
                "sexo": "F",
                "regimen_pensionario_id": self.regimen_snp.id,
            })

    def test_remuneracion_oculta_para_consulta(self):
        contrato = self.crear_contrato(self.crear_trabajador(numero="55555502"))
        with self.assertRaises(AccessError):
            contrato.with_user(self.consulta).read(["remuneracion_basica"])

    def test_datos_bancarios_ocultos_para_analista(self):
        trabajador = self.crear_trabajador(numero="55555503")
        contrato = self.crear_contrato(trabajador)
        pago = self.env["pla.datos_pago"].create({
            "company_id": self.company_a.id,
            "contrato_id": contrato.id,
            "periodicidad_id": self.periodicidad.id,
            "tipo_pago_id": self.tipo_pago_deposito.id,
            "entidad_financiera_id": self.banco.id,
            "numero_cuenta": "1234567890",
        })
        with self.assertRaises(AccessError):
            pago.with_user(self.analista).read(["numero_cuenta"])
        self.assertEqual(
            pago.with_user(self.jefe).read(["numero_cuenta"])[0]["numero_cuenta"],
            "1234567890",
        )

    def test_aislamiento_por_empresa(self):
        trabajador_b = self.crear_trabajador(self.company_b, "55555504")
        env_a = (
            self.env["pla.trabajador"]
            .with_user(self.analista)
            .with_context(allowed_company_ids=[self.company_a.id])
        )
        self.assertNotIn(trabajador_b, env_a.search([]))

    def test_check_company_rechaza_vinculo_cruzado(self):
        trabajador_b = self.crear_trabajador(self.company_b, "55555505")
        with self.assertRaises(UserError):
            self.env["pla.contrato"].with_user(self.analista).create({
                "company_id": self.company_a.id,
                "trabajador_id": trabajador_b.id,
                "tipo_contrato_id": self.tipo_indefinido.id,
                "cargo": "Cruce inválido",
                "fecha_inicio": "2026-01-01",
                "remuneracion_basica": 1000.0,
            })
