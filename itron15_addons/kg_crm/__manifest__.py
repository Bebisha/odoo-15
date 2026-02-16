{
    "name": 'KG CRM',
    "version": '15.0.1.0.0',
    "installable": True,
    'author': "Klystron Global",
    'depends': [
        'crm', 'product', 'sale',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/crm_modules_views.xml',
        'views/crm_lead_views.xml',
        'views/res_config_settings.xml',
        'views/kg_crm_estimation_views.xml',
        'views/kg_activity_views.xml',
        'views/lead_interest_views.xml',
        'views/crm_stage_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            '/kg_crm/static/src/**/*'
        ]
    },
    'demo': [],
}
