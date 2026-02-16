# -*- coding:utf-8 -*-

{
    'name': 'HR Payroll Accounting',
    'category': 'Generic Modules/Human Resources',
    'author': "Klystron Global",
    'website': "http://www.klystronglobal.com",
    'version': '14.5.3.0.0',
    'sequence': 1,
    'summary': 'Generic Payroll system Integrated with Accounting',
    'description': """Generic Payroll system Integrated with Accounting.""",
    'depends': [
        'om_hr_payroll',
        'account'
    ],
    'data': [
        'views/hr_payroll_account_views.xml'
    ],
    'demo': [],
    'test': ['../account/test/account_minimal_test.xml'],
    'images': ['static/description/banner.png'],
    'application': True,
}
