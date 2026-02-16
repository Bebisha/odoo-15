# -*- coding: utf-8 -*-
{
    'name': "kg_oki_budget",

    'summary': """
        Budget changes""",

    'description': """
        Budget changes
    """,

    'author': "Mini K",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Accounts',
    'version': '0.15',

    # any module necessary for this one to work correctly
    'depends': ['base','account_budget','mail','account_reports','sale_discount_total'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/budget.xml',
        'views/account_view.xml',
        # 'views/account_report.xml',
        'report/monthly_budget.xml',

    ],

}
