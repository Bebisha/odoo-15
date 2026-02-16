# -*- coding: utf-8 -*-

from odoo import api, models, _
from odoo.exceptions import ValidationError
from odoo.osv import expression
from odoo.tools.safe_eval import safe_eval


# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.addons.account_reports.models.formula import FormulaLocals
from odoo.addons.account_reports.models.formula import FormulaSolver


class ReportAccountFinancialReport(models.Model):
    _inherit = 'account.financial.html.report'

    @api.model
    def _percentage_cell_value(self, financial_line, amount, currency=False, blank_if_zero=False):
        if not financial_line.per_formulas:
            return ''
        if self._context.get('no_format'):
            return amount
        return str(round(amount * 100, 1)) + '%' if amount else '0.0%'

    def _eval_formula(self, financial_line, key, solver):
        if not financial_line.per_column and not financial_line.per_formulas:
            return 0.0

        try:
            return safe_eval(financial_line.per_formulas, globals_dict=FormulaLocals(solver, financial_line, key), nocopy=True)
        except ZeroDivisionError:
            return 0.0

    @api.model
    def _get_financial_line_report_line(self, options, financial_line, solver, groupby_keys):
        results = solver.get_results(financial_line)['formula']
        # if 'formula' not in solver.cache_results_by_id[financial_line.id]:
        per_results = {}
        if financial_line.formulas:
            for key in solver.encountered_keys:
                # Compute formula for each key.
                per_results[key] = self._eval_formula(financial_line, key, solver)

        is_leaf = solver.is_leaf(financial_line)
        has_lines = solver.has_move_lines(financial_line)
        has_something_to_unfold = is_leaf and has_lines and bool(financial_line.groupby)

        # Compute if the line is unfoldable or not.
        is_unfoldable = has_something_to_unfold and financial_line.show_domain == 'foldable'

        # Compute the id of the report line we'll generate
        report_line_id = self._get_generic_line_id('account.financial.html.report.line', financial_line.id)

        # Compute if the line is unfolded or not.
        # /!\ Take care about the case when the line is unfolded but not unfoldable with show_domain == 'always'.
        if not has_something_to_unfold or financial_line.show_domain == 'never':
            is_unfolded = False
        elif financial_line.show_domain == 'always':
            is_unfolded = True
        elif financial_line.show_domain == 'foldable' and (
                report_line_id in options['unfolded_lines'] or options.get('unfold_all')):
            is_unfolded = True
        else:
            is_unfolded = False

        # Standard columns.
        columns = []
        for key in groupby_keys:
            amount = results.get(key, 0.0)
            per_amount = per_results.get(key, 0.0)
            columns.append(
                {'name': self._format_cell_value(financial_line, amount),
                 'percentage': self._percentage_cell_value(financial_line, per_amount) if financial_line.per_column else '',
                 'no_format': amount,
                 'class': 'number', })

        # Growth comparison column.
        if self._display_growth_comparison(options):
            columns.append(self._compute_growth_comparison_column(options,
                                                                  columns[0]['no_format'],
                                                                  columns[1]['no_format'],
                                                                  green_on_positive=financial_line.green_on_positive
                                                                  ))

        financial_report_line = {
            'id': report_line_id,
            'name': financial_line.name,
            'model_ref': ('account.financial.html.report.line', financial_line.id),
            'level': financial_line.level,
            'class': 'o_account_reports_totals_below_sections' if self.env.company.totals_below_sections else '',
            'columns': columns,
            'unfoldable': is_unfoldable,
            'unfolded': is_unfolded,
            'page_break': financial_line.print_on_new_page,
            'action_id': financial_line.action_id.id,
        }

        # Only run the checks in debug mode
        if self.user_has_groups('base.group_no_one'):
            # If a financial line has a control domain, a check is made to detect any potential discrepancy
            if financial_line.control_domain:
                if not financial_line._check_control_domain(options, results, self):
                    # If a discrepancy is found, a check is made to see if the current line is
                    # missing items or has items appearing more than once.
                    has_missing = solver._has_missing_control_domain(options, financial_line)
                    has_excess = solver._has_excess_control_domain(options, financial_line)
                    financial_report_line['has_missing'] = has_missing
                    financial_report_line['has_excess'] = has_excess
                    # In either case, the line is colored in red.
                    # The ids of the missing / excess report lines are stored in the options for the top yellow banner
                    if has_missing:
                        financial_report_line['class'] += ' alert alert-danger'
                        options.setdefault('control_domain_missing_ids', [])
                        options['control_domain_missing_ids'].append(financial_line.id)
                    if has_excess:
                        financial_report_line['class'] += ' alert alert-danger'
                        options.setdefault('control_domain_excess_ids', [])
                        options['control_domain_excess_ids'].append(financial_line.id)

        # Debug info columns.
        if self._display_debug_info(options):
            columns.append(self._compute_debug_info_column(options, solver, financial_line))

        # Custom caret_options for tax report.
        if self.tax_report and financial_line.domain and not financial_line.action_id:
            financial_report_line['caret_options'] = 'tax.report.line'

        return financial_report_line


class AccountFinancialReportLine(models.Model):
    _inherit = 'account.financial.html.report.line'

    per_column = fields.Boolean("Percent Column", default=False)
    per_formulas = fields.Char("Percent Formula")
