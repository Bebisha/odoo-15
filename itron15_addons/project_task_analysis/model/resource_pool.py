# -*- coding: utf-8 -*-

from datetime import datetime, date

from odoo import models, fields, tools, _, api, Command
from odoo.exceptions import ValidationError


class ProjectResourcePool(models.Model):
    _name = 'project.resource.pool'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Model for requesting resource in pool"

    name = fields.Char('Name', default=lambda self: _('New'), copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('send', 'Request Send'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('discuss', 'Discuss'),
    ], string='Status', default='draft', tracking=True)

    # employee_id = fields.Many2one('hr.employee', 'Employee', required=True)
    users_id = fields.Many2one('res.users', 'Requester', required=True, default=lambda self: self.env.user.id)
    engagement_model = fields.Selection([('resource_mnt', 'Resource Management'),
                                         ('bug_fixing', 'Bug Fixing'),
                                         ('documentation', 'Documentation'),
                                         ('development', 'Development'),
                                         ('add_support', 'Add Support'),
                                         ('testing', 'Testing')], string="Engagement Model", required=True)
    created_date = fields.Date('Created Date', default=fields.Date.context_today)
    period = fields.Many2one('kg.period', string="Period")
    user_ids = fields.Many2many('res.users', string='Assignees', required=True)
    res_user_ids = fields.Many2many('res.users', string='Assignees Relation', relation='res_user_rel',
                                    compute='compute_res_user')
    project_task_ids = fields.Many2many('project.task', string='Project Task', copy=False)
    project_id = fields.Many2one('project.project', 'Project', required=True)
    milestone_id = fields.Many2one('project.milestone', 'Milestone', required=True,
                                  )
    date_start = fields.Date('Start Date', default=fields.Date.context_today)
    date_end = fields.Date('End Date', required=True)
    task_ids = fields.One2many('resource.task.line', 'resource_pool_id', string='Task Lines')
    is_approve = fields.Boolean(default=False)
    is_reject = fields.Boolean()
    description = fields.Text("Imp Notes",
                              placeholder="eg:This is a special request for approval. We need this resource ASAP.")
    task_count = fields.Float('Tasks', default=0, compute='compute_task_count', copy=False)
    reject_res = fields.Html('Reject Reason')
    planned_hrs = fields.Float('Planned Hours', compute='compute_planned_hrs', default=0)
    extend_ = fields.Boolean(default=False)
    extend_count = fields.Integer(default=0)
    company_id = fields.Many2one(
        'res.company', string='Company', change_default=True,
        default=lambda self: self.env.company,
        required=False)

    # @api.onchange('planned_hrs')

    @api.depends('date_start', 'date_end')
    def compute_res_user(self):
        all_users = self.env['res.users'].search([])
        all_task = self.env['project.task'].search([('date_deadline', '>', self.date_start), ('is_closed', '=', False)])
        task_employees = all_task.mapped('user_ids')
        # for usr in all_users:
        #     task = self.env['project.task'].search([])

        # teams = self.env['project.team'].search([('is_resource_pool', '=', True)], limit=1)

        user_ids = all_users.ids
        users_list = []
        for rec in user_ids:
            if rec not in task_employees.ids:
                users_list.append(rec)
        self.res_user_ids = users_list

    @api.depends('task_ids')
    def compute_planned_hrs(self):
        if self.task_ids:
            for rec in self.task_ids:
                self.planned_hrs += rec.planned_hrs
        else:
            self.planned_hrs = 0

    def compute_task_count(self):
        """compute count Tasks"""
        for record in self:
            record.task_count = len(record.sudo().project_task_ids)

    @api.model_create_multi
    def create(self, vals_list):
        """ Create a sequence for the resource pool model """
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                sequence = self.env['ir.sequence'].next_by_code('rp.reference')
                vals['name'] = sequence
        return super().create(vals_list)

    @api.onchange('date_end', 'date_start')
    def onchange_end(self):
        """validation for dates"""
        if self.date_end:
            if self.date_end < self.date_start:
                raise ValidationError(_('The end date occurs before the start date.'))

    def send_mail(self):
        """Send email to approvers"""
        approval_ids = self.env['ir.config_parameter'].sudo().get_param('project_task_analysis.approval_ids')
        group_send_mail = []

        for config_rec in self.env['res.users'].browse(eval(approval_ids)):
            if config_rec.email:
                group_send_mail.append(config_rec.email)

        subject = _('Resource Allocation Request')

        # Fetch the task names and user names corresponding to the IDs
        task_names = str(
            ["<li>" + task.description + " - " + str(self.hour_format(task.planned_hrs)) + " hrs " + "</li>" for task in
             self.task_ids])
        cleaned_string = task_names.replace("[", "").replace("]", "").replace("', '", "").replace("'", "")
        user_names = [user.name for user in self.user_ids]

        # Create a bulleted list of task names and user names
        task_names_list = cleaned_string
        users_list = ", ".join(user_names)

        print("====", self.date_start, self.date_end)

        body = _(
            '''
            <p>Hi Sir/Madam,</p>
            <p>You have received a resource request for the project "<strong>%s</strong>" by <strong>%s</strong>. Here are the details:</p>
             <p><strong>Date: From %s to %s </strong></p>
            <p><strong>Resource:</strong> %s</p>
            <p><strong>Planned Hours:</strong> %s hours</p>
            <p><strong>Tasks:</strong><br/><ul>%s</ul></p>
            <p>%s</p>
            <p>Please review the details and take the necessary action by clicking on one of the options below:</p>
            '''
        ) % (
                   self.project_id.name,
                   self.users_id.name,
                   str(self.date_start),
                   str(self.date_end),
                   users_list,
                   self.hour_format(self.planned_hrs),
                   task_names_list,
                   self.description if self.description else ''
               )

        base_url = self.env['ir.config_parameter'].get_param('web.base.url')

        # approve_url = "{}/project_task_analysis/approve_task?record_id={}".format(base_url, self.id)
        # discuss_url = "{}/project_task_analysis/discuss_task?record_id={}".format(base_url, self.id)
        reject_url = "{}/web#id={}&view_type=form&model={}".format(base_url, self.id, self._name)

        html_content = """
            <div>
                <a href="{}">
                    <button style='padding:7px;background-color:#71639e;color:white;height:35px;border-radius:10px;'>
                        VIEW REQUEST
                    </button>
                </a>
            </div>
        """.format(reject_url)

        mail_values = {
            'subject': subject,
            'body_html': body + "<br/>" + html_content,
            'email_to': ', '.join(group_send_mail),
        }

        # Send the email
        self.env['mail.mail'].create(mail_values).send()

    def hour_format(self, hrs):
        hours = int(hrs)
        minutes = int((hrs - hours) * 60)
        formatted_hrs = f"{hours}:{minutes:02d}"
        return formatted_hrs

    def request_send(self):

        """button for request"""
        # if self.planned_hrs <= 0:
        #     raise ValidationError('Add planned hrs')
        # for rec in self.task_ids:
        #     if rec.planned_hrs <= 0:
        #         raise ValidationError('Add planned hrs')
        #     else:
        self.write({
            'state': 'send'
        })

        if self.state == 'send':
            self.send_mail()

    def button_approve(self):
        """button for approve"""

        team = self.env['project.team'].search([('employee_ids', 'in', self.user_ids.ids)])

        for rec in team:
            """to remove from  resource pool team"""
            if rec.is_resource_pool:
                for user in self.user_ids:
                    rec.write({'employee_ids': [Command.unlink(user.id)]})
        # c_team = self.project_id.project_team_id
        """to include project team"""
        odoo_team = self.env['project.team'].search([('is_odoo', '=', True)])
        if odoo_team and self.date_start == date.today():
            for user in self.user_ids:
                odoo_team.write({'employee_ids': [Command.link(user.id)]})
        if not odoo_team:
            raise ValidationError('Please create an odoo team !!')

        for rec in self.task_ids:
            """To create task"""
            if not rec.task_id:
                task = self.env['project.task'].sudo().create({
                    'name': rec.description,
                    'user_ids': [(6, 0, rec.resource_id.ids)],
                    'project_id': self.project_id.id,
                    'date_start': rec.start_date,
                    'date_deadline': rec.end_date if rec.end_date else datetime.now(),
                    'planned_hours': rec.planned_hrs,
                    'resource_id': self.id,
                    'milestone_ids': self.milestone_id.id,
                    'is_main_task': True,

                })
                rec.sudo().task_id |= task
                self.sudo().project_task_ids |= task
            else:
                rec.sudo().task_id.write({
                    'planned_hours': rec.planned_hrs,
                    'date_deadline': rec.end_date,
                })
        resource_pool_obj = self.env['project.team'].search([('is_resource_pool', '=', True)], limit=1)
        pool_lines = resource_pool_obj.pool_lines.filtered(lambda x: x.resource_id.id in self.user_ids.ids)
        resource_ids = pool_lines.mapped('resource_id').ids
        if resource_ids:
            team = self.env['project.team'].search([('employee_ids', 'in', resource_ids)])
            team.write({'employee_ids': [(3, resource_id) for resource_id in resource_ids]})
            odoo_obj = self.env['project.team'].search([('is_odoo', '=', True)], limit=1)
            odoo_obj.write({'employee_ids': [(4, resource_id) for resource_id in resource_ids]})
        pool_lines.unlink()
        for usr in self.user_ids:
            task_line = self.task_ids.filtered(lambda x: x.resource_id.id == usr.id)
            print(task_line)
            if task_line:
                min_date = min(task_line.mapped('start_date'))
                max_date = max(task_line.mapped('end_date'))
                val = {
                    'team_id': resource_pool_obj.id,
                    'resource_id': usr.id,
                    'project_id': self.project_id.id,
                    'team_lead_id': self.project_id.user_id.id,
                    'engagement_model': self.engagement_model,
                    'period': self.period.id,
                    'start_date': min_date,
                    'end_date': max_date,
                    'planned_hrs': self.planned_hrs,
                    'comments': self.description,
                }
                self.env['kg.resource.allocation'].create(val)

        self.write({
            # 'is_approve': True,
            'state': 'approve',
            'extend_': False
        })
        # self.send_mail()

    def button_discuss(self):
        self.write({
            'state': 'discuss'
        })

    def button_confirm(self):
        self.write({
            'state': 'confirm'
        })

    def button_reject(self):
        """button for reject wizard"""
        # wizard = self.env['project.reject.reason'].create({'resource_id': self.id})
        return {
            'name': _('Reject  Wizard'),
            'type': 'ir.actions.act_window',
            'res_model': 'project.reject.reason',
            'view_mode': 'form',
            'context': {'default_resource_id': self.id},
            'target': 'new',
        }

    def view_resource_pool(self):
        resource_pool_obj = self.env['project.team'].search([('is_resource_pool', '=', True)], limit=1)
        return {
            'name': _('View Resource'),
            'type': 'ir.actions.act_window',
            'res_model': 'project.team',
            'view_mode': 'form',
            'view_id': [self.env.ref('project_task_analysis.project_team_view_resource_pool').id],
            'res_id': resource_pool_obj.id,
            'target': 'current',
        }

    def button_extend(self):
        """button for reject wizard"""
        # wizard = self.env['extended.resource'].create({'resource_id': self.id})
        # if self.extend_count >= 3:
        #     raise ValidationError('You cannot extend this request further. You can create new request and send it for approval !')

        return {
            'name': _('Resource Allocation Extension'),
            'type': 'ir.actions.act_window',
            'res_model': 'extended.resource',
            'view_mode': 'form',
            'context': {'default_resource_id': self.id},
            # 'res_id': wizard.id,
            'target': 'new',
        }

    # def action_resource_allocation(self):
    #     resource_pool_obj = self.env['project.team'].search([('is_resource_pool', '=', True)], limit=1)
    #     allocation_lines = resource_pool_obj.allocation_lines.filtered(lambda x: x.end_date < date.today())
    #     resource_ids = allocation_lines.mapped('resource_id').ids
    #     if resource_ids:
    #         team = self.env['project.team'].search([('employee_ids', 'in', resource_ids)])
    #         team.write({'employee_ids': [(3, resource_id) for resource_id in resource_ids]})
    #         resource_pool_obj.write({'employee_ids': [(4, resource_id) for resource_id in resource_ids]})
    #
    #     for aln in allocation_lines:
    #         val = {
    #             'team_id': resource_pool_obj.id,
    #             'resource_id': aln.resource_id.id,
    #         }
    #         self.env['resource.pool'].create(val)
    #     allocation_lines.unlink()

    def action_resource_allocation(self):
        resource_pool_obj = self.env['project.team'].search([('is_resource_pool', '=', True)], limit=1)
        print(resource_pool_obj, "resource_pool_obj")
        allocation_lines = resource_pool_obj.allocation_lines.filtered(
            lambda x: x.end_date and x.end_date < date.today()
        )
        print("Filtered allocation_lines", allocation_lines)
        resource_ids = allocation_lines.mapped('resource_id').ids
        if resource_ids:
            team = self.env['project.team'].search([('employee_ids', 'in', resource_ids)])
            if team:
                team.write({'employee_ids': [(3, resource_id) for resource_id in resource_ids]})
            resource_pool_obj.write({'employee_ids': [(4, resource_id) for resource_id in resource_ids]})
        for aln in allocation_lines:
            val = {
                'team_id': resource_pool_obj.id,
                'resource_id': aln.resource_id.id,
            }
            self.env['resource.pool'].create(val)
        allocation_lines.unlink()

    def action_task_end_date_over(self):
        """action for schedule action for ending date"""
        resource = self.env['project.resource.pool'].search([('date_end', '=', date.today())])
        resource_start = self.env['project.resource.pool'].search([('date_start', '=', date.today())])
        for rec in resource:
            team = self.env['project.team'].search([('employee_ids', 'in', rec.user_ids.ids)])
            resource_team = self.env['project.team'].search([('is_resource_pool', '=', True)])
            team.write({'employee_ids': [Command.unlink(rec.user_ids.ids)]})
            if resource_team:
                resource_team.write({'employee_ids': [Command.link(rec.user_ids.ids)]})

            subject = _('Resource Requisition Date Ended for : %s') % rec.user_ids.name
            body = _('Resource Requisition Date Ended for : %s') % rec.user_ids.name

            mail_values = {
                'subject': subject,
                'body_html': body,
                'email_to': rec.users_id.email,
            }
            rec.env['mail.mail'].create(mail_values).send()
        for rec in resource_start:
            team = self.env['project.team'].search([('employee_ids', 'in', rec.users_id.id)])
            odoo_team = self.env['project.team'].search([('is_odoo', '=', True)])
            team.write({'employee_ids': [Command.unlink(rec.users_id.id)]})
            if odoo_team:
                odoo_team.write({'employee_ids': [Command.link(rec.users_id.id)]})

    def show_task(self):
        """show tasks"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tasks',
            'view_mode': 'tree,form',  # Specify view modes as a list
            'res_model': 'project.task',
            'domain': [('id', 'in', self.sudo().project_task_ids.ids)],
            # 'context': {'create': False}  # Context should be a dictionary
        }

    def request_again(self):
        """Request Again Button"""
        self.write({
            'state': 'draft'
        })


class ProjectResourceTaskLine(models.Model):
    _name = 'resource.task.line'
    """Model for resource pool task line"""

    resource_pool_id = fields.Many2one('project.resource.pool')
    resource_id = fields.Many2one('res.users', string="Resource")
    description = fields.Char('Task Description')
    start_date = fields.Date('Start Date', default=fields.Date.context_today)
    end_date = fields.Date('End Date')
    planned_hrs = fields.Float('Planned hours', required=True)
    task_id = fields.Many2one('project.task')
    extend_hrs = fields.Float('Extend Hrs')
    extended_id = fields.Many2one('extended.resource')
    ext_bool = fields.Boolean(default=False)

    @api.onchange('end_date')
    def validation_date(self):
        if self.end_date and self.start_date:
            if self.end_date < self.start_date:
                raise ValidationError('End date is less than Start date')
            if self.resource_pool_id.date_end:
                if self.end_date > self.resource_pool_id.date_end:
                    raise ValidationError('End date is greater than Allocation date')
