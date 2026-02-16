from odoo import models, api, fields, _
from odoo.tools.misc import format_date
from datetime import date

from dateutil.relativedelta import relativedelta
from itertools import chain


class ReportMove(models.Model):
    _inherit = "account.move"

    @api.depends('invoice_payment_term_id', 'invoice_date_due')
    def get_over_due(self):
        for rec in self:
            if rec.invoice_date_due and rec.invoice_date_due < date.today():
                days = date.today() - rec.invoice_date_due
                rec.overdue_days = str(days.days)
            else:
                rec.overdue_days = '0'

    usr = fields.Char(related='invoice_user_id.name', store=True)
    overdue_days = fields.Integer(compute='get_over_due', store=True)


class ReportMoveLine(models.Model):
    _inherit = "account.move.line"

    country = fields.Char(related='partner_id.country_id.name', store=True)
    city = fields.Char(related='partner_id.city', store=True)
    credit_terms = fields.Char(related='partner_id.property_payment_term_id.name', store=True)
    credit_limit = fields.Float(related='partner_id.credit_limit', store=True)


class ReportAccountAgedPartner(models.AbstractModel):
    _inherit = "account.aged.partner"

    usr = fields.Char(string="Salesperson", group_operator='max')
    country = fields.Char(group_operator='max')
    city = fields.Char(group_operator='max')
    credit_terms = fields.Char(group_operator='max')
    credit_limit = fields.Float()
    pdc_amount = fields.Float(group_operator='sum')
    overdue = fields.Char()
    report_date = fields.Date(group_operator='max', string='Invoice Date')

    # def _format_partner_id_line(self, res, value_dict, options):
    #     name =  value_dict['partner_name'][:128]  if value_dict['partner_name']  else _('Unknown Partner')
    #     name +=","
    #     name += value_dict['country']  if value_dict['country']  else _('No country')
    #     name += ","
    #     name += value_dict['city'] if value_dict['city'] else _('No City')
    #     name += ","
    #     name += value_dict['credit_terms'] if value_dict['credit_terms'] else _('No Term')
    #     name += ","
    #     name += str(value_dict['credit_limit']) if value_dict['credit_limit'] else _('0.00')
    #
    #     res['name'] = name
    #     res['trust'] = value_dict['partner_trust']

    @api.model
    def _get_sql(self):
        options = self.env.context['report_options']
        query = ("""
            SELECT
                {move_line_fields},
                account_move_line.amount_currency as amount_currency,
                account_move_line.partner_id AS partner_id,
                move.usr AS usr,
                move.overdue_days AS overdue,
                account_move_line.country AS country,
                account_move_line.city AS city,
                account_move_line.credit_terms AS credit_terms,
                account_move_line.credit_limit AS credit_limit,
                CASE WHEN move.pdc_id is not null
                THEN account_move_line.amount_currency
                ELSE 0 END AS pdc_amount,
                partner.name AS partner_name,
                COALESCE(trust_property.value_text, 'normal') AS partner_trust,
                COALESCE(account_move_line.currency_id, journal.currency_id) AS report_currency_id,
                account_move_line.payment_id AS payment_id,
                COALESCE(move.invoice_date, account_move_line.date) AS report_date,
                account_move_line.expected_pay_date AS expected_pay_date,
                move.move_type AS move_type,
                move.name AS move_name,
                move.ref AS move_ref,

                account.code || ' ' || account.name AS account_name,
                account.code AS account_code,""" + ','.join([("""
                CASE WHEN period_table.period_index = {i}
                THEN %(sign)s * ROUND((
                    account_move_line.balance - COALESCE(SUM(part_debit.amount), 0) + COALESCE(SUM(part_credit.amount), 0)
                ) * currency_table.rate, currency_table.precision)
                ELSE 0 END AS period{i}""").format(i=i) for i in range(6)]) + """
            FROM account_move_line
            JOIN account_move move ON account_move_line.move_id = move.id
            JOIN account_journal journal ON journal.id = account_move_line.journal_id
            JOIN account_account account ON account.id = account_move_line.account_id
            JOIN res_partner partner ON partner.id = account_move_line.partner_id
            LEFT JOIN ir_property trust_property ON (
                trust_property.res_id = 'res.partner,'|| account_move_line.partner_id
                AND trust_property.name = 'trust'
                AND trust_property.company_id = account_move_line.company_id
            )
            JOIN {currency_table} ON currency_table.company_id = account_move_line.company_id
            LEFT JOIN LATERAL (
                SELECT part.amount, part.debit_move_id
                FROM account_partial_reconcile part
                WHERE part.max_date <= %(date)s
            ) part_debit ON part_debit.debit_move_id = account_move_line.id
            LEFT JOIN LATERAL (
                SELECT part.amount, part.credit_move_id
                FROM account_partial_reconcile part
                WHERE part.max_date <= %(date)s
            ) part_credit ON part_credit.credit_move_id = account_move_line.id
            JOIN {period_table} ON (
                period_table.date_start IS NULL
                OR COALESCE(move.invoice_date, account_move_line.date) <= DATE(period_table.date_start)
            )
            AND (
                period_table.date_stop IS NULL
                OR COALESCE(move.invoice_date, account_move_line.date) >= DATE(period_table.date_stop)
            )
            WHERE account.internal_type = %(account_type)s
            AND account.exclude_from_aged_reports IS NOT TRUE
            GROUP BY account_move_line.id, partner.id,trust_property.id, journal.id, move.id, account.id,
                     period_table.period_index, currency_table.rate, currency_table.precision
            HAVING ROUND(account_move_line.balance - COALESCE(SUM(part_debit.amount), 0) + COALESCE(SUM(part_credit.amount), 0), currency_table.precision) != 0
        """).format(
            move_line_fields=self._get_move_line_fields('account_move_line'),
            currency_table=self.env['res.currency']._get_query_currency_table(options),
            period_table=self._get_query_period_table(options),
        )
        params = {
            'account_type': options['filter_account_type'],
            'sign': 1 if options['filter_account_type'] == 'receivable' else -1,
            'date': options['date']['date_to'],
        }
        # print("q--------->", self.env.cr.mogrify(query, params).decode(self.env.cr.connection.encoding))
        return self.env.cr.mogrify(query, params).decode(self.env.cr.connection.encoding)

    @api.model
    def _get_column_details(self, options):
        columns = [
            self._header_column(),
            self._field_column('report_date'),
            # self._field_column('expected_pay_date'),
            self._field_column('overdue'),
            self._field_column('usr'),
            self._field_column('country'),
            self._field_column('city'),
            self._field_column('credit_terms'),
            self._field_column('credit_limit'),
            self._field_column('amount_currency'),
            self._field_column('pdc_amount', sortable=True),
            # self._field_column('account_name', name=_("Account"), ellipsis=True),
            self._field_column('period0', name=_("As of: %s", format_date(self.env, options['date']['date_to']))),
            self._field_column('period1', sortable=True),
            self._field_column('period2', sortable=True),
            self._field_column('period3', sortable=True),
            self._field_column('period4', sortable=True),
            self._field_column('period5', sortable=True),
            self._custom_column(  # Avoid doing twice the sub-select in the view
                name=_('Total'),
                classes=['number'],
                formatter=self.format_value,
                getter=(
                    lambda v: v['period0'] + v['period1'] + v['period2'] + v['period3'] + v['period4'] + v['period5'] +
                              v['pdc_amount']),
                sortable=True,
            ), ]
        return columns

    def _get_hierarchy_details(self, options):
        return [
            self._hierarchy_level('partner_id', foldable=True, namespan=len(self._get_column_details(options)) - 16),
            self._hierarchy_level('id'),
        ]

    def _format_total_line(self, res, value_dict, options):
        res['name'] = _('Total')
        res['colspan'] = len(self._get_column_details(options)) - 10
        res['columns'] = res['columns'][res['colspan'] - 1:]


