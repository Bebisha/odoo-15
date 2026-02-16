# -*- coding: utf-8 -*-

from odoo import api, models, fields, tools, _
from datetime import date


class ResourseTaskStatus(models.Model):
    _name = 'res.task.status'
    _order = "stage desc"
    _rec_name = 'task_id'

    project_id = fields.Many2one('project.project', string='Project', readonly=True,store=True)
    milestone_id = fields.Many2one('project.milestone', string='Milestone', readonly=True,store=True)
    task_id = fields.Many2one('project.task', readonly=True,store=True)
    user_id = fields.Many2one('res.users', readonly=True,store=True)
    team_id = fields.Many2one('project.team', readonly=True,store=True)
    criticality = fields.Char( readonly=True,store=True)
    task_type = fields.Char( readonly=True,store=True)
    date_start = fields.Date(string='Start Date', readonly=True,store=True)
    date_deadline = fields.Date( readonly=True,store=True)
    open = fields.Integer(readonly=True,store=True)
    today = fields.Integer(readonly=True,store=True)
    over_due = fields.Integer(readonly=True,store=True)
    closed = fields.Integer(readonly=True,store=True)
    held = fields.Integer(readonly=True,store=True)
    planned_hrs = fields.Float(readonly=True,store=True)
    fixed = fields.Integer(readonly=True,store=True)
    pending_tot = fields.Integer(string='Pending Total', readonly=True,store=True)
    total = fields.Integer(readonly=True,store=True)
    stage = fields.Selection(
        [('Today', 'Today'), ('Open', 'Open'), ('Overdue', 'Overdue'), ('Held', 'Held'), ('Fixed', 'Fixed')], 'Stage', readonly=True,store=True)

    def load_task_details(self):
        teams = self.env['project.team'].search([])
        domain_list = []
        today = date.today()
        for team in teams:
            for emp in team.employee_ids:
                emp_tasks = self.env['project.task'].search(
                    [('user_ids', '=', emp.id), ('stage_id.is_closed', '!=', True),('is_main_task','=',False)])
                for task in emp_tasks:
                    stage = ''
                    open = 0
                    t_day = 0
                    over_due = 0
                    pending_tot = 0
                    fixed = 0
                    held = 0
                    total = 0
                    pending_tot = 0
                    st = task.stage_id
                    if (st.is_open or st.is_progress) and task.date_deadline == today:
                        stage = 'Today'
                        t_day = 1
                    elif (st.is_open or st.is_progress) and task.date_deadline < today:
                        over_due = 1
                        stage = 'Overdue'
                    elif (st.is_open or st.is_progress) and task.date_deadline > today:
                        open = 1
                        stage = 'Open'
                    elif st.is_hold:
                        held = 1
                        stage = 'Held'
                    elif st.is_fixed:
                        fixed = 1
                        stage = 'Fixed'
                    if t_day == 1 or over_due == 1 or open == 1:
                        pending_tot = 1
                    if st.is_open or st.is_hold or st.is_fixed or st.is_progress:
                        total = 1
                    record = self.env['res.task.status'].create(
                        {'user_id': emp.id, 'team_id': team.id, 'project_id': task.project_id.id,
                         'open': open, 'today': t_day, 'over_due': over_due,
                         'held': held, 'total': total, 'pending_tot': pending_tot, 'fixed': fixed,
                         'task_id': task.id, 'task_type': task.task_type, 'date_start': task.date_start,
                         'date_deadline': task.date_deadline, 'criticality': task.criticality,
                         'milestone_id': task.milestone_ids.id,'planned_hrs':task.planned_hours,
                         'stage': stage
                         })
                    domain_list.append(record.id)
                if not emp_tasks:
                    record = self.env['res.task.status'].create(
                        {'user_id': emp.id, 'team_id': team.id, 'project_id': False,
                         'open': 0, 'today': 0, 'over_due': 0,
                         'held': 0, 'total': 0, 'pending_tot': 0, 'fixed': 0,
                         'task_id': False, 'task_type': False, 'date_start': False,
                         'date_deadline': False, 'criticality': False,'planned_hrs':False,
                         'milestone_id': False,
                         'stage': False
                         })
                    domain_list.append(record.id)
        emp_tasks = self.env['project.task'].search(
            [('user_ids', '=', False), ('stage_id.is_closed', '!=', True),('is_main_task','=',False)])
        print("emp_tasks--->>", emp_tasks)
        for task in emp_tasks:
            stage = ''
            open = 0
            t_day = 0
            over_due = 0
            pending_tot = 0
            fixed = 0
            held = 0
            total = 0
            pending_tot = 0
            st = task.stage_id
            if (st.is_open or st.is_progress) and task.date_deadline == today:
                stage = 'Today'
                t_day = 1
            elif (st.is_open or st.is_progress) and task.date_deadline < today:
                over_due = 1
                stage = 'Overdue'
            elif (st.is_open or st.is_progress) and task.date_deadline > today:
                open = 1
                stage = 'Open'
            elif st.is_hold:
                held = 1
                stage = 'Held'
            elif st.is_fixed:
                fixed = 1
                stage = 'Fixed'
            if t_day == 1 or over_due == 1 or open == 1:
                pending_tot = 1
            if st.is_open or st.is_hold or st.is_fixed or st.is_progress:
                total = 1
            record = self.env['res.task.status'].create(
                {'user_id': False, 'team_id': False, 'project_id': task.project_id.id,
                 'open': open, 'today': t_day, 'over_due': over_due,
                 'held': held, 'total': total, 'pending_tot': pending_tot, 'fixed': fixed,
                 'task_id': task.id, 'task_type': task.task_type, 'date_start': task.date_start,
                 'date_deadline': task.date_deadline, 'criticality': task.criticality,
                 'milestone_id': task.milestone_ids.id,'planned_hrs':task.planned_hours,
                 'stage': stage
                 })
            domain_list.append(record.id)
        return {
            'name': _('Task Report'),
            'view_type': 'form',
            'view_mode': 'pivot,tree',
            'domain': [('id', 'in', domain_list)],
            'context': {'search_default_groupby_team_id': 1, 'search_default_groupby_usr': 1, },
            'res_model': 'res.task.status',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }
