# -*- coding: utf-8 -*-
{
    'name': "kg_sale_order_lot",

    'summary': """
        Lot Selection From sale order line""",

    'description': """
        Lot Selection From sale order lin
    """,

    'author': "MINI K",
    'website': "http://www.klystronglobal.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Sales',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale', 'stock', 'sale_stock', 'sale_margin'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/sale_order.xml',
        # 'views/templates.xml',
    ],

}
