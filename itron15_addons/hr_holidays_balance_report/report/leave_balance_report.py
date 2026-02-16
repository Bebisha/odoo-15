# -*- coding: utf-8 -*-
################################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2023-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU AFFERO
#    GENERAL PUBLIC LICENSE (AGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU AFFERO GENERAL PUBLIC LICENSE (AGPL v3) for more details.
#
#    You should have received a copy of the GNU AFFERO GENERAL PUBLIC LICENSE
#    (AGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
################################################################################

from odoo import models, fields, tools


class LeaveBalanceReport(models.Model):
    """Balance Leave Report model"""

    _name = 'report.balance.leave'
    _description = 'Leave Balance Report'
    _auto = False

    emp_id = fields.Many2one('hr.employee', string="Employee", readonly=True)
    gender = fields.Char(string='gender', readonly=True)
    department_id = fields.Many2one('hr.department', string='Department', readonly=True)
    country_id = fields.Many2one('res.country', string='Nationality', readonly=True)
    job_id = fields.Many2one('hr.job', string='Job', readonly=True)
    leave_type_id = fields.Many2one('hr.leave.type', string='Leave Type', readonly=True)
    allocated_days = fields.Integer('Allocated Balance')
    taken_days = fields.Integer('Taken Leaves')
    balance_days = fields.Integer('Remaining Balance')
    company_id = fields.Many2one('res.company', string="Company")
    date_from = fields.Date('Start Date', readonly=True)
    date_to = fields.Date('End Date', readonly=True)

    def init(self):
        """Loads report data"""
        tools.drop_view_if_exists(self._cr, 'report_balance_leave')
        self._cr.execute("""
            CREATE or REPLACE view report_balance_leave as (
            SELECT row_number() over(ORDER BY e.id) as id,
                e.id AS emp_id,
                e.gender as gender,
                e.country_id as country_id,
                e.department_id as department_id,
                e.job_id as job_id,
                lt.id AS leave_type_id,
                al.date_from as date_from,
                al.date_to as date_to,
                SUM(al.number_of_days) AS allocated_days,
                SUM(CASE WHEN l.state = 'validate' THEN l.number_of_days ELSE 0 END) AS taken_days,
                SUM(al.number_of_days) - SUM(CASE WHEN l.state = 'validate' THEN l.number_of_days ELSE 0 END) AS
                balance_days,
                e.company_id as company_id
            FROM
                hr_employee e
                JOIN hr_leave_allocation al ON al.employee_id = e.id
                JOIN hr_leave_type lt ON al.holiday_status_id = lt.id
                LEFT JOIN hr_leave l ON l.employee_id = e.id AND l.holiday_status_id = lt.id 
                AND l.date_from >= al.date_from 
                AND l.date_to <= al.date_to
            WHERE
                e.active = True
            GROUP BY
                e.id,
                lt.id,
                al.date_from,
                al.date_to
                )
            """)
