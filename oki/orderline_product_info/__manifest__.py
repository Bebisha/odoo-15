# -*- coding: utf-8 -*-

{
    'name': 'Sale Order Line Product Details',
    'version': '14.0.1.0.0',
    'summary': 'Sale order line product details',
    'description': 'Sale order line product details',
    'category': 'sales',
    'author': '',
    'images': [],
    'depends': ['base', 'sale', 'stock_move_invoice', 'kg_oki_sale', 'product', 'stock'],
    'data': [
        'security/ir.model.access.csv',
        'data/crone_job.xml',
        'views/sale_order_views.xml',
        'views/lot_view.xml',
        'views/sale_order_option.xml',
        'wizard/sale_grn_info_view.xml',
        'wizard/reserved_qty_info_view.xml',
        'wizard/ordered_qty_info_view.xml',

        # 'views/assets.xml'
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'assets': {
        'web.assets_backend': [
            'orderline_product_info/static/src/js/form_renderer.js',
            # 'orderline_product_info/static/src/js/list_renderer.js',
            'orderline_product_info/static/src/scss/order_line_info.scss',
            'orderline_product_info/static/src/scss/wizard_height.css',
        ],
    },
}
