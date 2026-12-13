/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

class Resultados extends Component {
    static template = "planillas_integracion.Resultados";
    static props = standardFieldProps;

    setup() {
        this.state = useState({ buscar: "" });
    }

    get panel() {
        return this.props.record.data[this.props.name];
    }

    get filas() {
        const normalizar = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
        const filtro = normalizar(this.state.buscar.trim());
        return this.panel.filas.filter((f) => normalizar(`${f.nombre} ${f.centro}`).includes(filtro));
    }

    duracion(minutos) {
        return `${Math.floor(minutos / 60)} h ${String(minutos % 60).padStart(2, "0")} min`;
    }
}

registry.category("fields").add("fsi_resultados", {
    component: Resultados,
    supportedTypes: ["json"],
});

// Cliente de demostración de Activos Fijos. Solo conoce el contrato HTTP de Personal.
class ClienteActivos extends Component {
    static template = "planillas_integracion.ClienteActivos";
    static props = standardFieldProps;

    setup() {
        this.state = useState({
            criterio: "numero_documento", valor: "", cargando: false,
            empleado: null, error: "", traza: "",
        });
    }

    limpiar() {
        Object.assign(this.state, { empleado: null, error: "", traza: "" });
    }

    tecla(event) {
        if (event.key === "Enter") {
            event.preventDefault();
            this.consultar();
        }
    }

    async consultar() {
        const s = this.state;
        if (s.cargando || !s.valor.trim()) {
            return;
        }
        this.limpiar();
        s.cargando = true;
        const params = new URLSearchParams({
            empresa_id: this.props.record.data[this.props.name][0],
            [s.criterio]: s.valor.trim(),
        });
        const ruta = `/planillas/simulacion/trabajador?${params}`;
        try {
            const respuesta = await fetch(ruta, { cache: "no-store", signal: AbortSignal.timeout(10000) });
            const datos = await respuesta.json();
            s.traza = `GET ${ruta}\nHTTP ${respuesta.status}\n${JSON.stringify(datos, null, 2)}`;
            if (respuesta.ok) {
                s.empleado = datos;
            } else {
                s.error = datos.error || "Consulta rechazada.";
            }
        } catch {
            s.error = "No se pudo consultar Planillas. Revisa la conexión y tu sesión.";
        } finally {
            s.cargando = false;
        }
    }
}

registry.category("fields").add("fsi_cliente_activos", {
    component: ClienteActivos,
    supportedTypes: ["many2one"],
});
