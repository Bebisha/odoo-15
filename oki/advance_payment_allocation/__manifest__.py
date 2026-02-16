# -*- coding: utf-8 -*-

{
    'name': 'Advance Payment Allocation ',
    'version': '11.0.1.0.0',
    'license': 'LGPL-3',
    'category': 'Accounting',
    "sequence": 1,
    'summary': 'Managing Payments and Reconcilation ',
    'complexity': "easy",
    'author': 'Klystron Global',

    'depends': ['base', 'account','account_accountant', 'stock', 'sale', 'purchase'],
    'data': [

        'security/ir.model.access.csv',
        'views/inherit_invoice.xml',
        'wizard/payment_allocation_wizard.xml',

    ],
    'images':  ['static/description/logo.png'],


    'demo': [

    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
