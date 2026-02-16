from odoo import models, fields, api, _
from datetime import date, timedelta
import logging

from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class ProjectProject(models.Model):
    _inherit = 'project.project'

    def get_project_task(self):
        # getting manager id of all active projects
        request = """select distinct user_id from project_project where active=true"""
        self.env.cr.execute(request)
        for row in self.env.cr.dictfetchall():
            mnger = self.env['res.users'].search([('id', '=', row['user_id'])])
            if mnger:
                try:
                    # passing each manager object to mail template
                    mail_template = self.env.ref("project_status.project_mail_template")
                    mail_template.send_mail(mnger.id, force_send=True)
                # values1 = mail_template.generate_email(mnger.id,fields={'subject':'Bill of Land missing'})
                # send_mail = self.env['mail.mail'].create(values1)
                # send_mail.send()
                except Exception as e:
                    _logger.info("Project Mail error : ", str(e))


class ProjectTasks(models.Model):
    _inherit = 'project.task'

    date_start = fields.Date("Start Date", traking=True)
    concurrent = fields.Boolean(string='Concurrent')

    @api.onchange('concurrent')
    def onchange_concurrent(self):
        if self.concurrent:
            if self.concurrent:
                self.date_deadline = False

    @api.constrains('date_start', 'date_deadline')
    def update_date_start(self):
        if self.date_start and self.date_deadline:
            if self.date_start > self.date_deadline:
                raise ValidationError(_('Start Date must be less than End Date'))
        if self.date_start:
            message_body = f'Start Date Has Been Changed to <b>{self.date_start.strftime("%m-%d-%Y")}</b>'
            self.message_post(body=message_body)

    task_type = fields.Selection(
        string='Task Type',
        selection=[
            ('development', 'Development'),
            ('bug', 'Bug'),
            ('cr', 'Change Request'),
            ('enhance', 'Enhancement'), ],
        default='bug', )

    criticality = fields.Selection([
        ('critical', 'Critical'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ], string="Criticality")


class ProjectTasks(models.Model):
    _inherit = 'res.users'

    # getting project task details for the the manager from the template
    def get_project_dtls(self):
        task_list = []
        si = 1
        for task in self.env['project.task'].search([('project_id.user_id', '=', self.id)]):
            task_list.append({'si': si,
                              'resource': task.user_ids[0].partner_id.name if len(task.user_ids) > 0 else "",
                              'project': task.project_id.name,
                              'task': task.name,
                              'dead_line': task.date_deadline if task.date_deadline else ""})
            si += 1
        return task_list

    # getting timesheet details for the the manager from the template
    def get_time_sheet_dtls(self):
        sheet_list = []
        si = 1
        for sheet in self.env['account.analytic.line'].search(
                [('project_id.user_id', '=', self.id), ('date', '=', (date.today()))]):
            sheet_list.append({'si': si,
                               'resource': sheet.task_id.user_ids[0].partner_id.name if len(
                                   sheet.task_id.user_ids) > 0 else "",
                               'project': sheet.project_id.name,
                               'task': sheet.task_id.name,
                               'description': sheet.name,
                               'duration': sheet.unit_amount, })
            si += 1
        return sheet_list
