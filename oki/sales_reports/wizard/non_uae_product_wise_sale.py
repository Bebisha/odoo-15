import time
from odoo.tools import float_is_zero
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_repr
import xlsxwriter
from io import BytesIO
import calendar

try:
	from base64 import encodebytes
except ImportError:
	from base64 import encodestring as encodebytes

class InventoryWizard(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'prdct.sales.comparison'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    date_from = fields.Date()
    date_end = fields.Date(default=fields.Date.to_string(date.today()))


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
        report_name = 'Sales Comparison Report'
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
        cs_grp_gs = workbook.add_format({'color': 'black', 'align': 'center','bold': True})
        text_bold = workbook.add_format({'align': 'center', 'bold': True,'border':1})
        text_normal_left = workbook.add_format({'align': 'left', 'border': 1})
        text_normal_right = workbook.add_format({'align': 'right', 'border': 1})
        text_normal_center = workbook.add_format({'align': 'center', 'border': 1})
        sale_sheet = workbook.add_worksheet("SALES COMPARISON")
        row = 0
        sale_sheet.write(row, 3, self.company_id.name, cs_grp_gs)
        row = 1
        sale_sheet.write(row, 3, 'OKI Product wise Sales To Non UAE Countries from: '+str(datetime.strftime(self.date_from, "%d-%m-%Y"))+" To "+str(datetime.strftime(self.date_end, "%d-%m-%Y")) , cs_grp_gs)
        row += 2
        sale_sheet.set_column(row, 1, 25)
        sale_sheet.write(row, 1, "Part No ", text_bold)
        sale_sheet.set_column(row, 2, 25)
        sale_sheet.write(row, 2, "Description ", text_bold)
        sale_sheet.set_column(row, 3, 25)
        sale_sheet.write(row, 3, "Quantity", text_bold)
        sale_sheet.set_column(row, 4, 25)
        sale_sheet.write(row, 4, "Cost Amt.", text_bold)
        sale_sheet.set_column(row, 5, 25)
        sale_sheet.write(row, 5, "Sales Amt. ", text_bold)

        move_lines = self.env['account.move.line'].search(
            [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
             ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', self.date_end),
             ('move_id.invoice_date', '>=', self.date_from),
             ('move_id.move_type', 'in', ['out_refund', 'out_invoice']),('move_id.partner_id.country_id.code', '!=','AE')])
        prduct_list = list(set(move_lines.mapped('product_id')))
        for prd in prduct_list:
            pr_move_lines =  move_lines.filtered(lambda x: x.product_id == prd)
            sales_price = 0.0
            sale_cost = 0.0
            quantity = 0.0
            for line in pr_move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price += line.quantity * line.price_unit
                    quantity += line.quantity
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price -= line.quantity * line.price_unit
                    quantity -= line.quantity
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost -= float(qty) * lot.landed_cost

            row += 1
            sale_sheet.set_column(row, 1, 25)
            sale_sheet.write(row, 1, line.product_id.default_code, text_normal_left)
            sale_sheet.set_column(row, 2, 25)
            sale_sheet.write(row, 2, line.product_id.name, text_normal_left)
            sale_sheet.set_column(row, 3, 25)
            sale_sheet.write(row, 3,quantity , text_normal_center)
            sale_sheet.set_column(row, 4, 25)
            sale_sheet.write(row, 4, sale_cost, text_normal_right)
            sale_sheet.set_column(row, 5, 25)
            sale_sheet.write(row, 5, sales_price, text_normal_right)
