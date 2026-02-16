# -*- coding: utf-8 -*-
{
    'name': "KG Salepersonwise Aging",

    'summary': """
        Get sales personwise aging""",

    'description': """
       Get sales personwise aging
    """,

    'author': "Mini K",
    'website': "http://www.klystronglobal.com",

    'category': 'accounting',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','account_accountant'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'wizard/saleperson_wise_aging.xml',
        'reports/report.xml',
        'reports/sale_person_aging.xml',
        # 'views/templates.xml',
    ],

}
