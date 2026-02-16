# -*- coding: utf-8 -*-
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import time
from odoo.tools import float_is_zero
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_repr


class CustomervendorStatementWizard(models.TransientModel):
    """Customer vendor Statement wizard."""

    _name = 'customer.vendor.statement.wizard'
    _inherit = "account.common.report"
    _description = 'Statement Wizard'


    @api.onchange('currency_id')
    def get_data(self):
        for data in self:
            context = dict(self._context or {})
            active_id = context.get('active_id', False)
            data.currency_rate = data.currency_id.rate

    change_currency_rate = fields.Boolean(string='Change Currency', default=False)
    currency_id = fields.Many2one('res.currency', string="Currency",default=lambda self: self.env.company.currency_id.id)
    new_currency_id = fields.Many2one('res.currency', string="Currency",default=lambda self: self.env.company.currency_id.id)
    currency_id_new = fields.Char(string="Currency Symbol",related="company_id.currency_id.symbol")
    currency_symbol = fields.Char(string="Currency Symbol",related="company_id.currency_id.symbol")
    currency_new_symbol = fields.Char(string="Currency Symbol",related="new_currency_id.symbol")
    currency_rate = fields.Float("Currency Rate")

    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id, string='Company')
    partner_id = fields.Many2one(comodel_name='res.partner',string='Partner',domain=[('parent_id', '=', False)],)
    date_start = fields.Date(required=True,default=date.today().strftime('%Y-01-01'))
    date_from = fields.Date(default=lambda *a: time.strftime('%Y-%m-%d'))
    date_end = fields.Date(required=True,default=fields.Date.to_string(date.today()))

    show_aging_buckets = fields.Boolean(string='Include Aging Buckets',default=True)
    filter_partners_non_due = fields.Boolean(string='Don\'t show partners with no due entries', default=False)

    statement_type = fields.Selection([('statement', 'Statement'),
                              ('overdue', 'Overdue')],
                             'Report Type', default="statement", required=True
                             )
    account_type = fields.Selection([('receivable', 'Receivable'),
                              ('payable', 'Payable'),
                              ('receivable_and_payable', 'Receivable and Payable')],
                             'Account Type', default="receivable", required=True
                             )
    partner_type = fields.Selection([('customer', 'Customer'),
                              ('vendor', 'Vendor')],
                             'Account Type', default="customer", required=True
                             )
    period_length = fields.Integer(string='Period Length (days)', required=True, default=30)


    def _print_report(self, data):
        res = {}
        data = {
            'model': 'customer.vendor.statement.wizard',
            'form': self.read()[0]
        }
        print(data)
        data['form'].update(self.read(['period_length'])[0])
        period_length = 30
        period_length = data['form']['period_length']
        if period_length <= 0:
            raise UserError(_('You must set a period length greater than 0.'))
        if not data['form']['date_from']:
            raise UserError(_('You must set a start date.'))

        start = data['form']['date_from']

        for i in range(5)[::-1]:
            stop = start - relativedelta(days=period_length - 1)
            res[str(i)] = {
                'name': (i != 0 and (
                            str((5 - (i + 1)) * period_length) + '-' + str(
                        (5 - i) * period_length)) or (
                                     '+' + str(4 * period_length))),
                'stop': start.strftime('%Y-%m-%d'),
                'start': (i != 0 and stop.strftime('%Y-%m-%d') or False),
            }
            start = stop - relativedelta(days=1)
        data['form'].update(res)

        partner_id  = self.partner_id.id
        print(partner_id)

        for i in range(5)[::-1]:
            stop = start - relativedelta(days=30 - 1)
            res[str(i)] = {
                'name': (i != 0 and (str((5-(i+1)) * 30) + '-' + str((5-i) * 30)) or ('+'+str(4 * 30))),
                'stop': start.strftime('%Y-%m-%d'),
                'start': (i != 0 and stop.strftime('%Y-%m-%d') or False),
            }
            start = stop - relativedelta(days=1)
        data['form'].update(res)
        # pdc_ids = self.env['pdc.wizard'].search([('partner_id', '=', self.partner_id.id),('state', 'not in', ['draft','done','cancel'])],order='payment_date asc')
        pdc_ids = self.env['account.payment'].search([('partner_id', '=', self.partner_id.id),('state', '=', 'draft')],order='date asc')
        to_date = data['form']['date_end']

        pdc_ids_list = []
        price_subtotal_total = 0
        for pdc in pdc_ids:
            print('zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz',pdc.journal_id.name)
            # amount = float_repr(pdc.payment_amount, self.currency_id.decimal_places if self.currency_id else 2)
            amount = float_repr(pdc.amount, self.currency_id.decimal_places if self.currency_id else 2)
            vals = {
                'name': pdc.name,
                # 'bill_ref': pdc.memo,
                'bill_ref': pdc.ref,
                # 'pdc_cheque_number': pdc.reference,
                'pdc_cheque_number': False,
                # 'pdc_cheque_date': pdc.due_date,
                'pdc_cheque_date': False,
                'pdc_cheque_date': pdc.date,
                'date': pdc.date,
                'journal_id': pdc.journal_id.name or '',
                'pdc_bank_id': pdc.journal_id.bank_id.name or '',
                'price_subtotal': float(amount),
                'currency': self.currency_id.symbol,
            }
            # price_subtotal_total = price_subtotal_total + pdc.payment_amount
            price_subtotal_total = price_subtotal_total + pdc.amount
            pdc_ids_list.append(vals)

        data['pdc_ids'] = pdc_ids_list
        if type == 'payable' or type == 'receivable':
            appointments = self.env['account.move.line'].search([('partner_id', '=',  self.partner_id.id),('date','<=',to_date),
                                                                 ('account_id.internal_type','=',type),('move_id.state','=','posted')],order='date asc')
            data['bal_total'] = sum(each1.balance for each1 in appointments) - sum(each2.payment_amount for each2 in pdc_ids)

        if type == 'receivable_and_payable':
            appointments = self.env['account.move.line'].search([('partner_id', '=', self.partner_id.id),('date','<=',to_date),
                                                                 ('account_id.internal_type','in' ,('payable','receivable')),('move_id.state', '=', 'posted')],order='date asc')
            data['bal_total'] = sum(each1.balance for each1 in appointments) - sum(each2.payment_amount for each2 in pdc_ids)


        return self.env.ref('partner_statements.action_print_partner_statement').with_context(landscape=False).report_action(self, data=data)


    # def print_report(self):
    #     res = {}
    #     data = self.pre_print_report()
    #     start = data['form']['date_from']
    #     for i in range(5)[::-1]:
    #         stop = start - relativedelta(days=30 - 1)
    #         res[str(i)] = {
    #             'name': (i != 0 and (str((5 - (i + 1)) * 30) + '-' + str((5 - i) * 30)) or (
    #                         '+' + str(4 * 30))),
    #             'stop': start.strftime('%Y-%m-%d'),
    #             'start': (i != 0 and stop.strftime('%Y-%m-%d') or False),
    #         }
    #         start = stop - relativedelta(days=1)
    #     data['form'].update(res)
    #     debit_total = 0
    #     credit_total = 0
    #     balance_total = 0
    #     price_subtotal_total = 0
    #     if self.statement_type == 'statement':
    #         if self.change_currency_rate == False:
    #             self.ensure_one()
    #             data = {
    #                 'model': 'customer.vendor.statement.wizard',
    #                 'form': self.read()[0]
    #             }
    #             if self.partner_id:
    #                 to_date = data['form']['date_end']
    #                 type = data['form']['account_type']
    #                 if type == 'payable' or type == 'receivable':
    #                     appointments = self.env['account.move.line'].search([('partner_id', '=',  self.partner_id.id),('date','<=',to_date),
    #                                                                          ('account_id.internal_type','=',type),('move_id.state','=','posted')],order='date asc')
    #                     opening_credit = opening_debit = 0
    #                     opening_balance = opening_debit - opening_credit
    #
    #                 if type == 'receivable_and_payable':
    #                     appointments = self.env['account.move.line'].search([('partner_id', '=', self.partner_id.id),('date','<=',to_date),
    #                                                                          ('account_id.internal_type','in' ,('payable','receivable')),('move_id.state', '=', 'posted')],order='date asc')
    #                     pdc_ids = self.env['pdc.wizard'].search([('partner_id', '=', self.partner_id.id),('state', 'not in', ['draft','done','cancel'])],order='payment_date asc')
    #
    #                     opening_credit = opening_debit = 0
    #
    #                     opening_balance = opening_debit - opening_credit
    #
    #             pdc_ids_list = []
    #             for pdc in pdc_ids:
    #                 amount = float_repr(pdc.payment_amount, self.currency_id.decimal_places if self.currency_id else 2)
    #                 vals = {
    #                     'name': pdc.name,
    #                     'bill_ref': pdc.memo,
    #                     'pdc_cheque_number': pdc.reference,
    #                     'pdc_cheque_date': pdc.due_date,
    #                     'date': pdc.payment_date,
    #                     'pdc_bank_id': pdc.journal_id.name or '',
    #                     'price_subtotal': amount,
    #                     'currency': self.currency_id.symbol,
    #                 }
    #                 price_subtotal_total = price_subtotal_total + pdc.payment_amount
    #                 pdc_ids_list.append(vals)
    #
    #             appointment_list = []
    #             balance1 = opening_balance
    #             for app in appointments:
    #                 balance1 = balance1 + (app.debit - app.credit)
    #                 balance2 = (app.debit - app.credit)
    #                 balance = float_repr(balance1, self.currency_id.decimal_places if self.currency_id else 2)
    #                 debit = float_repr(app.debit, self.currency_id.decimal_places if self.currency_id else 2)
    #                 credit = float_repr(app.credit, self.currency_id.decimal_places if self.currency_id else 2)
    #                 vals = {
    #                     'name': app.move_id.name,
    #                     # 'invoice_origin': app.invoice_origin,
    #                     # 'sale_id': app.move_id.sale_id.name,
    #                     'purchase_id': app.move_id.purchase_id.name,
    #                     'bill_ref': app.move_id.ref,
    #
    #                     'debit': debit,
    #                     'credit': credit,
    #                     'balance': balance,
    #                     'date': app.date,
    #                     'due_date': app.date_maturity,
    #                     'currency': self.currency_id.symbol,
    #                 }
    #                 debit_total = debit_total + app.debit
    #                 credit_total = credit_total + app.credit
    #                 balance_total = balance_total + balance2
    #                 appointment_list.append(vals)
    #
    #             date_from = data['form']['date_start']
    #             account_type = ['payable', 'receivable']
    #             movelines, total, dummy = self._get_partner_move_lines(account_type, [self.partner_id.id],
    #                                                                    date_from,'posted',30)
    #             data['appointments'] = appointment_list
    #             data['pdc_ids'] = pdc_ids_list
    #
    #             data['opening_debit'] = float_repr(opening_debit, self.currency_id.decimal_places if self.currency_id else 2)
    #             data['opening_credit'] = float_repr(opening_credit, self.currency_id.decimal_places if self.currency_id else 2)
    #             data['opening_balance'] = float_repr(opening_balance, self.currency_id.decimal_places if self.currency_id else 2)
    #
    #             data['price_subtotal_total'] = float_repr(price_subtotal_total, self.currency_id.decimal_places if self.currency_id else 2)
    #             data['debit_total'] = float_repr((debit_total + opening_debit), self.currency_id.decimal_places if self.currency_id else 2)
    #             data['credit_total'] = float_repr((credit_total + opening_credit), self.currency_id.decimal_places if self.currency_id else 2)
    #             data['balance_total'] = float_repr((balance_total + opening_balance), self.currency_id.decimal_places if self.currency_id else 2)
    #
    #             data['partner_id'] = self.partner_id.name
    #             data['ref'] = self.partner_id.ref
    #             data['date_now'] = date.today()
    #             data['date_end'] = self.date_end
    #             data['currency'] = self.currency_id.symbol
    #             data['account_type'] = self.account_type
    #             data['statement_type'] = self.statement_type
    #             data['get_partner_lines'] = movelines
    #             data['get_direction'] = total
    #
    #             return self.env.ref('partner_statements.action_print_partner_statement').with_context(landscape=False).report_action(self,data = data)

