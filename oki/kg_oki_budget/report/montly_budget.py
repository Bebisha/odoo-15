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

class BudgetWizard(models.TransientModel):
    """Budget wizard."""

    _name = 'monthly.budget'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    budget_year_id = fields.Many2one('crossovered.budget.year',domain="[('state','=','confirm')]")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_xlsx(self):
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
        report_name = 'Monthly Budget Report'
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

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        bold = workbook.add_format({'bold': True})
        cs_grp_gs = workbook.add_format({'color': 'red', 'align': 'center'})
        text_bold = workbook.add_format({'align': 'center', 'bold': True})
        reorder_sheet = workbook.add_worksheet("MONTHLY REPORT")
        row = 0
        reorder_sheet.write(row, 3, 'MONTHLY BUDGET REPORT', cs_grp_gs)
        row += 1
        reorder_sheet.write(row, 0, self.company_id.name, bold)
        row += 2
        reorder_sheet.set_column(row, 1, 15)
        reorder_sheet.write(row, 1, 'Budgetary Position', bold)
        col = 2
        for line in self.budget_year_id.budget_line_ids:
            reorder_sheet.set_column(row, col, 15)
            reorder_sheet.write(row, col, line.budget_id.name, bold)
            col += 1
        col = 1
        row += 1
        srow = row
        total = 0
        if len(self.budget_year_id.budget_line_ids) >= 1:
            first_budget = self.budget_year_id.budget_line_ids[0]
            for bline in first_budget.budget_id.crossovered_budget_line:
                reorder_sheet.write(row, col, bline.general_budget_id.name, bold)
                reorder_sheet.write(row, col+1, bline.planned_amount, bold)
                total += bline.planned_amount
                row += 1
            reorder_sheet.write(row, col, "Total", bold)
            reorder_sheet.write(row, col+1, total, bold)
        row = srow
        col = col + 2
        for budget in self.budget_year_id.budget_line_ids:
            total = 0
            if first_budget != budget:
                for bline in budget.budget_id.crossovered_budget_line:
                    reorder_sheet.write(row, col, bline.planned_amount, bold)
                    total += bline.planned_amount
                    row += 1
                reorder_sheet.write(row, col, total, bold)
                row = srow
                col += 1


    def print_view(self):
        return {
            'name': 'Budget',
            'res_model': 'crossovered.budget.lines',
            'type': 'ir.actions.act_window',
            'domain':[('id','in',self.budget_year_id.budget_line_ids.budget_id.crossovered_budget_line.ids)],
            'context': {'search_default_group_crossevered_ledger_id': True,'search_default_filter_not_cancelled':True},
            'view_type': 'pivot',
            'view_mode': 'pivot,list',
            'target': 'main'}



