{
    'name': 'Planillas FSI',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Gestión de personal, contratos y datos de planillas',
    'description': """
    Módulo de Odoo Community para el proyecto FSI-Planilla de la UNSA.
    Proporciona datos maestros de trabajadores, contratos, pagos, suspensiones,
    bajas y catálogos SUNAT. El cálculo de planilla está fuera del MVP.
    """,
    'author': 'Squad Personal - FSI UNSA',
    'website': 'https://github.com/jigreda/FSI-Planilla',
    'license': 'AGPL-3',
    'depends': ['base', 'account'],
    'data': [
        'security/planillas_groups.xml',
        'security/ir.model.access.csv',
        'security/record_rules.xml',
        'data/currencies.xml',
        'data/catalogos.xml',
        'views/catalogos_views.xml',
        'views/dashboard_views.xml',
        'views/trabajadores_views.xml',
        'views/contratos_views.xml',
        'views/eventos_views.xml',
    ],
    'demo': [
        'demo/demo_data.xml',
        'demo/usuarios_demo.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'planillas/static/src/scss/dashboard.scss',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
