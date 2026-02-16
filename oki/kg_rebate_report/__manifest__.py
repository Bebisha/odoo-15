# -*- coding: utf-8 -*-
{
    'name': "KG Costwise Report",

    'summary': """
        Generate the costwise report""",

    'description': """
        Generate the costwise report
    """,

    'author': "Mini K",
    'website': "http://www.klystronglobals.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Accounting',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','account_accountant','kg_oki_rebate','report_xlsx'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'reports/rebate_view.xml',
        'wizard/rebate_statement_wizard.xml',
        'reports/report.xml',
        'reports/report_aged_partner.xml',
        'reports/supplier_rebate.xml',
    ],

}
