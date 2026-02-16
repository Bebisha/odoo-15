# -*- coding: utf-8 -*-
{
    'name': "KG NO Create Product and Partner",
    'version': '15.0.0.0',
    'depends': ['base','sale_management','purchase','stock','kg_oki_rebate','sales_reports','crm'],
    'author': 'Ashvad',
    'description': "No create product and partner, only create from master level",
    'maintainer': "Ashvad",

    'category': 'kg_nocreate_product_partner',

    'data': [
        'views/sale.xml',
        'views/purchase.xml',
        'views/inventory.xml',
        'views/accounting.xml',
        'views/crm.xml'

    ],

    'license': 'LGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False
}