# -*- coding: utf-8 -*-
{
    'name': "KG OKI Accounting",

    'summary': """
        Customization of accounting part""",

    'description': """
        Customization of accounting part
    """,

    'author': "Mini K",
    'website': "http://www.klystronglobal.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Accounting',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','web','account','account_accountant','account_budget','kg_oki_sale','stock_account','kg_oki_purchase','stock','account_consolidation','account_reports'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/security_group.xml',
        'data/activity.xml',
        'data/ir_sequence.xml',
        # 'data/accounts_report.xml',
        'views/account_type.xml',
        'views/account_view.xml',
        'views/budget.xml',
        'views/stock_evaluation.xml',
        'views/pkl.xml',
        'views/hs_code.xml',
        'views/account_consolidation.xml',
        'views/journal_voucher_view.xml',
        'report/pkl_report.xml',
        'report/pkl_report_template.xml',
        'report/hs_code_report.xml',
        'report/hs_code_template.xml',
        'report/delivery_advise.xml',
        'report/delivery_advise_template.xml',
        'report/account_report.xml',
        'report/payment_voucher.xml',
        'report/payment_voucher_report.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'kg_oki_accounting/static/src/js/action_menu.js',
            'kg_oki_accounting/static/src/js/pivot_profit_percent.js',
        ],
    },

}
