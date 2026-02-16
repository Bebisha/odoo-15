# -*- coding: utf-8 -*-
{
    'name': "KG Purchase Report",

    'summary': """
        Generate the FIFO report""",

    'description': """
        Generate the FIFO report
    """,

    'author': "Abhiram A",
    'website': "http://www.klystronglobals.com",

    'category': 'Purchase',
    'version': '15.0.0.0',

    'depends': ['base','purchase','sale'],

    'data': [
        'security/ir.model.access.csv',
        'wizard/order_to_process_views.xml',
        'wizard/po_wizard_views.xml',
        'views/stock_production_lot_view.xml',

    ],

}
