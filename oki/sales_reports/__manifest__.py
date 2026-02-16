# -*- coding: utf-8 -*-
{
    'name': "Sales Reports",

    'summary': """
        Customized sales report""",

    'description': """
       Customized sales report
    """,

    'author': "MINI K",
    'website': "http://www.klystronglobals.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Sales',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale', 'account_reports', 'report_xlsx', 'kg_oki_sale', 'kg_oki_rebate', 'kg_oki_purchase',
                'sale_purchase','product','stock'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'wizard/reorder_report_wizard.xml',
        'wizard/supplier_brand.xml',
        'wizard/inventory_flow.xml',
        'wizard/sales_comparison.xml',
        'wizard/salesman_wise_sales.xml',
        'wizard/po_from_report.xml',
        'wizard/sales_outstanding.xml',
        'wizard/non_uae_product_wise_sale.xml',
        'wizard/direct_po_from_report.xml',
        'wizard/salesmanwise_summary_view.xml',
        'wizard/ors_taxation_views.xml',

        'views/sales_comparison_view.xml',
        'views/batch_screening_view.xml',
        'views/partner_views.xml',
        'views/inventory_summary.xml',
    ],

}
