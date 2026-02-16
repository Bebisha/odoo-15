# -*- coding: utf-8 -*-
{
    'name': "kg_project_supervisor",

    'summary': """
    New group supervision under project
        """,

    'description': """
        New group supervisor under project
    """,
    'category': 'Project',
    'version': '0.0.0.13',
    'depends': ['base','project'],

    # always loaded
    'data': [
        'security/security_group.xml',
        # 'views/views.xml',
        # 'views/templates.xml',
    ],
}
