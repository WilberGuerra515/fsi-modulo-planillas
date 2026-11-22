from odoo import fields
from odoo.tests.common import TransactionCase


class PlanillasCommon(TransactionCase):
    """Datos mínimos compartidos por las pruebas del módulo."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env["res.company"].create({"name": "Compañía Prueba A"})
        cls.company_b = cls.env["res.company"].create({"name": "Compañía Prueba B"})

        cls.tipo_dni = cls.env.ref("planillas.tdoc_01")
        cls.regimen_snp = cls.env.ref("planillas.rp_02")
        cls.regimen_spp = cls.env.ref("planillas.rp_21")
        cls.tipo_indefinido = cls.env.ref("planillas.tc_01")
        cls.tipo_plazo_fijo = cls.env.ref("planillas.tc_03")
        cls.periodicidad = cls.env.ref("planillas.per_1")
        cls.tipo_pago_deposito = cls.env.ref("planillas.tpago_2")
        cls.tipo_pago_efectivo = cls.env.ref("planillas.tpago_1")
        cls.banco = cls.env.ref("planillas.banco_02")
        cls.motivo_baja = cls.env.ref("planillas.baja_01")
        cls.tipo_suspension = cls.env.ref("planillas.susp_07")

    def crear_trabajador(self, company=None, numero="88888888", **extra):
        vals = {
            "company_id": (company or self.company_a).id,
            "tipo_documento_id": self.tipo_dni.id,
            "num_documento": numero,
            "nombres": "Nombre Prueba",
            "apellido_paterno": "Apellido Prueba",
            "fecha_nacimiento": "1990-01-01",
            "sexo": "M",
            "regimen_pensionario_id": self.regimen_snp.id,
        }
        vals.update(extra)
        return self.env["pla.trabajador"].create(vals)

    def crear_contrato(self, trabajador, fecha_inicio=None, fecha_fin=None, **extra):
        vals = {
            "company_id": trabajador.company_id.id,
            "trabajador_id": trabajador.id,
            "tipo_contrato_id": self.tipo_indefinido.id,
            "cargo": "Cargo de prueba",
            "fecha_inicio": fecha_inicio or fields.Date.today(),
            "remuneracion_basica": 1000.0,
        }
        if fecha_fin:
            vals["fecha_fin"] = fecha_fin
        vals.update(extra)
        return self.env["pla.contrato"].create(vals)

    def crear_usuario(self, login, group_xmlids, company):
        grupos = [self.env.ref("base.group_user").id]
        grupos += [self.env.ref(xmlid).id for xmlid in group_xmlids]
        return self.env["res.users"].with_context(no_reset_password=True).create({
            "name": login,
            "login": login,
            "email": "%s@example.com" % login,
            "company_id": company.id,
            "company_ids": [(6, 0, [company.id])],
            "groups_id": [(6, 0, grupos)],
        })
