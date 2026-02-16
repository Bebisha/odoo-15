# -*- coding: utf-8 -*-

from odoo import models, api, fields
from datetime import datetime


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    employee_no = fields.Char('Employee Number', default='New')
    date_joining = fields.Date('Date of Joining')

    def send_birthday_wish(self):
        today_date = datetime.today().date()
        for employee in self.env['hr.employee'].search([]):
            if employee.birthday:
                if today_date.day == employee.birthday.day and today_date.month == employee.birthday.month:
                    template_id = self.env.ref('kg_hr_employee.email_birthday_wishes_employee_template')
                    template_id.send_mail(employee.id, force_send=True)
        for employee in self.env['hr.employee'].search([]):
            if employee.first_contract_date:
                if today_date.day == employee.first_contract_date.day and today_date.month == employee.first_contract_date.month:
                    template_id = self.env.ref('kg_hr_employee.email_work_anniversary_notification_template')
                    template_id.send_mail(employee.id, force_send=True)

    @api.model
    def create(self, vals):
        if vals.get('company_id'):
            company_obj = self.env['res.company'].browse(vals.get('company_id'))
            if vals.get('employee_no', 'New') == 'New':
                vals['employee_no'] = company_obj.employee_sequence_id.next_by_id()
            result = super(HrEmployee, self).create(vals)
        return result


class HrEmployeePublic(models.Model):
    _inherit = 'hr.employee.public'

    employee_no = fields.Char('Employee Number', default='New')
    date_joining = fields.Date('Date of Joining')



class RecCompany(models.Model):
    _inherit = 'res.company'

    employee_sequence_id = fields.Many2one('ir.sequence', 'Employee sequence', help='sequence for employee creation')
