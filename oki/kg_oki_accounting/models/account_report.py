from odoo import models, fields, api, _
import copy


class CustomAccountReport(models.AbstractModel):
    _inherit = 'account.report'

    def get_account_codes(self, account):
        codes = []
        if account.group_id:
            group = account.group_id
            while group:
                code_name_parts = group.display_name.split(' ')
                name = ' '.join(code_name_parts[1:]) if len(code_name_parts) > 1 else group.display_name
                codes.append((group.id, name))
                group = group.parent_id
        else:
            codes.append((0, _('(No Group)')))
        return list(reversed(codes))

    # @api.model
    # def _get_options_periods_list(self, options):
    #     ''' Get periods as a list of options, one per impacted period.
    #     The first element is the range of dates requested in the report, others are the comparisons.
    # 
    #     :param options: The report options.
    #     :return:        A list of options having size 1 + len(options['comparison']['periods']).
    #     '''
    #     periods_options_list = []
    #     if options.get('date'):
    #         periods_options_list.append(copy.deepcopy(options))
    #     if options.get('comparison') and options['comparison'].get('periods'):
    #         sorted_periods = sorted(
    #             options['comparison']['periods'],
    #             key=lambda p: p.get('date_from')  # Sorting based on 'date_from'
    #         )
    #         for period in sorted_periods:
    #             period_options = copy.deepcopy(options)
    #             period_options['date'] = period
    #             periods_options_list.append(period_options)
    #     return periods_options_list

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    default_code = fields.Char(related='product_id.default_code')


class AccountCoaReport(models.AbstractModel):
    _inherit = 'account.coa.report'

    @api.model
    def _get_columns(self, options):
        header1 = [
                      {'name': 'Account Code', 'style': 'width: 30%'},
                      {'name': 'Account Name', 'style': 'width: 70%'},
                      {'name': _('Initial Balance'), 'class': 'number', 'colspan': 2},
                  ] + [
                      {'name': period['string'], 'class': 'number', 'colspan': 2}
                      for period in reversed(options['comparison'].get('periods', []))
                  ] + [
                      {'name': options['date']['string'], 'class': 'number', 'colspan': 2},
                      {'name': _('End Balance'), 'class': 'number', 'colspan': 2},
                  ]
        header2 = [
            {'name': '', 'style': 'width:40%'},
            {'name': '', 'style': 'width:40%'},
            {'name': _('Debit'), 'class': 'number o_account_coa_column_contrast'},
            {'name': _('Credit'), 'class': 'number o_account_coa_column_contrast'},
        ]
        if options.get('comparison') and options['comparison'].get('periods'):
            header2 += [
                           {'name': _('Debit'), 'class': 'number o_account_coa_column_contrast'},
                           {'name': _('Credit'), 'class': 'number o_account_coa_column_contrast'},
                       ] * len(options['comparison']['periods'])
        header2 += [
            {'name': _('Debit'), 'class': 'number o_account_coa_column_contrast'},
            {'name': _('Credit'), 'class': 'number o_account_coa_column_contrast'},
            {'name': _('Debit'), 'class': 'number o_account_coa_column_contrast'},
            {'name': _('Credit'), 'class': 'number o_account_coa_column_contrast'},
        ]
        return [header1, header2]

    @api.model
    def _get_lines(self, options, line_id=None):
        # Create new options with 'unfold_all' to compute the initial balances.
        # Then, the '_do_query' will compute all sums/unaffected earnings/initial balances for all comparisons.
        new_options = options.copy()
        new_options['unfold_all'] = True
        options_list = self._get_options_periods_list(new_options)
        accounts_results, taxes_results = self.env['account.general.ledger']._do_query(options_list, fetch_lines=False)

        lines = []
        totals = [0.0] * (2 * (len(options_list) + 2))
        # Add lines, one per account.account record.
        for account, periods_results in accounts_results:
            sums = []
            account_balance = 0.0

            for i, period_values in enumerate(reversed(periods_results)):
                account_sum = period_values.get('sum', {})
                account_un_earn = period_values.get('unaffected_earnings', {})
                account_init_bal = period_values.get('initial_balance', {})

                if i == 0:
                    # Append the initial balances.
                    initial_balance = account_init_bal.get('balance', 0.0) + account_un_earn.get('balance', 0.0)
                    sums += [
                        initial_balance > 0 and initial_balance or 0.0,
                        initial_balance < 0 and -initial_balance or 0.0,
                    ]
                    account_balance += initial_balance

                # Append the debit/credit columns.
                sums += [
                    account_sum.get('debit', 0.0) - account_init_bal.get('debit', 0.0),
                    account_sum.get('credit', 0.0) - account_init_bal.get('credit', 0.0),
                ]
                account_balance += sums[-2] - sums[-1]

            # Append the totals.
            sums += [
                account_balance > 0 and account_balance or 0.0,
                account_balance < 0 and -account_balance or 0.0,
            ]

            # account.account report line.
            columns = [{'name': account.name, 'class': 'text'}]

            for i, value in enumerate(sums):
                # Update totals.
                totals[i] += value

                # Create columns.
                columns.append({'name': self.format_value(value, blank_if_zero=True), 'class': 'number'})

            name = account.name_get()[0][1]

            lines.append({
                'id': self._get_generic_line_id('account.account', account.id),
                'name': account.code,
                'code': account.code,
                'title_hover': name,
                'columns': columns,
                'unfoldable': False,
                'caret_options': 'account.account',
                'class': 'o_account_searchable_line o_account_coa_column_contrast',
            })
        total_col = [{'name': '', 'class': 'text'}]
        for total in totals:
            total_col.append({'name': self.format_value(total), 'class': 'number'})

        # Total report line.
        lines.append({
            'id': self._get_generic_line_id(None, None, markup='grouped_accounts_total'),
            'name': _('Total'),
            'class': 'total o_account_coa_column_contrast',
            'columns': total_col,
            'level': 1,
        })

        return lines
