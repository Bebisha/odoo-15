# -*- coding: utf-8 -*-

from odoo import models, api, fields, _


class KgProject(models.Model):
    _inherit = 'project.project'

    project_team_user_ids = fields.Many2many(
        'res.users', 'project_team_user_rel', 'project_id', 'user_id',
        string='Team Members')


class KgProjectTask(models.Model):
    _inherit = 'project.task'

    milestone_ids = fields.Many2one('project.milestone', string="Milestone")

    @api.model_create_multi
    def create(self, vals_list):
        rec = super(KgProjectTask, self.with_context(mail_notrack=True)).create(vals_list)
        if rec.parent_id:
            rec.milestone_ids = rec.parent_id.milestone_ids.id
        return rec


    def write(self, values):
        # Add code here
        return super(KgProjectTask, self.with_context(mail_notrack=True)).write(values)
