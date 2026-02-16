# -*- coding: utf-8 -*-
{
    'name': 'Extend form width',
    'version': '16.0.1.0.0',
    'category': 'Extra Tools',
    'summary': 'Extend form width',
    'author': 'Init Co. Ltd',
    'support': 'contact@init.vn',
    'website': 'https://init.vn/?utm_source=odoo-store&utm_medium=15&utm_campaign=extend-form-witdh',
    'license': 'LGPL-3',
    # 'price': '0',
    # 'currency': 'USD',
    'description': """Extend form width to 90% of parent viewport""",
    'depends': [
        'base',
    ],
    'data': [
        # data

        # wizard

        # view

        # wizard

        # report

        # menu

        # security
    ],
    'qweb': [],
    'demo': [],
    'test': [],
    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': False,
    'assets': {
        'web.assets_backend': [
            'init_web_extend_form_width/static/src/css/form_view_extra.css',
        ]
    },
}
