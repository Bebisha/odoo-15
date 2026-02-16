# -*- coding: utf-8 -*-
{
    'name': 'Show PO lines in tree view',
    'version': '15.0.1',
    'author': 'Aravind S',
    'website': 'aravinds.odoo.com',
    'support': 'aravindu28@gmail.com',
    'category': 'Services/Tools',
    'summary': 'Effortlessly access purchase order lines directly within the purchase order tree view via a convenient button. The associated lines conveniently appear beneath the respective record in a table format, providing seamless visibility. With a simple click of the button again, the table disappears, ensuring a clutter-free interface.',
    'description': 'Effortlessly access purchase order lines directly within the purchase order tree view via a convenient button. The associated lines conveniently appear beneath the respective record in a table format, providing seamless visibility. With a simple click of the button again, the table disappears, ensuring a clutter-free interface',
    "depends": ['purchase'],
    'data': [
        "views/po_tree.xml",
    ],
    "assets": {
        'web.assets_qweb': [
            "/arv_po_lines_in_tree/static/src/xml/main.xml",
        ],
        "web.assets_backend": [
            "/arv_po_lines_in_tree/static/src/**/*",
        ],
    },
    'license': 'LGPL-3',
    'price': 2,
    "currency": "USD",
    'application': True,
    'installable': True,
    'images': ['static/description/thumbnail.gif'],
}