class ReportPartnerLedgerInh(models.AbstractModel):
    _inherit = "account.partner.ledger"

    def _get_columns_name(self, options):
        columns = [
            {},
            {'name': _('JRNL')},
            {'name': _('Account')},
            {'name': _('Ref')},
            {'name': _('LPO')},
            {'name': _('Due Date')},
            {'name': _('DD')},
            {'name': _('OD')},
            {'name': _('Matching Number')},
            {'name': _('Initial Balance'), 'class': 'number'},
            {'name': _('Debit'), 'class': 'number'},
            {'name': _('Credit'), 'class': 'number'}]

        if self.user_has_groups('base.group_multi_currency'):
            columns.append({'name': _('Amount Currency'), 'class': 'number'})

        columns.append({'name': _('Balance'), 'class': 'number'})

        return columns

    @api.model
    def _get_report_line_move_line(self, options, partner, aml, cumulated_init_balance, cumulated_balance):
        print("aml--->>", aml)
        if aml['payment_id']:
            caret_type = 'account.payment'
        else:
            caret_type = 'account.move'

        date_maturity = aml['date_maturity'] and format_date(self.env, fields.Date.from_string(aml['date_maturity']))
        move = self.env['account.move.line'].search([('id', '=', aml['id'])]).move_id
        today = date.today()
        dd_days = 0
        od_days = 0
        if aml['date_maturity'] > today:
            dd_days = (aml['date_maturity'] - today).days
        else:
            od_days = (today - aml['date_maturity']).days
        columns = [
            {'name': aml['journal_code']},
            {'name': aml['account_code']},
            {'name': self._format_aml_name(aml['name'], aml['ref'], aml['move_name']),
             'class': 'o_account_report_line_ellipsis'},
            {'name': move.ref},
            {'name': date_maturity or '', 'class': 'date'},
            {'name': dd_days},
            {'name': od_days},
            {'name': aml['matching_number'] or ''},
            {'name': self.format_value(cumulated_init_balance), 'class': 'number'},
            {'name': self.format_value(aml['debit'], blank_if_zero=True), 'class': 'number'},
            {'name': self.format_value(aml['credit'], blank_if_zero=True), 'class': 'number'},
        ]
        if self.user_has_groups('base.group_multi_currency'):
            if aml['currency_id']:
                currency = self.env['res.currency'].browse(aml['currency_id'])
                formatted_amount = self.format_value(aml['amount_currency'], currency=currency, blank_if_zero=True)
                columns.append({'name': formatted_amount, 'class': 'number'})
            else:
                columns.append({'name': ''})
        columns.append({'name': self.format_value(cumulated_balance), 'class': 'number'})
        return {
            'id': aml['id'],
            'parent_id': 'partner_%s' % (partner.id if partner else 0),
            'name': format_date(self.env, aml['date']),
            'class': 'text' + aml.get('class', ''),  # do not format as date to prevent text centering
            'columns': columns,
            'caret_options': caret_type,
            'level': 2,
        }

    @api.model
    def _get_report_line_partner(self, options, partner, initial_balance, debit, credit, balance):
        company_currency = self.env.company.currency_id
        unfold_all = self._context.get('print_mode') and not options.get('unfolded_lines')

        columns = [
            {'name': ''},
            {'name': ''},
            {'name': ''},
            {'name': self.format_value(initial_balance), 'class': 'number'},
            {'name': self.format_value(debit), 'class': 'number'},
            {'name': self.format_value(credit), 'class': 'number'},

        ]
        if self.user_has_groups('base.group_multi_currency'):
            columns.append({'name': ''})
        columns.append({'name': self.format_value(balance), 'class': 'number'})

        return {
            'id': 'partner_%s' % (partner.id if partner else 0),
            'partner_id': partner.id if partner else None,
            'name': partner is not None and (partner.name or '')[:128] or _('Unknown Partner'),
            'columns': columns,
            'level': 2,
            'trust': partner.trust if partner else None,
            'unfoldable': not company_currency.is_zero(debit) or not company_currency.is_zero(credit),
            'unfolded': 'partner_%s' % (partner.id if partner else 0) in options['unfolded_lines'] or unfold_all,
            'colspan': 6,
        }
