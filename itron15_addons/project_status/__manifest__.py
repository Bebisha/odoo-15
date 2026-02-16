# -*- coding: utf-8 -*-
{
    'name': "Project Status",

    'summary': """
        This Module will provide status of all task done by the employees. """,

    'description': """
        Project manager will get the glance of all task done buy the employee on current date.
    """,

    'author': "Mini K",
    # 'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/13.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base','project'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/scheduler.xml',
        'data/project_mail_template.xml',
        'views/project_views.xml',

    ],
    # only loaded in demonstration mode
    # 'demo': [
    #     'demo/demo.xml',
    # ],
}
