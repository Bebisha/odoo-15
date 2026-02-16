# -*- coding: utf-8 -*-
{
    'name': "KG Itron Timesheet",

    'summary': """
        Customization in timesheet""",

    'description': """
        Customization in timesheet
    """,

    'author': "Klystron Global",
    'website': "http://www.yourcompany.com",

    'category': 'Project',
    'version': '15.0.0.0',

    'depends': ['base','hr_timesheet'],

    'data': [
        'views/project_task_views.xml',
        'views/timesheet.xml',
    ],
}
