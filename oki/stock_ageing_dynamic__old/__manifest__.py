{
    'name': "Stock Ageing Dynamic Report",
    'version': '15.0.1.1.0',
    'summary': """Stock Ageing Dynamic Report""",
    'description': """""",
    'author': "Varsha Vivek",
    'website': "",
    'company': '',
    'maintainer': '',
    'category': 'Stock',
    'depends': ['product', 'stock'],
    'data': [
             'security/ir.model.access.csv',
             'views/stock_ageing_dynamic.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'stock_ageing_dynamic/static/src/js/stock_ageing_dynamic.js',
            'stock_ageing_dynamic/static/src/css/reports.css',
        ],
        'web.assets_qweb': [
            'stock_ageing_dynamic/static/src/xml/report_tmpl.xml',
        ],
    },
    'images': [],
    'installable': True,
    'auto_install': False,
    'application': False,
}
