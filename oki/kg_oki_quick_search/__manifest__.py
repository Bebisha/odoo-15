# -*- coding: utf-8 -*-
{
    'name': "kg_oki_quick_search",

    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base','product','sale'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/quick_search.xml',
        # 'views/templates.xml',
    ],

    'assets': {
    'web.assets_backend': [
        'kg_oki_quick_search/static/src/js/quick_search.js',
    ],
    'web.assets_qweb': [
        'kg_oki_quick_search/static/src/xml/quick_search.xml',
    ],
    },
}
