# -*- coding: utf-8 -*-
{
    'name': "KG OKI Inventory",

    'summary': """
        Inventory customization""",

    'description': """
        Inventory customization
    """,

    'author': "MINI K",
    'website': "http://www.klystronglobal.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Inventory',
    'version': '15.0.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','stock','kg_oki_sale'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        # 'data/data.xml',
        'views/stock.xml',
        # 'views/templates.xml',
    ],

}
