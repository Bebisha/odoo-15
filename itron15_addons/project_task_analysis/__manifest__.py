# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Task Analysis',
    'version': '1.0',
    'category': '',
    'summary': '',
    'description': """""",
    'depends': ['hr_timesheet', 'kg_project_milestone','base','sale',
                'account'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/data.xml',
        'data/cron.xml',
        'data/product_data.xml',
        'view/task_analysis_view.xml',
        'view/resource_pool.xml',
        'view/contract_request.xml',
        'view/project_team.xml',
        'view/project_milestone_status_view.xml',
        'view/res_settings.xml',
        'wizard/daily_task_view.xml',
        'wizard/extended_wizard.xml',
        'wizard/signature_wizard.xml',
        'wizard/reject_reason.xml',
        'report/taskwise_analysis.xml',
        'report/report_invoice.xml',

    ],
    'sequence': -1,
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
