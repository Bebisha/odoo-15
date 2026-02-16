import time
from odoo.tools import float_is_zero
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_repr

import xlsxwriter
from io import BytesIO

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class PurchaseComparisonWizard(models.TransientModel):
    """Purchase Comparison wizard."""

    _name = 'purchase.comparison'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    b_type = fields.Selection(
        [('yearly', 'Yearly'), ('monthly', 'Monthly'), ('quarter_wise', 'Quarter wise'), ('date_range', 'Date Range')],
        default='yearly')
    summary = fields.Boolean(default=False)
    vendor_id = fields.Many2one('res.partner')
    date_from = fields.Date()
    date_to = fields.Date(default=fields.Date.to_string(date.today()))
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_xlsx(self):
        print("inside------------>>>1")
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            # 'output_type': self.read()[0]['output_type'][0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)
        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Supplier Purchase Comparison'
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()
        filename += '%2Exlsx'

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }

    def get_cur_stock_value(self, partner, start_date, end_date):
        company_currency = self.env.company.currency_id
        moves = self.env['account.move'].search([
            ('move_type', '=', 'in_invoice'),
            ('state', '=', 'posted'),
            ('partner_id', '=', partner.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])

        purchase_total = 0.0

        # Collect distinct currency IDs from the moves
        currency_ids = moves.mapped('currency_id')

        for currency_id in currency_ids:
            moves_with_currency = moves.filtered(lambda m: m.currency_id == currency_id)
            total_with_currency = sum(moves_with_currency.mapped('amount_total'))
            if currency_id.id != company_currency.id:
                total_with_currency = currency_id._convert(
                    total_with_currency,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            purchase_total += total_with_currency
        rtn_moves = self.env['account.move'].search([
            ('move_type', '=', 'in_refund'),
            ('state', '=', 'posted'),
            ('partner_id', '=', partner.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])

        rtn_total = 0.0

        for rtn_move in rtn_moves:
            if rtn_move.currency_id.id != company_currency.id:
                rtn_total += rtn_move.currency_id._convert(
                    rtn_move.amount_total,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            else:
                rtn_total += rtn_move.amount_total

        total = purchase_total - rtn_total
        return total

    def get_prv_stock_value(self, partner, start_date, end_date):
        company_currency = self.env.company.currency_id
        moves = self.env['account.move'].search([
            ('move_type', '=', 'in_invoice'),
            ('state', '=', 'posted'),
            ('partner_id', '=', partner.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])

        purchase_total = 0.0

        # Collect distinct currency IDs from the moves
        currency_ids = moves.mapped('currency_id')

        for currency_id in currency_ids:
            moves_with_currency = moves.filtered(lambda m: m.currency_id == currency_id)
            total_with_currency = sum(moves_with_currency.mapped('amount_total'))
            if currency_id.id != company_currency.id:
                total_with_currency = currency_id._convert(
                    total_with_currency,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            purchase_total += total_with_currency
        rtn_moves = self.env['account.move'].search([
            ('move_type', '=', 'in_refund'),
            ('state', '=', 'posted'),
            ('partner_id', '=', partner.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])

        rtn_total = 0.0

        for rtn_move in rtn_moves:
            if rtn_move.currency_id.id != company_currency.id:
                rtn_total += rtn_move.currency_id._convert(
                    rtn_move.amount_total,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            else:
                rtn_total += rtn_move.amount_total

        total = purchase_total - rtn_total
        return total

    def get_prv1_stock_value(self, partner, start_date, end_date):
        company_currency = self.env.company.currency_id
        moves = self.env['account.move'].search([
            ('move_type', '=', 'in_invoice'),
            ('state', '=', 'posted'),
            ('partner_id', '=', partner.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])

        purchase_total = 0.0
        currency_ids = moves.mapped('currency_id')
        for currency_id in currency_ids:
            moves_with_currency = moves.filtered(lambda m: m.currency_id == currency_id)
            total_with_currency = sum(moves_with_currency.mapped('amount_total'))
            if currency_id.id != company_currency.id:
                total_with_currency = currency_id._convert(
                    total_with_currency,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            purchase_total += total_with_currency

        rtn_moves = self.env['account.move'].search([
            ('move_type', '=', 'in_refund'),
            ('state', '=', 'posted'),
            ('partner_id', '=', partner.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])

        rtn_total = 0.0

        for rtn_move in rtn_moves:
            if rtn_move.currency_id.id != company_currency.id:
                rtn_total += rtn_move.currency_id._convert(
                    rtn_move.amount_total,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            else:
                rtn_total += rtn_move.amount_total

        total = purchase_total - rtn_total
        return total
    def get_stock_value(self, start_date, end_date,vendor_id):
        domain = [('move_type', '=', 'in_invoice'),
            ('state', '=', 'posted'),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)]
        if vendor_id:
            domain.append(('partner_id','=',vendor_id.id))
        company_currency = self.env.company.currency_id
        moves = self.env['account.move'].search(domain)

        purchase_total = 0.0

        # Collect distinct currency IDs from the moves
        currency_ids = moves.mapped('currency_id')

        for currency_id in currency_ids:
            moves_with_currency = moves.filtered(lambda m: m.currency_id == currency_id)
            total_with_currency = sum(moves_with_currency.mapped('amount_total'))
            if currency_id.id != company_currency.id:
                total_with_currency = currency_id._convert(
                    total_with_currency,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            purchase_total += total_with_currency
        domain = [('move_type', '=', 'in_refund'),
            ('state', '=', 'posted'),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)]
        if vendor_id:
            domain.append(('partner_id', '=', vendor_id.id))
        rtn_moves = self.env['account.move'].search(domain)
        rtn_total = 0.0
        for rtn_move in rtn_moves:
            if rtn_move.currency_id.id != company_currency.id:
                rtn_total += rtn_move.currency_id._convert(
                    rtn_move.amount_total,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
            else:
                rtn_total += rtn_move.amount_total

        total = purchase_total - rtn_total
        return total

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        bold = workbook.add_format({'bold': True})
        border_text_left = workbook.add_format({'border': 1, 'align': 'left'})
        text_bold = workbook.add_format({'border': 1, 'align': 'left', 'bold': True})
        if self.b_type == 'yearly':
            comp_sheet = workbook.add_worksheet("Supplier wise purchase Comparison-Yearly")
            row = 0
            comp_sheet.write(row, 3, 'Company' + self.company_id.name, text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            comp_sheet.write(row, 8, '', text_bold)
            row = 1
            # comp_sheet.write(row, 2," Supplier wise purchase Comparison Date range from: " + str(self.date_from) + "To:" + str(
            #                      self.date_to), text_bold)
            comp_sheet.write(row, 2, " Supplier wise purchase Comparison-Yearly", text_bold)
            comp_sheet.write(row, 3, '', text_bold)
            comp_sheet.write(row, 4, '', text_bold)
            comp_sheet.write(row, 5, '', text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            row += 1
            todays_date = date.today()
            cur_yr = todays_date.year
            comp_sheet.write(row, 0, 'SUPPLIER NAME', text_bold)
            comp_sheet.set_column(row, 1, 20)
            comp_sheet.write(row, 1, 'Purchase ' + str(cur_yr - 2), text_bold)
            comp_sheet.set_column(row, 2, 20)
            comp_sheet.write(row, 2, 'Purchase ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 3, 20)
            comp_sheet.write(row, 3, 'Purchase ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 4, 20)
            comp_sheet.write(row, 4, 'Current Stock', text_bold)
            comp_sheet.set_column(row, 5, 20)
            comp_sheet.write(row, 5, 'Open Orders', text_bold)
            comp_sheet.set_column(row, 6, 20)
            comp_sheet.write(row, 6, 'Total Stock', text_bold)
            row += 1
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            cur_start = datetime.strptime('01-01-' + str(cur_yr), '%d-%m-%Y')
            cur_end = todays_date
            prv_start = datetime.strptime('01-01-' + str(cur_yr - 1), '%d-%m-%Y')
            prv_end = datetime.strptime('31-12-' + str(cur_yr - 1), '%d-%m-%Y')
            prv1_start = datetime.strptime('01-01-' + str(cur_yr - 2), '%d-%m-%Y')
            prv1_end = datetime.strptime('31-12-' + str(cur_yr - 2), '%d-%m-%Y')
            for par in partner:
                cur_stock_value = self.get_cur_stock_value(par, cur_start, cur_end)
                prv_stock_value = self.get_prv_stock_value(par, prv_start, prv_end)
                prv1_stock_value = self.get_prv1_stock_value(par, prv1_start, prv1_end)
                comp_sheet.set_column(row, 0, 20)
                comp_sheet.write(row, 0, par.name, text_bold)
                comp_sheet.set_column(row, 1, 20)
                comp_sheet.write(row, 1, prv1_stock_value, text_bold)
                comp_sheet.set_column(row, 2, 20)
                comp_sheet.write(row, 2, prv_stock_value, text_bold)
                comp_sheet.set_column(row, 3, 20)
                comp_sheet.write(row, 3, cur_stock_value, text_bold)
                comp_sheet.set_column(row, 4, 20)
                row += 1

        if self.b_type == 'monthly':
            comp_sheet = workbook.add_worksheet("Supplier wise purchase Comparison-Monthly")
            row = 0
            comp_sheet.write(row, 3, 'Company' + self.company_id.name, text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            comp_sheet.write(row, 8, '', text_bold)
            row = 1
            # comp_sheet.write(row, 2," Supplier wise purchase Comparison Date range from: " + str(self.date_from) + "To:" + str(
            #                      self.date_to), text_bold)
            comp_sheet.write(row, 2, " Supplier wise purchase Comparison-Monthly", text_bold)
            comp_sheet.write(row, 3, '', text_bold)
            comp_sheet.write(row, 4, '', text_bold)
            comp_sheet.write(row, 5, '', text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            row += 1
            todays_date = date.today()
            cur_yr = todays_date.year
            comp_sheet.set_column(row, 0, 20)
            comp_sheet.write(row, 0, 'SUPPLIER NAME', text_bold)
            comp_sheet.set_column(row, 1, 20)
            comp_sheet.write(row, 1, 'JAN ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 2, 20)
            comp_sheet.write(row, 2, 'JAN ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 3, 20)
            comp_sheet.write(row, 3, 'UP/DOWN' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 4, 20)
            comp_sheet.write(row, 4, 'FEB ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 5, 20)
            comp_sheet.write(row, 5, 'FEB ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 6, 20)
            comp_sheet.write(row, 6, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 7, 20)
            comp_sheet.write(row, 7, 'MARCH ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 8, 20)
            comp_sheet.write(row, 8, 'MARCH ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 9, 20)
            comp_sheet.write(row, 9, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 20, 20)
            comp_sheet.write(row, 20, 'APRIL ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 11, 20)
            comp_sheet.write(row, 11, 'APRIL ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 12, 20)
            comp_sheet.write(row, 12, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 13, 20)
            comp_sheet.write(row, 13, 'MAY ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 14, 20)
            comp_sheet.write(row, 14, 'MAY ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 15, 20)
            comp_sheet.write(row, 15, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 16, 20)
            comp_sheet.write(row, 16, 'JUNE ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 17, 20)
            comp_sheet.write(row, 17, 'JUNE ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 18, 20)
            comp_sheet.write(row, 18, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 19, 20)
            comp_sheet.write(row, 19, 'JULY ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 20, 20)
            comp_sheet.write(row, 20, 'JULY ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 21, 20)
            comp_sheet.write(row, 21, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 22, 20)
            comp_sheet.write(row, 22, 'AGST ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 23, 20)
            comp_sheet.write(row, 23, 'AGST ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 24, 20)
            comp_sheet.write(row, 24, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 25, 20)
            comp_sheet.write(row, 25, 'SEP ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 26, 20)
            comp_sheet.write(row, 26, 'SEP ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 27, 20)
            comp_sheet.write(row, 27, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 28, 20)
            comp_sheet.write(row, 28, 'OCT ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 29, 20)
            comp_sheet.write(row, 29, 'OCT ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 30, 20)
            comp_sheet.write(row, 30, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 31, 20)
            comp_sheet.write(row, 31, 'NOV ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 32, 20)
            comp_sheet.write(row, 32, 'NOV ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 33, 20)
            comp_sheet.write(row, 33, 'UP/DOWN' + str(cur_yr), text_bold)

            comp_sheet.set_column(row, 34, 20)
            comp_sheet.write(row, 34, 'DEC ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 35, 20)
            comp_sheet.write(row, 35, 'DEC ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 36, 20)
            comp_sheet.write(row, 36, 'UP/DOWN' + str(cur_yr), text_bold)

            row += 1
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            for par in partner:
                start_date1 = datetime.strptime('01-01-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-01-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-01-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-01-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 0, par.name, text_bold)
                comp_sheet.write(row, 1, prv, text_bold)
                comp_sheet.write(row, 2, cur, text_bold)
                comp_sheet.write(row, 3, per, text_bold)
                start_date1 = datetime.strptime('01-02-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('28-02-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-02-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('28-02-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 4, prv, text_bold)
                comp_sheet.write(row, 5, cur, text_bold)
                comp_sheet.write(row, 6, per, text_bold)
                start_date1 = datetime.strptime('01-03-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-03-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-03-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-03-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 7, prv, text_bold)
                comp_sheet.write(row, 8, cur, text_bold)
                comp_sheet.write(row, 9, per, text_bold)
                start_date1 = datetime.strptime('01-04-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-04-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-04-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-04-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 10, prv, text_bold)
                comp_sheet.write(row, 11, cur, text_bold)
                comp_sheet.write(row, 12, per, text_bold)
                start_date1 = datetime.strptime('01-05-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-05-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-05-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-05-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 13, prv, text_bold)
                comp_sheet.write(row, 14, cur, text_bold)
                comp_sheet.write(row, 15, per, text_bold)
                start_date1 = datetime.strptime('01-06-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-06-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-06-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-06-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 16, prv, text_bold)
                comp_sheet.write(row, 17, cur, text_bold)
                comp_sheet.write(row, 18, per, text_bold)
                start_date1 = datetime.strptime('01-07-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-07-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-07-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-07-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 19, prv, text_bold)
                comp_sheet.write(row, 20, cur, text_bold)
                comp_sheet.write(row, 21, per, text_bold)
                start_date1 = datetime.strptime('01-08-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-08-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-08-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-08-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 22, prv, text_bold)
                comp_sheet.write(row, 23, cur, text_bold)
                comp_sheet.write(row, 24, per, text_bold)
                start_date1 = datetime.strptime('01-09-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-09-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-09-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-09-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 25, prv, text_bold)
                comp_sheet.write(row, 26, cur, text_bold)
                comp_sheet.write(row, 27, per, text_bold)
                start_date1 = datetime.strptime('01-10-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-10-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-10-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-10-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 28, prv, text_bold)
                comp_sheet.write(row, 29, cur, text_bold)
                comp_sheet.write(row, 30, per, text_bold)
                start_date1 = datetime.strptime('01-11-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-11-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-11-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-11-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 31, prv, text_bold)
                comp_sheet.write(row, 32, cur, text_bold)
                comp_sheet.write(row, 33, per, text_bold)
                start_date1 = datetime.strptime('01-12-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-12-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-12-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-12-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 34, prv, text_bold)
                comp_sheet.write(row, 35, cur, text_bold)
                comp_sheet.write(row, 36, per, text_bold)
                row += 1
        if self.b_type == 'quarter_wise':
            comp_sheet = workbook.add_worksheet("Supplier wise purchase Comparison-Monthly")
            row = 0
            comp_sheet.write(row, 3, 'Company' + self.company_id.name, text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            comp_sheet.write(row, 8, '', text_bold)
            row = 1
            # comp_sheet.write(row, 2," Supplier wise purchase Comparison Date range from: " + str(self.date_from) + "To:" + str(
            #                      self.date_to), text_bold)
            comp_sheet.write(row, 2, " Supplier wise purchase Comparison-Quarter wise", text_bold)
            comp_sheet.write(row, 3, '', text_bold)
            comp_sheet.write(row, 4, '', text_bold)
            comp_sheet.write(row, 5, '', text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            row += 1
            todays_date = date.today()
            cur_yr = todays_date.year
            comp_sheet.set_column(row, 0, 20)
            comp_sheet.write(row, 0, 'SUPPLIER NAME', text_bold)
            comp_sheet.set_column(row, 1, 20)
            comp_sheet.write(row, 1, 'Q1 ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 2, 20)
            comp_sheet.write(row, 2, 'Q1 ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 3, 20)
            comp_sheet.write(row, 3, 'UP/DOWN', text_bold)
            comp_sheet.set_column(row, 4, 20)
            comp_sheet.write(row, 4, 'Q2 ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 5, 20)
            comp_sheet.write(row, 5, 'Q2 ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 6, 20)
            comp_sheet.write(row, 6, 'UP/DOWN', text_bold)

            comp_sheet.set_column(row, 7, 20)
            comp_sheet.write(row, 7, 'Q3 ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 8, 20)
            comp_sheet.write(row, 8, 'Q3 ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 9, 20)
            comp_sheet.write(row, 9, 'UP/DOWN', text_bold)

            comp_sheet.set_column(row, 10, 20)
            comp_sheet.write(row, 10, 'Q4 ' + str(cur_yr - 1), text_bold)
            comp_sheet.set_column(row, 11, 20)
            comp_sheet.write(row, 11, 'Q4 ' + str(cur_yr), text_bold)
            comp_sheet.set_column(row, 12, 20)
            comp_sheet.write(row, 12, 'UP/DOWN', text_bold)
            row += 1
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            for par in partner:
                start_date1 = datetime.strptime('01-01-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-03-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-01-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-03-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 0, par.name, text_bold)
                comp_sheet.write(row, 1, prv, text_bold)
                comp_sheet.write(row, 2, cur, text_bold)
                comp_sheet.write(row, 3, per, text_bold)

                start_date1 = datetime.strptime('01-04-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-06-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-04-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-06-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 4, prv, text_bold)
                comp_sheet.write(row, 5, cur, text_bold)
                comp_sheet.write(row, 6, per, text_bold)

                start_date1 = datetime.strptime('01-07-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-09-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-07-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('30-09-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 7, prv, text_bold)
                comp_sheet.write(row, 8, cur, text_bold)
                comp_sheet.write(row, 9, per, text_bold)

                start_date1 = datetime.strptime('01-10-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-12-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-10-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('31-12-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0
                comp_sheet.write(row, 10, prv, text_bold)
                comp_sheet.write(row, 11, cur, text_bold)
                comp_sheet.write(row, 12, per, text_bold)
                row += 1
        if self.b_type == 'date_range':
            comp_sheet = workbook.add_worksheet("Supplier wise purchase Comparison-Date Range")
            row = 0
            comp_sheet.write(row, 1, 'Company' + self.company_id.name, text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            comp_sheet.write(row, 8, '', text_bold)
            row = 1
            comp_sheet.write(row, 1,
                             " Supplier wise purchase Comparison Date range from: " + str(self.date_from) + "To:" + str(
                                 self.date_to), text_bold)
            comp_sheet.write(row, 3, '', text_bold)
            comp_sheet.write(row, 4, '', text_bold)
            comp_sheet.write(row, 5, '', text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            row += 1
            comp_sheet.set_column(row, 0, 20)
            comp_sheet.write(row, 0, 'Partner Name', text_bold)
            comp_sheet.set_column(row, 1, 20)
            comp_sheet.write(row, 1, 'Stock Value', text_bold)
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            for par in partner:
                cur = self.get_cur_stock_value(par, self.date_from, self.date_to)
                comp_sheet.write(row, 0, par.name, text_bold)
                comp_sheet.write(row, 1, cur, text_bold)
                row += 1
    def get_stock_values(self,partner):
        lots = self.env['stock.production.lot'].search([('vendor_id','=',partner.id),('product_qty','>',0)])
        cur_stock = 0
        for lt in lots:
            cur_stock += lt.product_qty * lt.landed_cost
        open_orders = 0
        shipment_lines = self.env['shipment.advice.line'].search(
            [('vendor_id','=',partner.id), ('shipment_id.state', 'not in', ['cancel','draft','done'])])
        for line in shipment_lines:
            open_orders += line.shipped_packaging_qty * (line.purchase_id.currency_id._convert(line.price, self.env.company.currency_id,
                                    self.env.company, fields.Date.today()))
        return cur_stock,open_orders






    def create_view(self):
        data_list = []
        if self.b_type == 'yearly':
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            todays_date = date.today()
            cur_yr = todays_date.year
            cur_start = datetime.strptime('01-01-' + str(cur_yr), '%d-%m-%Y')
            cur_end = todays_date
            prv_start = datetime.strptime('01-01-' + str(cur_yr - 1), '%d-%m-%Y')
            prv_end = datetime.strptime('31-12-' + str(cur_yr - 1), '%d-%m-%Y')
            prv1_start = datetime.strptime('01-01-' + str(cur_yr - 2), '%d-%m-%Y')
            prv1_end = datetime.strptime('31-12-' + str(cur_yr - 2), '%d-%m-%Y')
            for par in partner:
                cur_stock_value = self.get_cur_stock_value(par, cur_start, cur_end)
                prv_stock_value = self.get_prv_stock_value(par, prv_start, prv_end)
                prv1_stock_value = self.get_prv1_stock_value(par, prv1_start, prv1_end)
                cur_stock,open_order = self.get_stock_values(par)
                compare = self.env['purchase.comparison.view'].create({
                    'supplier_id': par.id,
                    'cur_stock_value': cur_stock_value,
                    'prv_stock_value': prv_stock_value,
                    'prv1_stock_value': prv1_stock_value,
                    'cur_stock': cur_stock,
                    'open_order': open_order,
                    'total_stock': cur_stock+open_order,
                })
                data_list.append(compare.id)
            return {
                'name': 'Supplier purchase Comparison',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.comparison.view',
                'views': [[self.env.ref('purchase_comparison.purchase_compare_tree').id, 'tree']],
                'domain': [('id', 'in', data_list)],
                'target': 'main',
            }
        elif self.b_type == 'monthly' and self.summary:
            self.env['purchase.comparison.view'].search([]).unlink()
            todays_date = date.today()
            cur_yr = todays_date.year
            data_list = []
            start_date = datetime.strptime('01-01-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('31-01-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-01-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('31-01-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-01-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('31-01-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "January",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-02-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('28-02-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-02-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('28-02-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-02-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('28-02-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "February",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-03-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('31-03-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-03-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('31-03-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-03-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('31-03-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "March",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-04-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('30-04-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-04-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('30-04-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-04-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('30-04-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "April",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-05-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('31-05-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-05-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('31-05-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-05-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('31-05-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "May",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-06-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('30-06-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-06-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('30-06-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-06-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('30-06-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "June",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-07-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('31-07-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-07-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('31-07-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-07-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('31-07-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "July",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-08-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('31-08-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-08-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('31-08-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-08-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('31-08-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "August",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-09-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('30-09-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-09-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('30-09-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-09-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('30-09-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "September",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-10-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('31-10-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-10-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('31-10-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-10-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('31-10-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "October",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-11-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('30-11-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-11-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('30-11-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-11-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('30-11-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "November",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            start_date = datetime.strptime('01-12-' + str(cur_yr - 2), '%d-%m-%Y')
            end_date = datetime.strptime('31-12-' + str(cur_yr - 2), '%d-%m-%Y')
            prv_1 = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-12-' + str(cur_yr - 1), '%d-%m-%Y')
            end_date = datetime.strptime('31-12-' + str(cur_yr - 1), '%d-%m-%Y')
            prv = self.get_stock_value(start_date, end_date,self.vendor_id)
            start_date = datetime.strptime('01-12-' + str(cur_yr), '%d-%m-%Y')
            end_date = datetime.strptime('31-12-' + str(cur_yr), '%d-%m-%Y')
            cur = self.get_stock_value(start_date, end_date,self.vendor_id)
            compare = self.env['purchase.comparison.view'].create({
                'month': "December",
                'cur_yr': cur,
                'cur_yr_1': prv,
                'cur_yr_2': prv_1,
            })
            data_list.append(compare.id)
            return {
                'name': 'Supplier purchase Comparison',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.comparison.view',
                'views': [[self.env.ref('purchase_comparison.purchase_compare_monthly_tree_vertical').id, 'tree']],
                # 'domain': [('id', 'in', data_list)],
                # 'res_id': compare.id,
                'target': 'main',
            }
        elif self.b_type == 'monthly':
            todays_date = date.today()
            cur_yr = todays_date.year
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            for par in partner:
                j_start_date1 = datetime.strptime('01-01-' + str(cur_yr - 1), '%d-%m-%Y')
                j_end_date1 = datetime.strptime('31-01-' + str(cur_yr - 1), '%d-%m-%Y')
                j_prv = self.get_cur_stock_value(par, j_start_date1, j_end_date1)
                j_start_date1 = datetime.strptime('01-01-' + str(cur_yr), '%d-%m-%Y')
                j_end_date1 = datetime.strptime('31-01-' + str(cur_yr), '%d-%m-%Y')
                j_cur = self.get_cur_stock_value(par, j_start_date1, j_end_date1)
                j_per = (j_cur - j_prv) / j_prv * 100 if j_prv != 0 else 0

                start_date1 = datetime.strptime('01-02-' + str(cur_yr - 1), '%d-%m-%Y')
                end_date1 = datetime.strptime('28-02-' + str(cur_yr - 1), '%d-%m-%Y')
                prv = self.get_cur_stock_value(par, start_date1, end_date1)
                start_date1 = datetime.strptime('01-02-' + str(cur_yr), '%d-%m-%Y')
                end_date1 = datetime.strptime('28-02-' + str(cur_yr), '%d-%m-%Y')
                cur = self.get_cur_stock_value(par, start_date1, end_date1)
                per = (cur - prv) / prv * 100 if prv != 0 else 0

                mr_start_date1 = datetime.strptime('01-03-' + str(cur_yr - 1), '%d-%m-%Y')
                mr_end_date1 = datetime.strptime('31-03-' + str(cur_yr - 1), '%d-%m-%Y')
                mr_prv = self.get_cur_stock_value(par, mr_start_date1, mr_end_date1)
                mr_start_date1 = datetime.strptime('01-03-' + str(cur_yr), '%d-%m-%Y')
                mr_end_date1 = datetime.strptime('31-03-' + str(cur_yr), '%d-%m-%Y')
                mr_cur = self.get_cur_stock_value(par, mr_start_date1, mr_end_date1)
                mr_per = (mr_cur - mr_prv) / mr_prv * 100 if mr_prv != 0 else 0

                ap_start_date1 = datetime.strptime('01-04-' + str(cur_yr - 1), '%d-%m-%Y')
                ap_end_date1 = datetime.strptime('30-04-' + str(cur_yr - 1), '%d-%m-%Y')
                ap_prv = self.get_cur_stock_value(par, ap_start_date1, ap_end_date1)
                ap_start_date1 = datetime.strptime('01-04-' + str(cur_yr), '%d-%m-%Y')
                ap_end_date1 = datetime.strptime('30-04-' + str(cur_yr), '%d-%m-%Y')
                ap_cur = self.get_cur_stock_value(par, ap_start_date1, ap_end_date1)
                ap_per = (ap_cur - ap_prv) / ap_prv * 100 if prv != 0 else 0

                my_start_date1 = datetime.strptime('01-05-' + str(cur_yr - 1), '%d-%m-%Y')
                my_end_date1 = datetime.strptime('31-05-' + str(cur_yr - 1), '%d-%m-%Y')
                my_prv = self.get_cur_stock_value(par, my_start_date1, my_end_date1)
                my_start_date1 = datetime.strptime('01-05-' + str(cur_yr), '%d-%m-%Y')
                my_end_date1 = datetime.strptime('31-05-' + str(cur_yr), '%d-%m-%Y')
                my_cur = self.get_cur_stock_value(par, my_start_date1, my_end_date1)
                my_per = (my_cur - my_prv) / prv * 100 if my_prv != 0 else 0

                jn_start_date1 = datetime.strptime('01-06-' + str(cur_yr - 1), '%d-%m-%Y')
                jn_end_date1 = datetime.strptime('30-06-' + str(cur_yr - 1), '%d-%m-%Y')
                jn_prv = self.get_cur_stock_value(par, jn_start_date1, jn_end_date1)
                jn_start_date1 = datetime.strptime('01-06-' + str(cur_yr), '%d-%m-%Y')
                jn_end_date1 = datetime.strptime('30-06-' + str(cur_yr), '%d-%m-%Y')
                jn_cur = self.get_cur_stock_value(par, jn_start_date1, jn_end_date1)
                jn_per = (jn_cur - jn_prv) / jn_prv * 100 if prv != 0 else 0

                jl_start_date1 = datetime.strptime('01-07-' + str(cur_yr - 1), '%d-%m-%Y')
                jl_end_date1 = datetime.strptime('30-07-' + str(cur_yr - 1), '%d-%m-%Y')
                jl_prv = self.get_cur_stock_value(par, jl_start_date1, jl_end_date1)
                jl_start_date1 = datetime.strptime('01-07-' + str(cur_yr), '%d-%m-%Y')
                jl_end_date1 = datetime.strptime('30-07-' + str(cur_yr), '%d-%m-%Y')
                jl_cur = self.get_cur_stock_value(par, jl_start_date1, jl_end_date1)
                jl_per = (jl_cur - jl_prv) / jl_prv * 100 if prv != 0 else 0

                au_start_date1 = datetime.strptime('01-08-' + str(cur_yr - 1), '%d-%m-%Y')
                au_end_date1 = datetime.strptime('31-08-' + str(cur_yr - 1), '%d-%m-%Y')
                au_prv = self.get_cur_stock_value(par, au_start_date1, au_end_date1)
                au_start_date1 = datetime.strptime('01-08-' + str(cur_yr), '%d-%m-%Y')
                au_end_date1 = datetime.strptime('31-08-' + str(cur_yr), '%d-%m-%Y')
                au_cur = self.get_cur_stock_value(par, au_start_date1, au_end_date1)
                au_per = (au_cur - au_prv) / au_prv * 100 if prv != 0 else 0

                sp_start_date1 = datetime.strptime('01-09-' + str(cur_yr - 1), '%d-%m-%Y')
                sp_end_date1 = datetime.strptime('30-09-' + str(cur_yr - 1), '%d-%m-%Y')
                sp_prv = self.get_cur_stock_value(par, sp_start_date1, sp_end_date1)
                sp_start_date1 = datetime.strptime('01-09-' + str(cur_yr), '%d-%m-%Y')
                sp_end_date1 = datetime.strptime('30-09-' + str(cur_yr), '%d-%m-%Y')
                sp_cur = self.get_cur_stock_value(par, sp_start_date1, sp_end_date1)
                sp_per = (sp_cur - sp_prv) / sp_prv * 100 if prv != 0 else 0

                oc_start_date1 = datetime.strptime('01-10-' + str(cur_yr - 1), '%d-%m-%Y')
                oc_end_date1 = datetime.strptime('31-10-' + str(cur_yr - 1), '%d-%m-%Y')
                oc_prv = self.get_cur_stock_value(par, oc_start_date1, oc_end_date1)
                oc_start_date1 = datetime.strptime('01-10-' + str(cur_yr), '%d-%m-%Y')
                oc_end_date1 = datetime.strptime('31-10-' + str(cur_yr), '%d-%m-%Y')
                oc_cur = self.get_cur_stock_value(par, oc_start_date1, oc_end_date1)
                oc_per = (oc_cur - oc_prv) / oc_prv * 100 if prv != 0 else 0

                nv_start_date1 = datetime.strptime('01-11-' + str(cur_yr - 1), '%d-%m-%Y')
                nv_end_date1 = datetime.strptime('30-11-' + str(cur_yr - 1), '%d-%m-%Y')
                nv_prv = self.get_cur_stock_value(par, nv_start_date1, nv_end_date1)
                nv_start_date1 = datetime.strptime('01-11-' + str(cur_yr), '%d-%m-%Y')
                nv_end_date1 = datetime.strptime('30-11-' + str(cur_yr), '%d-%m-%Y')
                nv_cur = self.get_cur_stock_value(par, nv_start_date1, nv_end_date1)
                nv_per = (nv_cur - nv_prv) / nv_prv * 100 if prv != 0 else 0

                dec_start_date1 = datetime.strptime('01-12-' + str(cur_yr - 1), '%d-%m-%Y')
                dec_end_date1 = datetime.strptime('31-12-' + str(cur_yr - 1), '%d-%m-%Y')
                dec_prv = self.get_cur_stock_value(par, dec_start_date1, dec_end_date1)
                dec_start_date1 = datetime.strptime('01-12-' + str(cur_yr), '%d-%m-%Y')
                dec_end_date1 = datetime.strptime('31-12-' + str(cur_yr), '%d-%m-%Y')
                dec_cur = self.get_cur_stock_value(par, dec_start_date1, dec_end_date1)
                dec_per = (dec_cur - dec_prv) / dec_prv * 100 if prv != 0 else 0

                # print(pe)

                compare = self.env['purchase.comparison.view'].create({
                    'supplier_id': par.id,
                    'feb_p': prv,
                    'feb': cur,
                    'up_down_2': per,
                    'jan_p': j_prv,
                    'jan': j_cur,
                    'up_down_1': j_per,
                    'march_p': mr_prv,
                    'march': mr_cur,
                    'up_down_3': mr_per,
                    'april_p': ap_prv,
                    'april': ap_cur,
                    'up_down_4': ap_per,
                    'may_p': my_prv,
                    'may': my_cur,
                    'up_down_5': my_per,
                    'june_p': jn_prv,
                    'june': jn_cur,
                    'up_down_6': jn_per,
                    'july_p': jl_prv,
                    'july': jl_cur,
                    'up_down_7': jl_per,
                    'aug_p': au_prv,
                    'aug': au_cur,
                    'up_down_8': au_per,
                    'sept_p': sp_prv,
                    'sept': sp_cur,
                    'up_down_9': sp_per,
                    'oct_p': oc_prv,
                    'oct': oc_cur,
                    'up_down_10': oc_per,
                    'nov_p': nv_prv,
                    'nov': nv_cur,
                    'up_down_11': nv_per,
                    'dec_p': dec_prv,
                    'dec': dec_cur,
                    'up_down_12': dec_per,
                })
                data_list.append(compare.id)
            return {
                'name': 'Supplier purchase Comparison',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.comparison.view',
                'views': [[self.env.ref('purchase_comparison.purchase_compare_monthly_tree').id, 'tree']],
                'domain': [('id', 'in', data_list)],
                # 'res_id': compare.id,
                'target': 'main',
            }
        elif self.b_type == 'quarter_wise':
            todays_date = date.today()
            cur_yr = todays_date.year
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            for par in partner:
                q1_start_date1 = datetime.strptime('01-01-' + str(cur_yr - 1), '%d-%m-%Y')
                q1_end_date1 = datetime.strptime('31-03-' + str(cur_yr - 1), '%d-%m-%Y')
                q1_prv = self.get_cur_stock_value(par, q1_start_date1, q1_end_date1)
                q1_start_date1 = datetime.strptime('01-01-' + str(cur_yr), '%d-%m-%Y')
                q1_end_date1 = datetime.strptime('31-03-' + str(cur_yr), '%d-%m-%Y')
                q1_cur = self.get_cur_stock_value(par, q1_start_date1, q1_end_date1)
                q1_per = (q1_cur - q1_prv) / q1_prv * 100 if q1_prv != 0 else 0

                q2_start_date1 = datetime.strptime('01-04-' + str(cur_yr - 1), '%d-%m-%Y')
                q2_end_date1 = datetime.strptime('30-06-' + str(cur_yr - 1), '%d-%m-%Y')
                q2_prv = self.get_cur_stock_value(par, q2_start_date1, q2_end_date1)
                q2_start_date1 = datetime.strptime('01-04-' + str(cur_yr), '%d-%m-%Y')
                q2_end_date1 = datetime.strptime('30-06-' + str(cur_yr), '%d-%m-%Y')
                q2_cur = self.get_cur_stock_value(par, q2_start_date1, q2_end_date1)
                q2_per = (q2_cur - q2_prv) / q2_prv * 100 if q2_prv != 0 else 0

                q3_start_date1 = datetime.strptime('01-07-' + str(cur_yr - 1), '%d-%m-%Y')
                q3_end_date1 = datetime.strptime('30-09-' + str(cur_yr - 1), '%d-%m-%Y')
                q3_prv = self.get_cur_stock_value(par, q3_start_date1, q3_end_date1)
                q3_start_date1 = datetime.strptime('01-07-' + str(cur_yr), '%d-%m-%Y')
                q3_end_date1 = datetime.strptime('30-09-' + str(cur_yr), '%d-%m-%Y')
                q3_cur = self.get_cur_stock_value(par, q3_start_date1, q3_end_date1)
                q3_per = (q3_cur - q3_prv) / q3_prv * 100 if q3_prv != 0 else 0

                q4_start_date1 = datetime.strptime('01-10-' + str(cur_yr - 1), '%d-%m-%Y')
                q4_end_date1 = datetime.strptime('31-12-' + str(cur_yr - 1), '%d-%m-%Y')
                q4_prv = self.get_cur_stock_value(par, q4_start_date1, q4_end_date1)
                q4_start_date1 = datetime.strptime('01-10-' + str(cur_yr), '%d-%m-%Y')
                q4_end_date1 = datetime.strptime('31-12-' + str(cur_yr), '%d-%m-%Y')
                q4_cur = self.get_cur_stock_value(par, q4_start_date1, q4_end_date1)
                q4_per = (q4_cur - q4_prv) / q4_prv * 100 if q4_prv != 0 else 0

                compare = self.env['purchase.comparison.view'].create({
                    'supplier_id': par.id,
                    'q1': q1_cur,
                    'q1_p': q1_prv,
                    'up_down_q1': q1_per,
                    'q2': q2_cur,
                    'q2_p': q2_prv,
                    'up_down_q2': q2_per,
                    'q3': q3_cur,
                    'q3_p': q3_prv,
                    'up_down_q3': q3_per,
                    'q4': q4_cur,
                    'q4_p': q4_prv,
                    'up_down_q4': q4_per,

                })

                data_list.append(compare.id)
            return {
                'name': 'Supplier purchase Comparison',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.comparison.view',
                'views': [[self.env.ref('purchase_comparison.purchase_compare_quartly_tree').id, 'tree']],
                'domain': [('id', 'in', data_list)],
                # 'res_id': compare.id,
                'target': 'main',
            }
        elif self.b_type == 'date_range':
            partner = self.env['res.partner'].search([('supplier_rank', '>', 0)])
            for par in partner:
                cur = self.get_cur_stock_value(par, self.date_from, self.date_to)
                compare = self.env['purchase.comparison.view'].create({
                    'supplier_id': par.id,
                    'range_total': cur,
                })

                data_list.append(compare.id)
            return {
                'name': 'Supplier purchase Comparison',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.comparison.view',
                'views': [[self.env.ref('purchase_comparison.purchase_compare_date_tree').id, 'tree']],
                'domain': [('id', 'in', data_list)],
                # 'res_id': compare.id,
                'target': 'main',
            }
