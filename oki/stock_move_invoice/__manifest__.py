
{
    'name': "Invoice From Stock Picking",
    'version': '15.0.1.0.0',
    'summary': """In this module creating customer invoice,vendor bill, customer
    credit note and refund from stock picking""",
    'description': """In this module creating customer invoice,vendor bill, customer
    credit note and refund from stock picking""",
    'category': 'Stock',
    'author': 'Mini K',
    'company': 'https://www.klystrone.com',
    'depends': ['stock', 'account','sale','partner_credit_limit',],
    'data': [
        'views/account_move_inherited.xml',
        'views/stock_picking_inherited.xml',
        'views/res_config_settings_inherited.xml',
        'wizard/picking_invoice_wizard.xml',
    ],
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': True,
}
