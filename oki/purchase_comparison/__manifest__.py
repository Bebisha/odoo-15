# -*- coding: utf-8 -*-
{
    'name': "Sales Reports",

    'summary': """
        Purchase comparison report""",

    'description': """
       Purchase comparison
    """,

    'author': "MINI K",
    'website': "http://www.klystronglobals.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Sales',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','sale','account_reports','kg_oki_purchase','kg_oki_purchase'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'wizard/purchase_comparison_wizard.xml',
        'wizard/purchase_compare.xml',
        'wizard/purchase_compare_brand.xml',
        'wizard/purchase_compare_view.xml'
    ],

}
