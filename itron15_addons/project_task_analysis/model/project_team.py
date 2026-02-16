# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import models, fields,api


class ProjectStatus(models.Model):
    _inherit = 'project.team'
    _description = 'Configuring employees'

    employee_ids = fields.Many2many('res.users')
    is_resource_pool = fields.Boolean('is Resource Pool')
    is_odoo = fields.Boolean('is Odoo Team')
    allocation_lines = fields.One2many('kg.resource.allocation', 'team_id')
    pool_lines = fields.One2many('resource.pool', 'team_id')
    edit_readonly = fields.Boolean('Edit/Readonly', default=False)

    def action_edit_readonly(self):
        for rec in self:
            rec.edit_readonly = not rec.edit_readonly


class ProjectTypeInh(models.Model):
    _inherit = 'project.task.type'

    is_hold = fields.Boolean(string="Hold Stage")
    is_fixed = fields.Boolean(string="Fixed Stage")
    is_progress = fields.Boolean(string="In Progress Stage")
    is_open = fields.Boolean(string="Opening Stage")


class ProjectTaskInh(models.Model):
    _inherit = 'project.task'

    resource_id = fields.Many2one('project.resource.pool')

    description = fields.Html(string='Description', sanitize_attributes=False, copy=False)

    is_main_task = fields.Boolean(default=False)


class KgResourceAllocation(models.Model):
    _name = 'kg.resource.allocation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'resource_id'

    team_id = fields.Many2one('project.team', string="Project Team")
    resource_id = fields.Many2one('res.users', string="Resource")
    team_lead_id = fields.Many2one('res.users', string="Team Lead")
    project_id = fields.Many2one('project.project', string="Project")
    engagement_model = fields.Selection([('resource_mnt', 'Resource Management'),
                                         ('bug_fixing', 'Bug Fixing'),
                                         ('documentation', 'Documentation'),
                                         ('development', 'Development'),
                                         ('add_support', 'Add Support'),
                                         ('testing', 'Testing')], string="Engagement Model")
    period = fields.Many2one('kg.period', string="Period")
    start_date = fields.Date(string="Start Date", tracking=True)
    end_date = fields.Date(string="End Date", tracking=True)
    current_date = fields.Date(string="Current Date", default=fields.Date.context_today)
    status = fields.Selection([('open', 'Open'),
                               ('in_progress', 'In Progress'),
                               ('completed', 'Completed'),
                               ('hold', 'Hold'),
                               ], string="Status", default="open")
    planned_hrs = fields.Float(string='Planned Hours')
    comments = fields.Char(string='Comments')

    def action_view_history(self):
        return {
            'name': 'View History',
            'type': 'ir.actions.act_window',
            'res_model': 'kg.resource.allocation',
            'view_mode': 'form',
            'view_id': [self.env.ref('project_task_analysis.kg_resource_allocation_view').id],
            'res_id': self.id,
            'target': 'current',
            'context': "{'create': False, 'edit': False}"
        }


class ResourcePool(models.Model):
    _name = 'resource.pool'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    team_id = fields.Many2one('project.team', string="Project Team")
    resource_id = fields.Many2one('res.users', string="Resource")
    project_id = fields.Many2one('project.project', string="Project")
    deadline = fields.Date(string="Deadline")
    task = fields.Char(string="Task")
    planned_hrs = fields.Float(string='Planned Hours')
    comments = fields.Char(string='Comments',compute='compute_statess')

    @api.depends('resource_id')
    def compute_statess(self):
        for rec in self:
            if rec.resource_id:
                task_ids = self.env['resource.task.line'].search([('resource_id', '=', rec.resource_id.id)])
                send_request_found = any(task.resource_pool_id.state == 'send' for task in task_ids)
                rec.comments = 'A New Request is Send' if send_request_found else ''
            else:
                rec.comments = ''


class KgPeriod(models.Model):
    _name = 'kg.period'

    name = fields.Char(string="Period")

