# -*- coding: utf-8 -*-
{
    'name': "KG_OKI_Sale",

    'summary': """
    Sale modifications
        """,

    'description': """
        Sale modifications
    """,

    'author': "Mini K",
    'website': "http://www.klystronglobal.com",

    'category': 'Sale',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale', 'stock_move_invoice', 'mail', 'sale_discount_total', 'kg_oki_purchase',
                'partner_credit_limit', 'stock', 'account', 'sale_margin', 'sale_management', 'customer_invoice_margin',
                'delivery','stock_account',],

    # always loaded
    'data': [
        'security/ir.model.access.csv',

        'wizard/direct_po_from_so.xml',
        'wizard/invoice_from_picking.xml',
        'wizard/update_sequence.xml',
        'data/activity.xml',
        'data/ir_sequence.xml',
        'data/report_paper_format.xml',
        'data/order_ack_paper_format.xml',
        'data/proforma_paper_format.xml',
        'data/ir_actions_server.xml',

        'report/sales_report.xml',
        'report/commercial_invoice.xml',
        'report/commercial_invoice_template.xml',
        'report/order_ack.xml',
        'report/invoice_do_temp.xml',
        'report/tax_invoice_do_temp.xml',
        'report/sale_report.xml',
        'report/delivery_slip_report.xml',
        'report/deliver_order_rep.xml',
        'report/order_ack_template_1.xml',
        'report/proforma_inv.xml',
        'report/proforma_inv_template.xml',
        'report/tax_invoice.xml',
        'report/tax_invoice_template.xml',
        'report/credit_note.xml',
        'report/credit_note_template.xml',
        'views/sale.xml',
        'views/product.xml',
        'views/brand.xml',
        'views/product_attachment.xml',
        'views/partner.xml',
        'views/company.xml',
        'views/saleman_target.xml',
        'views/stock_picking.xml',
        'views/sales_report.xml',
        'views/stock_production_lot.xml',
        'views/sale_attachment.xml',
        'views/customer_attachment.xml',
        'views/invoice_report.xml',
        'views/mail_compose.xml',
        'views/account_payment.xml',
        'views/stock_quant.xml',
    ],
    # only loaded in demonstration mode

}
