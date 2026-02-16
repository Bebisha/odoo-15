# -*- coding: utf-8 -*-
{
    'name': "KG Manufacturing",

    'summary': """
        Kitting and unkitting in operation""",

    'description': """
        Kitting and unkitting in operation
    """,

    'author': "Mini K",
    'website': "http://www.klysronglobal.com",

    'category': 'MRP',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','sale','stock','kg_oki_purchase'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'wizard/immediate_production.xml',
        'wizard/stock_sufient_qty.xml',
        'views/bill_of_material.xml',
        'views/stock_move_view.xml',
        'views/mrp_production.xml',
        'views/unkitting.xml',
        'report/sale_mrp_cost_structure.xml',
        'report/kitting_temp.xml',
        'report/unkitting_temp.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
