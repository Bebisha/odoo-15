# -*- coding: utf-8 -*-

{
    'name': 'Advance Payment Allocation ',
    'version': '15.0.1.0.0',
    'license': 'LGPL-3',
    'category': 'Accounting',
    "sequence": 1,
    'summary': 'Managing Payments and Reconcilation ',
    'complexity': "easy",
    'author': 'Klystron Global',
    'price':10.00,
    'currency':'USD',
    "license": "AGPL-3",
    'depends': ['base', 'account','sale_discount_total'],
    'data': [

        'security/ir.model.access.csv',
        'views/inherit_invoice.xml',
        'wizard/payment_allocation_wizard.xml',
        'report/payment_report_inh.xml',
        'report/layouts.xml',


    ],
    'images':  ['static/description/logo.png'],


    'demo': [

    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
