# See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def get_remaining_credit(self):
        moveline_obj = self.env['account.move.line']
        sale_obj = self.env['sale.order']
        movelines = moveline_obj.search(
            [('partner_id', '=', self.id),
             ('account_id.user_type_id.name', 'in',
              ['Receivable', 'Payable']),
             ('parent_state', '!=', 'cancel')]
        )
        confirm_sale_order = sale_obj.search(
            [('partner_id', '=', self.id),
             ('state', '=', 'sale'),
             ('invoice_status', '!=', 'invoiced')])
        debit, credit = 0.0, 0.0
        amount_total = 0.0
        for status in confirm_sale_order:
            amount_total += status.amount_total
        for line in movelines:
            credit += line.credit
            debit += line.debit
        partner_credit_limit = (debit + amount_total) - credit
        available_credit_limit = round(
            self.credit_limit - partner_credit_limit, 2)
        self.remaining_credit = available_credit_limit


    over_credit = fields.Boolean('Allow Over Credit?')
    over_due = fields.Boolean('Allow Over Due?', default=False)
    warning_limit = fields.Float()
    remaining_credit =fields.Float(compute=get_remaining_credit)
    days_date = fields.Date()
