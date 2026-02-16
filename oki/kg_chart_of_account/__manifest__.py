# -*- coding: utf-8 -*-
{
    'name': "kg_chart_of_account",

    'summary': "Chart of accounts Customization",

    'description': """
            Chart of accounts Customization
    """,

    'author': "COA",
    'website': "https://www.yourcompany.com",

    'category': 'Accounts',
    'version': '0.15',

    # any module necessary for this one to work correctly
    'depends': ['base','account','account_reports'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/account.xml',
        # 'views/account_report.xml',
        # 'views/templates.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}

