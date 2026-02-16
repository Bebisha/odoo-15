# -*- coding: utf-8 -*-
{
    'name': "Estimation",
    "installable": True,
    'author': "Klystron Global",
    'website': "http://www.klystronglobal.com",
    'category': 'sales',
    'version': '15.0.1.0.0',
    'depends': ['base', 'crm', 'sale', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/activity_data.xml',
        'views/estimation_view.xml',
        'views/sale.xml',
        'views/project_view.xml',
    ],
    'demo': [
        'demo/demo.xml',
    ],
}
