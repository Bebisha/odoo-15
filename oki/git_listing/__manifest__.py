# -*- coding: utf-8 -*-
{
    'name': "Sales Reports",

    'summary': """
        Customized sales report""",

    'description': """
       Customized sales report
    """,

    'author': "MINI K",
    'website': "http://www.klystronglobals.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Sales',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','sale','account_reports','kg_oki_purchase','kg_oki_accounting'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'wizard/git_report_wizard.xml',
        'report/report.xml',
        'report/report_template.xml',
    ],

}
