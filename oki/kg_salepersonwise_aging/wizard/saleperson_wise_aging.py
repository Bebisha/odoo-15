import time
from odoo.tools import float_is_zero
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class SalepersonwiseWizard(models.TransientModel):
    """Sales person wise wizard."""

    _name = 'salesperson.aging.wizard'
    _inherit = "account.common.report"
    _description = 'Aging'

    currency_id = fields.Many2one('res.currency', string="Currency",default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id, string='Company')
    date_start = fields.Date(required=True,default=date.today().strftime('%Y-01-01'))
    date_from = fields.Date(default=lambda *a: time.strftime('%Y-%m-%d'))
    date_end = fields.Date(required=True,default=fields.Date.to_string(date.today()))
    period_length = fields.Integer(string='Period Length (days)', required=True, default=30)
    sales_person = fields.Many2one('res.users')
    is_detailed = fields.Boolean(default=False)

    def _print_report(self, data):
        res = {}
        data = {
            'model': 'salesperson.aging.wizard',
            'form': self.read()[0]
        }
        data['form'].update(self.read(['period_length'])[0])
        period_length = data['form']['period_length']
        print("period_length----------->>",period_length)
        if period_length <= 0:
            raise UserError(_('You must set a period length greater than 0.'))
        if not data['form']['date_from']:
            raise UserError(_('You must set a start date.'))
        start = data['form']['date_from']
        # print("date from----------->>", start)

        # for i in range(5)[::-1]:
        #     stop = start - relativedelta(days=period_length - 1)
        #     res[str(i)] = {
        #         'name': (i != 0 and (
        #                     str((5 - (i + 1)) * period_length) + '-' + str(
        #                 (5 - i) * period_length)) or (
        #                              '+' + str(4 * period_length))),
        #         'stop': start.strftime('%Y-%m-%d'),
        #         'start': (i != 0 and stop.strftime('%Y-%m-%d') or False),
        #     }
        #     start = stop - relativedelta(days=1)
        # print("res----------->>>1",res)
        # data['form'].update(res)
        # for i in range(5)[::-1]:
        #     stop = start - relativedelta(days=30 - 1)
        #     res[str(i)] = {
        #         'name': (i != 0 and (str((5-(i+1)) * 30) + '-' + str((5-i) * 30)) or ('+'+str(4 * 30))),
        #         'stop': start.strftime('%Y-%m-%d'),
        #         'start': (i != 0 and stop.strftime('%Y-%m-%d') or False),
        #     }
        #     start = stop - relativedelta(days=1)
        # print("res----------->>>2",res)
        # data['form'].update(res)


        print(data)
        return self.env.ref('kg_salepersonwise_aging.action_sale_aging_report').with_context(
            landscape=False).report_action(self, data=data)
