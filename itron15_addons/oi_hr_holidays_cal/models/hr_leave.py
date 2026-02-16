'''
Created on Jan 27, 2019

@author: Zuhair Hammadi
'''
from odoo import models, api
from odoo.addons.resource.models.resource import HOURS_PER_DAY

class HolidaysRequest(models.Model):
    _inherit = "hr.leave"
    
    def _get_number_of_days(self, date_from, date_to, employee_id):
        if self.holiday_status_id.calc_type=='calendar':
            days = (date_to - date_from).days + 1
            return {'days' : days, 'hours' : HOURS_PER_DAY * days}
        return super(HolidaysRequest, self)._get_number_of_days(date_from, date_to, employee_id)

#     @api.onchange('holiday_status_id')
#     def _onchange_holiday_status_id(self):
#         super(HolidaysRequest, self)._onchange_holiday_status_id()
#         self._onchange_leave_dates()