# -*- coding: utf-8 -*-
{
    'name': "KG HR Employee",
    "installable": True,
    'author': "Klystron Global",
    'website': "http://www.klystronglobal.com",
    'category': 'sales',
    'version': '15.0.1.0.0',
    'depends': ['base', 'crm', 'sale', 'mail', 'project'],
    'data': [
        'security/security.xml',
        'data/activity_data.xml',
        'data/mail_template_birthday_data.xml',
        'views/hr_employee.xml',
        'views/project.xml',
    ],
    'demo': [
        'demo/demo.xml',
    ],
}
