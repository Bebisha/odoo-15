# -*- coding: utf-8 -*-
{
    'name': "KG_OKI_CRM",

    'summary': """
        CRM customizations""",

    'description': """
        CRM customizations
    """,

    'author': "Mini k",
    'website': "http://www.klystronglobal.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'CRM',
    'version': '15.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','crm','sale_crm'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/crm_lead.xml',
        # 'views/templates.xml',
    ],

}
