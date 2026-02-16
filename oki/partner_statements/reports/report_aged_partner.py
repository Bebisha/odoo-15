# -*- coding: utf-8 -*-

import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, float_repr, image_data_uri
from datetime import datetime,date
from dateutil.relativedelta import relativedelta


class ReportAgedPartnerBalance(models.AbstractModel):
    _name = 'report.partner_statements.vendor_statement_documents'
    _description = 'Partner statement Report'

    def get_remaining_credit(self,date_end,partner_id):
        moveline_obj = self.env['account.move.line']
        sale_obj = self.env['sale.order']
        print("date_end--->>",date_end)
        movelines = moveline_obj.search(
            [('partner_id', '=', partner_id.id),
             ('account_id.user_type_id.name', 'in',
              ['Receivable', 'Payable']),
             ('parent_state', '!=', 'cancel'),('move_id.invoice_date', '<=',date_end)]
        )
        confirm_sale_order = sale_obj.search(
            [('partner_id', '=', partner_id.id),
             ('state', '=', 'sale'),
             ('invoice_status', '!=', 'invoiced'),('date_order', '<=',date_end)])
        debit, credit = 0.0, 0.0
        amount_total = 0.0
        for status in confirm_sale_order:
            amount_total += status.amount_total
        for line in movelines:
            credit += line.credit
            debit += line.debit
        partner_credit_limit = (debit + amount_total) - credit
        available_credit_limit = round(
            partner_id.credit_limit - partner_credit_limit, 2)
        return available_credit_limit



    def get_partner_details(self,partner_id,date_end):
        partner = self.env['res.partner'].search([('id','=',partner_id)])
        move = self.env['account.move'].search([('partner_id', '=', partner_id),('move_type', '=', 'out_invoice'),('invoice_date_due', '>',date_end)],order ='invoice_date_due asc')
        date_due =False
        remaining_days = 0
        if len(move) > 0:
            date_due = move[0].invoice_date_due
        if date_due:
            remaining_days = date_due-date_end
        pdc = partner.pdc_terms
        print(pdc)
        if pdc:
            if '_' in pdc:
                pdc_terms = pdc.replace("_", " ")
                pdc_terms = pdc_terms.capitalize()
            else:
                pdc_terms = pdc.upper()
        else:
            pdc_terms ='-'
        if partner.credit_limit != 0.0:
            remaining_credit = self.get_remaining_credit(date_end,partner)
        else:
            remaining_credit = 0
        print("remaining_days---->>",remaining_days)
        partner_details ={'credit_limit':partner.credit_limit,'no_days':remaining_days,'pdc_terms':pdc_terms,'remaining_credit':remaining_credit}
        return partner_details

    def _get_partner_move_lines(self, account_type, partner_ids,
                                date_from, target_move,data, period_length):
        # This method can receive the context key 'include_nullified_amount' {Boolean}
        # Do an invoice and a payment and unreconcile. The amount will be nullified
        # By default, the partner wouldn't appear in this report.
        # The context key allow it to appear
        # In case of a period_length of 30 days as of 2019-02-08, we want the following periods:
        # Name       Stop         Start
        # 1 - 30   : 2019-02-07 - 2019-01-09
        # 31 - 60  : 2019-01-08 - 2018-12-10
        # 61 - 90  : 2018-12-09 - 2018-11-10
        # 91 - 120 : 2018-11-09 - 2018-10-11
        # +120     : 2018-10-10
        periods = {}
        start = datetime.strptime(date_from, "%Y-%m-%d")
        date_from = datetime.strptime(date_from, "%Y-%m-%d").date()
        for i in range(5)[::-1]:
            stop = start - relativedelta(days=period_length)
            period_name = str((5-(i+1)) * period_length + 1) + '-' + str((5-i) * period_length)
            period_stop = (start - relativedelta(days=1)).strftime('%Y-%m-%d')
            if i == 0:
                period_name = '+' + str(4 * period_length)
            periods[str(i)] = {
                'name': period_name,
                'stop': period_stop,
                'start': (i!=0 and stop.strftime('%Y-%m-%d') or False),
            }
            # start = stop
            start = stop - relativedelta(days=1)
        data.update(periods)

        res = []
        total = []
        cr = self.env.cr
        user_company = self.env.user.company_id
        user_currency = user_company.currency_id
        ResCurrency = self.env['res.currency'].with_context(date=date_from)
        company_ids = self._context.get('company_ids') or [user_company.id]
        move_state = ['draft', 'posted']
        if target_move == 'posted':
            move_state = ['posted']
        arg_list = (tuple(move_state), tuple(account_type))
        bank_cash_journal = self.env['account.journal'].search([('type','=','bank')]).ids
        bank_ids = tuple(bank_cash_journal)
        #build the reconciliation clause to see what partner needs to be printed
        reconciliation_clause = '(l.reconciled IS FALSE)'
        cr.execute('SELECT debit_move_id, credit_move_id FROM account_partial_reconcile where max_date > %s', (date_from,))
        reconciled_after_date = []
        for row in cr.fetchall():
            reconciled_after_date += [row[0], row[1]]
        if reconciled_after_date:
            reconciliation_clause = '(l.reconciled IS FALSE OR l.id IN %s)'
            arg_list += (tuple(reconciled_after_date),)
        arg_list += (date_from, tuple(company_ids))
        query = '''
            SELECT DISTINCT l.partner_id, UPPER(res_partner.name)
            FROM account_move_line AS l left join res_partner on l.partner_id = res_partner.id, account_account, account_move am
            WHERE (l.account_id = account_account.id)
                AND (l.move_id = am.id)
                AND (am.state IN %s)
                AND (account_account.internal_type IN %s)
                AND ''' + reconciliation_clause + '''
                AND (l.date <= %s)
                AND l.company_id IN %s
            ORDER BY UPPER(res_partner.name)'''
        cr.execute(query, arg_list)
        partners = cr.dictfetchall()
        # put a total of 0
        for i in range(7):
            total.append(0)

        # Build a string like (1,2,3) for easy use in SQL query
        if not partner_ids:
            partner_ids = [partner['partner_id'] for partner in partners if partner['partner_id']]
        lines = dict((partner['partner_id'] or False, []) for partner in partners)
        if not partner_ids:
            return [], [], {}

        # This dictionary will store the not due amount of all partners
        undue_amounts = {}
        query = '''SELECT l.id
                FROM account_move_line AS l, account_account, account_move am
                WHERE (l.account_id = account_account.id) AND (l.move_id = am.id)
                    AND (am.state IN %s)
                    AND (account_account.internal_type IN %s)
                    AND (COALESCE(l.date_maturity,l.date) >= %s)\
                    AND ((l.partner_id IN %s))
                AND (l.date <= %s)
                AND l.company_id IN %s'''
        cr.execute(query, (tuple(move_state), tuple(account_type), date_from, tuple(partner_ids), date_from, tuple(company_ids)))
        aml_ids = cr.fetchall()
        aml_ids = aml_ids and [x[0] for x in aml_ids] or []
        # for line in self.env['account.move.line'].browse(aml_ids).filtered(lambda record: record.move_id.journal_id.type != 'bank'):
        for line in self.env['account.move.line'].browse(aml_ids):
            partner_id = line.partner_id.id or False
            if partner_id not in undue_amounts:
                undue_amounts[partner_id] = 0.0

            line_amount = ResCurrency._compute(line.company_id.currency_id, user_currency, line.balance)

            if user_currency.is_zero(line_amount):
                continue
            for partial_line in line.matched_debit_ids:
                if partial_line.max_date <= date_from:
                    line_amount += ResCurrency._compute(partial_line.company_id.currency_id, user_currency, partial_line.amount)
            for partial_line in line.matched_credit_ids:
                if partial_line.max_date <= date_from:
                    line_amount -= ResCurrency._compute(partial_line.company_id.currency_id, user_currency, partial_line.amount)

            if not self.env.user.company_id.currency_id.is_zero(line_amount):
                undue_amounts[partner_id] += line_amount
                lines[partner_id].append({
                    'line': line,
                    'amount': line_amount,
                    'period': 6,
                })

        # Use one query per period and store results in history (a list variable)
        # Each history will contain: history[1] = {'<partner_id>': <partner_debit-credit>}
        history = []
        for i in range(5):
            args_list = (tuple(move_state), tuple(account_type), tuple(partner_ids))
            dates_query = '(COALESCE(l.date_maturity,l.date)'

            if periods[str(i)]['start'] and periods[str(i)]['stop']:
                dates_query += ' BETWEEN %s AND %s)'
                args_list += (periods[str(i)]['start'], periods[str(i)]['stop'])
            elif periods[str(i)]['start']:
                dates_query += ' >= %s)'
                args_list += (periods[str(i)]['start'],)
            else:
                dates_query += ' <= %s)'
                args_list += (periods[str(i)]['stop'],)
            args_list += (date_from, tuple(company_ids))

            query = '''SELECT l.id
                    FROM account_move_line AS l, account_account, account_move am
                    WHERE (l.account_id = account_account.id) AND (l.move_id = am.id)
                        AND (am.state IN %s)
                        AND (account_account.internal_type IN %s)
                        AND ((l.partner_id IN %s))
                        AND ''' + dates_query + '''
                    AND (l.date <= %s)
                    AND l.company_id IN %s'''
            cr.execute(query, args_list)
            partners_amount = {}
            aml_ids = cr.fetchall()
            aml_ids = aml_ids and [x[0] for x in aml_ids] or []
            # for line in self.env['account.move.line'].browse(aml_ids).filtered(lambda record: record.move_id.journal_id.type != 'bank'):
            for line in self.env['account.move.line'].browse(aml_ids):

                partner_id = line.partner_id.id or False
                if partner_id not in partners_amount:
                    partners_amount[partner_id] = 0.0
                line_amount = ResCurrency._compute(line.company_id.currency_id, user_currency, line.balance)

                if user_currency.is_zero(line_amount):
                    continue
                for partial_line in line.matched_debit_ids:
                    if partial_line.max_date <= date_from:
                        line_amount += ResCurrency._compute(partial_line.company_id.currency_id, user_currency, partial_line.amount)
                for partial_line in line.matched_credit_ids:
                    if partial_line.max_date <= date_from:
                        line_amount -= ResCurrency._compute(partial_line.company_id.currency_id, user_currency, partial_line.amount)

                if not self.env.user.company_id.currency_id.is_zero(line_amount):
                    partners_amount[partner_id] += line_amount
                    lines[partner_id].append({
                        'line': line,
                        'amount': line_amount,
                        'period': i + 1,
                        })

            history.append(partners_amount)

        for partner in partners:
            if partner['partner_id'] is None:
                partner['partner_id'] = False
            at_least_one_amount = False
            values = {}
            undue_amt = 0.0
            if partner['partner_id'] in undue_amounts:  # Making sure this partner actually was found by the query
                undue_amt = undue_amounts[partner['partner_id']]

            total[6] = total[6] + undue_amt
            values['direction'] = undue_amt
            if not float_is_zero(values['direction'], precision_rounding=self.env.user.company_id.currency_id.rounding):
                at_least_one_amount = True

            for i in range(5):
                during = False
                if partner['partner_id'] in history[i]:
                    during = [history[i][partner['partner_id']]]
                # Adding counter
                total[(i)] = total[(i)] + (during and during[0] or 0)
                values[str(i)] = during and during[0] or 0.0
                if not float_is_zero(values[str(i)], precision_rounding=self.env.user.company_id.currency_id.rounding):
                    at_least_one_amount = True
            values['total'] = sum([values['direction']] + [values[str(i)] for i in range(5)])
            ## Add for total
            total[(i + 1)] += values['total']
            values['partner_id'] = partner['partner_id']
            if partner['partner_id']:
                browsed_partner = self.env['res.partner'].browse(partner['partner_id'])
                values['name'] = browsed_partner.name and len(browsed_partner.name) >= 45 and browsed_partner.name[0:40] + '...' or browsed_partner.name
                values['trust'] = browsed_partner.trust
            else:
                values['name'] = _('Unknown Partner')
                values['trust'] = False

            if at_least_one_amount or (self._context.get('include_nullified_amount') and lines[partner['partner_id']]):
                res.append(values)
        return res, total, lines, data

    @api.model
    def _get_report_values(self, docids, data=None):
        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))
        total = []
        model = self.env.context.get('active_model')
        partner_id = data['form'].get('partner_id')
        account_type = data['form'].get('account_type')
        if account_type == 'receivable_and_payable':
            account_type = ['payable', 'receivable']
        else:
            account_type = [account_type]
        company_id = data['form'].get('company_id')
        include_aging = data['form'].get('show_aging_buckets')
        partner_id = partner_id[0]
        company_id = company_id[0]
        browsed_partner = self.env['res.partner'].browse(partner_id)

        browsed_company = self.env['res.company'].browse(company_id)
        docs = self.env[model].browse(self.env.context.get('active_id'))
        date_from = data['form'].get('date_from', time.strftime('%Y-%m-%d'))
        date_start = data['form'].get('date_start', time.strftime('%Y-%m-%d'))
        date_end = data['form'].get('date_end', time.strftime('%Y-%m-%d'))
        end_date = datetime.strptime(date_end, '%Y-%m-%d').date()
        # account_type = ['payable', 'receivable']
        movelines, total, dummy, data1 = self._get_partner_move_lines(account_type, [partner_id],
                                                               date_from, 'posted', data['form'], data['form']['period_length'])
        partner_details = self.get_partner_details(partner_id,end_date)
        debit_total = 0
        debit_total1 = 0
        credit_total = 0
        credit_total1 = 0
        balance_total = 0
        balance_total1 = 0
        price_subtotal_total = 0
        browsed_currency_id = data['form'].get('currency_id')
        currency_id = self.env['res.currency'].browse(browsed_currency_id[0])
        pdc_ids_list = []
        appointment_list = []
        invoice_list = []
        if partner_id:
            to_date = data1['date_end']
            type = data1['account_type']
            if type == 'payable' or type == 'receivable':
                appointments = self.env['account.move.line'].search([('journal_id.type', '!=',  'general'),('partner_id', '=',  partner_id),('date','<=',to_date),('reconciled','=',False),
                                                                     ('account_id.internal_type','=',type),('move_id.state','=','posted')],order='date asc')
                pdc_ids = self.env['pdc.wizard'].search(
                    [('partner_id', '=', partner_id), ('state', 'not in', ['draft', 'done', 'cancel'])],
                    order='payment_date asc')
                # pdc_ids = self.env['account.payment'].search(
                #     [('partner_id', '=', partner_id), ('state', '=', 'draft')], order='date asc')

                opening_credit = opening_debit = 0
                opening_balance = opening_debit - opening_credit

            if type == 'receivable_and_payable':
                appointments = self.env['account.move.line'].search([('journal_id.type', '!=',  'general'),('partner_id', '=',partner_id),('date','<=',to_date),('reconciled','=',False),
                                                                     ('account_id.internal_type','in' ,('payable','receivable')),('move_id.state', '=', 'posted')],order='date asc')
                pdc_ids = self.env['pdc.wizard'].search([('partner_id', '=', partner_id),('state', 'not in', ['draft','done','cancel'])],order='payment_date asc')
                # pdc_ids = self.env['account.payment'].search(
                #     [('partner_id', '=', partner_id), ('state', '=', 'draft')], order='date asc')

                opening_credit = opening_debit = 0

                opening_balance = opening_debit - opening_credit

            # to_date = data1['date_end']

            pdc_ids_list = []
            price_subtotal_total = 0
            for pdc in pdc_ids:

                # amount = float_repr(pdc.payment_amount, self.currency_id.decimal_places if self.currency_id else 2)
                # amount = float_repr(pdc.amount, self.currency_id.decimal_places if self.currency_id else 2)
                vals = {
                    'name': pdc.name,
                    'bill_ref': pdc.memo,
                    # 'bill_ref': pdc.ref,
                    'pdc_cheque_number': pdc.reference,
                    # 'pdc_cheque_number': False,
                    'pdc_cheque_date': pdc.due_date,
                    # 'pdc_cheque_date': False,
                    # 'pdc_cheque_date': pdc.date,
                    'date': pdc.payment_date,
                    'journal_id': pdc.journal_id.name or '',
                    'pdc_bank_id': pdc.journal_id.bank_id.name or '',
                    'price_subtotal': float(pdc.payment_amount),
                    # 'currency': self.currency_id.symbol,
                }
                price_subtotal_total = price_subtotal_total + pdc.payment_amount
                # price_subtotal_total = price_subtotal_total + pdc.amount
                pdc_ids_list.append(vals)
            # pdc_ids_list = []
            # price_subtotal_total = 0
            # for pdc in pdc_ids:

            #     # amount = float_repr(pdc.payment_amount, self.currency_id.decimal_places if self.currency_id else 2)
            #     # amount = float_repr(pdc.amount, self.currency_id.decimal_places if self.currency_id else 2)
            #     vals = {
            #         'name': pdc.name,
            #         # 'bill_ref': pdc.memo,
            #         'bill_ref': pdc.ref,
            #         # 'pdc_cheque_number': pdc.reference,
            #         'pdc_cheque_number': False,
            #         # 'pdc_cheque_date': pdc.due_date,
            #         'pdc_cheque_date': False,
            #         'pdc_cheque_date': pdc.date,
            #         'date': pdc.date,
            #         'journal_id': pdc.journal_id.name or '',
            #         'pdc_bank_id': pdc.journal_id.bank_id.name or '',
            #         'price_subtotal': float(pdc.amount),
            #         # 'currency': self.currency_id.symbol,
            #     }
            #     # price_subtotal_total = price_subtotal_total + pdc.payment_amount
            #     price_subtotal_total = price_subtotal_total + pdc.amount
            #     pdc_ids_list.append(vals)
            #
            balance1 = balance11 = opening_balance
            # unpaid_invoice = browsed_partner.unpaid_invoices
            unpaid_invoice = self.env['account.move'].search([
                ('commercial_partner_id', '=', partner_id),
                ('state', '=', 'posted'),('journal_id.type', '!=',  'general'),
            ])
            # take unreconciled move_lines and serach with thier move_id
            for rec in unpaid_invoice:

                # if rec.has_reconciled_entries == False:
                if rec.payment_state in (False,'not_paid', 'in_payment', 'partial'):
                    if rec.move_type == 'entry':
                        amount_total_signed = rec.amount_total_signed
                        # if rec.pdc_check == True:
                        #     amount_total_signed = -rec.amount_total_signed
                        balance = credit = debit = 0
                        if rec.amount_total_signed < 0:
                            credit = amount_total_signed
                            debit = 0.00
                            balance =  credit

                        else:
                            debit = amount_total_signed
                            credit = 0.00
                            balance = debit - credit
                        balance11 = balance11 + (debit - credit)
                        balance21 = (debit - credit)
                        val = {
                            'name': rec.name,
                            'purchase_id': rec.purchase_id.name,
                            'bill_ref': rec.ref,

                            'debit': debit,
                            'credit': credit,
                            'balance': balance,
                            'date': rec.date,
                            'due_date': rec.invoice_date_due,
                            'currency': currency_id.symbol,
                        }
                        # balance11 = balance11 + (debit - credit)
                        # balance21 = (debit - credit)
                        debit_total1 = debit_total1 + debit
                        credit_total1 = credit_total1 + credit
                        balance_total1 = balance_total1 + balance
                        invoice_list.append(val)
                    if (rec.move_type != 'entry' and ('payment_state', 'in', ('not_paid', 'partial'))):

                        balance = credit = debit = 0
                        if rec.amount_residual_signed < 0:
                            credit = rec.amount_residual_signed
                            debit = 0.00
                            balance =  credit

                        else:
                            debit = rec.amount_residual_signed
                            credit = 0.00
                            balance = debit - credit
                        balance11 = balance11 + (debit - credit)

                        balance21 = (debit - credit)
                        val = {
                            'name': rec.name,
                            'purchase_id': rec.purchase_id.name,
                            'bill_ref': rec.ref,

                            'debit': debit,
                            'credit': credit,
                            'balance': balance,
                            'date': rec.date,
                            'due_date': rec.invoice_date_due,
                            'currency': currency_id.symbol,
                        }
                        # balance11 = balance11 + (debit - credit)
                        # balance21 = (debit - credit)
                        debit_total1 = debit_total1 + debit
                        credit_total1 = credit_total1 + credit
                        balance_total1 = balance_total1 + balance
                        invoice_list.append(val)
            debit_total1 = float_repr((debit_total1 + opening_debit), currency_id.decimal_places if currency_id else 2)
            credit_total1 = float_repr((credit_total1 + opening_credit), currency_id.decimal_places if currency_id else 2)
            balance_total1 = float_repr((balance_total1 + opening_balance),
                                       currency_id.decimal_places if currency_id else 2)
            # for app in appointments:
            #     balance1 = balance1 + (app.debit - app.credit)
            #     balance2 = (app.debit - app.credit)
            #     balance = float_repr(balance1, currency_id.decimal_places if currency_id else 2)
            #     debit = float_repr(app.debit, currency_id.decimal_places if currency_id else 2)
            #     credit = float_repr(app.credit, currency_id.decimal_places if currency_id else 2)
            #     vals = {
            #         'name': app.move_id.name,
            #         'purchase_id': app.move_id.purchase_id.name,
            #         'bill_ref': app.move_id.ref,
            #
            #         'debit': debit,
            #         'credit': credit,
            #         'balance': balance,
            #         'date': app.date,
            #         'due_date': app.date_maturity,
            #         'currency': currency_id.symbol,
            #     }
            #     debit_total1 = debit_total1 + debit
            #     credit_total1 = credit_total1 + credit
            #     balance_total1 = balance_total1 + balance
            #     invoice_list.append(val)
            for app in appointments:
                # if app.move_id.has_reconciled_entries == False:
                balance1 = balance1 + (app.debit - app.credit)
                balance2 = (app.debit - app.credit)
                balance = float_repr(balance1, currency_id.decimal_places if currency_id else 2)
                debit = float_repr(app.debit, currency_id.decimal_places if currency_id else 2)
                credit = float_repr(app.credit, currency_id.decimal_places if currency_id else 2)
                vals = {
                    'name': app.move_id.name,
                    'purchase_id': app.move_id.purchase_id.name,
                    'bill_ref': app.move_id.ref,

                    'debit': debit,
                    'credit': credit,
                    'balance': balance,
                    'date': app.date,
                    'due_date': app.date_maturity,
                    'currency': currency_id.symbol,
                }
                debit_total = debit_total + app.debit
                credit_total = credit_total + app.credit
                balance_total = balance_total + balance2
                appointment_list.append(vals)
            price_subtotal_total = float_repr(price_subtotal_total,currency_id.decimal_places if currency_id else 2)
            debit_total = float_repr((debit_total + opening_debit), currency_id.decimal_places if currency_id else 2)
            credit_total = float_repr((credit_total + opening_credit), currency_id.decimal_places if currency_id else 2)
            balance_total = float_repr((balance_total + opening_balance), currency_id.decimal_places if currency_id else 2)

        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data1': data1,
            'docs': docs,
            'appointments': invoice_list,
            # 'appointments': appointment_list,
            'pdc_ids': pdc_ids_list,
            'time': time,
            'get_partner_lines': movelines,
            'partner_details':partner_details,
            'get_direction': total,

            'currency_id': currency_id,
            'company_id': browsed_company.name,
            'logo': image_data_uri(browsed_company.logo),
            'company_details': browsed_company.company_details,
            'partner_id': browsed_partner.name,
            'street': browsed_partner.street,
            'city': browsed_partner.city,
            'country_id': browsed_partner.country_id.name,
            'phone': browsed_partner.phone,
            'vat': browsed_partner.vat,
            'email': browsed_partner.email,
            'date_end': date_start,
            'price_subtotal_total': price_subtotal_total,
            'debit_total': float(debit_total1),
            'credit_total': float(credit_total1),
            'balance_total': float(balance_total1),
            'include_aging': include_aging,
        }
