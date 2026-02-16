# -*- coding: utf-8 -*-
{
    'name': "KG OKI REBATE",

    'summary': """
        Rebate OKI configuration""",

    'description': """
        Rebate OKI configuration
    """,

    'author': "Klystron global",
    'website': "http://www.klystronglobal.com",

    'category': 'Sale',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','mail','kg_oki_sale','kg_oki_purchase'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/rebate_config.xml',
        'views/supplier_rebate.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'kg_oki_rebate/static/src/css/formstyle.scss',
        ],
    },
}
