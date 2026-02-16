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

class InventoryWizard(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'salesmanwise.summary'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    @api.model
    def year_selection(self):
        year = 2020  # replace 2000 with your a start year
        year_list = []
        while year != 2051:  # replace 2030 with your end year
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    def get_year(self):
        return str(datetime.now().year)

    report_type = fields.Selection([('summary','Summary'),('detailed','Detailed')],default='summary')
    year = fields.Selection(year_selection,string="Year",default=get_year,)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    date_from = fields.Date()
    date_end = fields.Date(default=fields.Date.to_string(date.today()))
    saleman_id = fields.Many2one('res.users')

    @api.onchange('year')
    def get_start_year(self):
        if self.year:
            date_start = '01-01-' + str(self.year)
            date_end = '31-12-' + str(self.year)
            self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
            self.date_end = datetime.strptime(date_end, '%d-%m-%Y')

    def print_xlsx(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Salesman wise Report'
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
        bold = workbook.add_format({'bold': True,'align': 'center'})
        bold_left = workbook.add_format({'bold': True, 'align': 'left'})
        blue_grp_gs = workbook.add_format({'bg_color': '#3693ef', 'align': 'center'})
        l_blue_grp_gs = workbook.add_format({'bg_color': '#92c4e7', 'align': 'center'})
        green_grp_gs = workbook.add_format({'bg_color': '#8fdfa0', 'align': 'center'})
        violet_grp_gs = workbook.add_format({'bg_color': '#b7a3cd', 'align': 'center'})
        if self.report_type == 'summary':
            text_bold = workbook.add_format({'align': 'center', 'bold': True})
            reorder_sheet = workbook.add_worksheet("Salesman wise Summary")
            row = 0
            reorder_sheet.write(row, 10,'SALESMAN WISE REPORT', bold)
            row += 1
            reorder_sheet.write(row, 10, 'From:'+str(self.date_from) + '- To:'+str(self.date_end), bold)
            reorder_sheet.write(row, 1, '', bold)
            reorder_sheet.write(row, 2, '', bold)
            row += 1
            reorder_sheet.write(row, 3, '', l_blue_grp_gs)
            reorder_sheet.write(row, 4, '', l_blue_grp_gs)
            reorder_sheet.write(row, 5, 'Target', l_blue_grp_gs)
            reorder_sheet.write(row, 6, '', l_blue_grp_gs)
            reorder_sheet.write(row, 7, '', l_blue_grp_gs)
            reorder_sheet.write(row, 8, '', green_grp_gs)
            reorder_sheet.write(row, 9, '', green_grp_gs)
            reorder_sheet.write(row, 10, 'Actual', green_grp_gs)
            reorder_sheet.write(row, 11, '', green_grp_gs)
            reorder_sheet.write(row, 12, '', green_grp_gs)
            reorder_sheet.write(row, 13, '', violet_grp_gs)
            reorder_sheet.write(row, 14, '', violet_grp_gs)
            reorder_sheet.write(row, 15, '', violet_grp_gs)
            reorder_sheet.write(row, 16, '', violet_grp_gs)
            reorder_sheet.write(row, 17, '', violet_grp_gs)
            reorder_sheet.write(row, 18, 'DIFFERENCE', violet_grp_gs)
            reorder_sheet.write(row, 19, '', violet_grp_gs)
            reorder_sheet.write(row, 20, '', violet_grp_gs)
            reorder_sheet.write(row, 21, '', violet_grp_gs)
            reorder_sheet.write(row, 22, '', violet_grp_gs)
            row += 1
            reorder_sheet.write(row, 0, 'SL', blue_grp_gs)
            reorder_sheet.write(row, 1, 'Sales man', blue_grp_gs)
            reorder_sheet.write(row, 2, 'Brand', blue_grp_gs)
            reorder_sheet.write(row, 3, 'Q1', l_blue_grp_gs)
            reorder_sheet.write(row, 4, 'Q2', l_blue_grp_gs)
            reorder_sheet.write(row, 5, 'Q3', l_blue_grp_gs)
            reorder_sheet.write(row, 6, 'Q4', l_blue_grp_gs)
            reorder_sheet.write(row, 7, 'Total', l_blue_grp_gs)
            reorder_sheet.write(row, 8, 'Q1', green_grp_gs)
            reorder_sheet.write(row, 9, 'Q2', green_grp_gs)
            reorder_sheet.write(row, 10, 'Q3', green_grp_gs)
            reorder_sheet.write(row, 11, 'Q4', green_grp_gs)
            reorder_sheet.write(row, 12, 'Total', green_grp_gs)
            reorder_sheet.write(row, 13, 'Q1', violet_grp_gs)
            reorder_sheet.write(row, 14, '%', violet_grp_gs)
            reorder_sheet.write(row, 15, 'Q2', violet_grp_gs)
            reorder_sheet.write(row, 16, '%', violet_grp_gs)
            reorder_sheet.write(row, 17, 'Q3', violet_grp_gs)
            reorder_sheet.write(row, 18, '%', violet_grp_gs)
            reorder_sheet.write(row, 19, 'Q4', violet_grp_gs)
            reorder_sheet.write(row, 20, '%', violet_grp_gs)
            reorder_sheet.write(row, 21, 'Total', violet_grp_gs)
            reorder_sheet.write(row, 22, '%', violet_grp_gs)
            if self.saleman_id:
                salesman_id = self.saleman_id
            else:
                salesman_id = self.env['res.users'].search([])
            brand_id = self.env['product.manufacturer'].search([])
            inc = 1
            for salesman in salesman_id:
                for brand in brand_id:
                    target = self.env['salesman.target'].search([('sales_person_id','=',salesman.id),('year','=',self.year),('brand_id','=',brand.id)],limit=1)
                    if len(target)>0:
                        date_start = datetime.strptime('01-01-' + str(self.year), '%d-%m-%Y')
                        date_end = datetime.strptime('31-03-' + str(self.year), '%d-%m-%Y')
                        q1= self.get_sale_lines_total(salesman,brand,date_start,date_end)
                        date_start = datetime.strptime('01-04-' + str(self.year), '%d-%m-%Y')
                        date_end = datetime.strptime('30-06-' + str(self.year), '%d-%m-%Y')
                        q2= self.get_sale_lines_total(salesman,brand,date_start,date_end)
                        date_start = datetime.strptime('01-07-' + str(self.year), '%d-%m-%Y')
                        date_end = datetime.strptime('30-09-' + str(self.year), '%d-%m-%Y')
                        q3= self.get_sale_lines_total(salesman,brand,date_start,date_end)
                        date_start = datetime.strptime('01-10-' + str(self.year), '%d-%m-%Y')
                        date_end = datetime.strptime('31-12-' + str(self.year), '%d-%m-%Y')
                        q4= self.get_sale_lines_total(salesman,brand,date_start,date_end)
                        row += 1
                        reorder_sheet.write(row, 0, inc, bold)
                        inc += 1
                        reorder_sheet.set_column(row, 1, 20)
                        reorder_sheet.write(row, 1, salesman.partner_id.name, bold_left)
                        reorder_sheet.set_column(row, 2, 20)
                        reorder_sheet.write(row, 2, brand.name, bold_left)
                        reorder_sheet.set_column(row, 3, 10)
                        reorder_sheet.write(row, 3, target.q1_target, bold)
                        reorder_sheet.write(row, 4, target.q2_target, bold)
                        reorder_sheet.write(row, 5, target.q3_target, bold)
                        reorder_sheet.write(row, 6, target.q4_target, bold)
                        reorder_sheet.write(row, 7, target.grand_total, bold)
                        reorder_sheet.write(row, 8, q1, bold)
                        reorder_sheet.write(row, 9, q2, bold)
                        reorder_sheet.write(row, 10, q3, bold)
                        reorder_sheet.write(row, 11, q4, bold)
                        reorder_sheet.write(row, 12, q1+q2+q3+q4, bold)
                        reorder_sheet.write(row, 13, target.q1_target - q1, bold)
                        reorder_sheet.write(row, 14, (q1/target.q1_target) * 100 if target.q1_target else 0.00, bold)
                        reorder_sheet.write(row, 15, target.q2_target - q2, bold)
                        reorder_sheet.write(row, 16, (q2/target.q2_target) * 100 if target.q2_target else 0.00, bold)
                        reorder_sheet.write(row, 17, target.q3_target - q3, bold)
                        reorder_sheet.write(row, 18, (q3/target.q3_target) * 100 if target.q3_target else 0.00, bold)
                        reorder_sheet.write(row, 19, target.q4_target - q4, bold)
                        reorder_sheet.write(row, 20, (q4/target.q4_target) * 100 if target.q4_target else 0.00, bold)
                        reorder_sheet.write(row, 21, target.grand_total - (q1+q2+q3+q4) , bold)
                        print("q1+q2+q3+q4-->>",q1+q2+q3+q4)
                        print("target.grand_total", target.grand_total)
                        print((q1+q2+q3+q4)/target.grand_total)
                        reorder_sheet.write(row, 22, ((q1+q2+q3+q4)/target.grand_total)*100 if target.grand_total else 0.00 , bold)
        else:
            text_bold = workbook.add_format({'align': 'left', 'bold': True})
            bold= workbook.add_format({'align': 'right', 'bold': True})
            reorder_sheet = workbook.add_worksheet("Salesman wise Detailed")
            row = 0
            reorder_sheet.write(row, 5, 'SALESMAN WISE REPORT-Detailed', bold)
            row += 1
            reorder_sheet.write(row, 5, 'From:'+str(self.date_from) + '- To:'+str(self.date_end), bold)
            reorder_sheet.write(row, 1, '', bold)
            reorder_sheet.write(row, 2, '', bold)
            row += 1
            reorder_sheet.write(row, 0, 'SL', blue_grp_gs)
            reorder_sheet.set_column(row, 1, 20)
            reorder_sheet.write(row, 1, 'Sales man', blue_grp_gs)
            reorder_sheet.set_column(row, 2, 20)
            reorder_sheet.write(row, 2, 'Customer Name', blue_grp_gs)
            reorder_sheet.set_column(row, 3, 20)
            reorder_sheet.write(row, 3, 'Brand', blue_grp_gs)
            reorder_sheet.set_column(row, 1, 10)
            reorder_sheet.write(row, 4, 'Sales', blue_grp_gs)
            reorder_sheet.write(row, 5, 'Sales Return', blue_grp_gs)
            reorder_sheet.write(row, 6, 'Net Sales', blue_grp_gs)
            reorder_sheet.write(row, 7, 'Margin', blue_grp_gs)
            reorder_sheet.write(row, 8, 'Margin %', blue_grp_gs)
            row += 1
            if self.saleman_id:
                salesman_id = self.saleman_id
            else:
                salesman_id = self.env['res.users'].search([])
            brand_id = self.env['product.manufacturer'].search([])
            inc = 1
            for salesman in salesman_id:
                for brand in brand_id:
                    customer_wise = self.get_sales_detailes(salesman, brand, self.date_from, self.date_end)
                    print(customer_wise)
                    for data in customer_wise:
                        reorder_sheet.write(row, 0, inc, bold)
                        inc += 1
                        reorder_sheet.write(row, 1, data['sales_man'], text_bold)
                        reorder_sheet.write(row, 2, data['partner'], text_bold)
                        reorder_sheet.write(row, 3,data['brand'], text_bold)
                        reorder_sheet.write(row, 4, data['sales_tot'], bold)
                        reorder_sheet.write(row, 5, data['rtn_tot'], bold)
                        reorder_sheet.write(row, 6, data['net'], bold)
                        reorder_sheet.write(row, 7, data['margin'], bold)
                        reorder_sheet.write(row, 8, data['percnt'], bold)
                        row += 1

    def get_sales_detailes(self,salesman,brand,date_start,date_end):
        sale_line = self.env['account.move.line'].search([('move_id.user_id', '=', salesman.id),('product_id.brand_id', '=', brand.id),('move_id.invoice_date','<=', date_end),('move_id.invoice_date','>=', date_start),('move_id.state','=','posted'),('move_id.move_type', '=', 'out_invoice')],order='partner_id desc')
        data_list = []
        if len(sale_line)>0:
            partner = sale_line[0].partner_id.id
            inr = 0
            sale_tot=0
            rtn_tot = 0
            cost = 0
            while (inr < len(sale_line)):
                if sale_line[inr].partner_id.id == partner:
                    sale_tot += sale_line[inr].price_subtotal
                    cost += sale_line[inr].quantity * sale_line[inr].product_id.standard_price
                else:
                    rtn_line = self.env['account.move.line'].search(
                        [('move_id.user_id', '=', salesman.id), ('product_id.brand_id', '=', brand.id),
                         ('move_id.invoice_date', '<=', date_end), ('move_id.invoice_date', '>=', date_start),
                         ('move_id.state', '=', 'posted'), ('move_id.move_type', '=', 'out_refund'),('move_id.partner_id', '=', partner)])
                    rtn_tot = sum(rtn_line.mapped('price_subtotal'))
                    data_list.append({'sales_man':salesman.partner_id.name,'partner':sale_line[inr-1].partner_id.name,'brand':brand.name,'sales_tot':sale_tot,'rtn_tot':rtn_tot,'net':sale_tot-rtn_tot,'margin':((sale_tot)-cost)/(sale_tot),'percnt':(((sale_tot)-cost)/(sale_tot))*100})
                    partner = sale_line[inr].partner_id.id
                    sale_tot = 0
                    cost = 0
                    sale_tot += sale_line[inr].price_subtotal
                    cost += sale_line[inr].quantity * sale_line[inr].product_id.standard_price
                inr+=1
            rtn_line = self.env['account.move.line'].search(
                [('move_id.user_id', '=', salesman.id), ('product_id.brand_id', '=', brand.id),
                 ('move_id.invoice_date', '<=', date_end), ('move_id.invoice_date', '>=', date_start),
                 ('move_id.state', '=', 'posted'), ('move_id.move_type', '=', 'out_refund'),
                 ('move_id.partner_id', '=', sale_line[inr - 1].partner_id.id)])
            rtn_tot = sum(rtn_line.mapped('price_subtotal'))
            if sale_tot == 0:
                data_list.append({'sales_man': salesman.partner_id.name, 'partner': sale_line[inr - 1].partner_id.name,
                              'brand': brand.name, 'sales_tot': sale_tot, 'rtn_tot': rtn_tot,'net':sale_tot-rtn_tot,'margin':0,'percnt':0})
            else:
                data_list.append({'sales_man': salesman.partner_id.name, 'partner': sale_line[inr - 1].partner_id.name,
                              'brand': brand.name, 'sales_tot': sale_tot, 'rtn_tot': rtn_tot,'net':sale_tot-rtn_tot,'margin':((sale_tot)-cost)/(sale_tot),'percnt':(((sale_tot)-cost)/(sale_tot))*100})


        return  data_list



    def get_sale_lines_total(self,salesman,brand,date_start,date_end):
        sale_line = self.env['account.move.line'].search([('move_id.user_id', '=', salesman.id),('product_id.brand_id', '=', brand.id),('move_id.invoice_date','<=', date_end),('move_id.invoice_date','>=', date_start),('move_id.state','=','posted'),('move_id.move_type', '=', 'out_invoice')])
        sale_tot =sum(sale_line.mapped('price_subtotal'))
        rtn_line = self.env['account.move.line'].search([('move_id.user_id', '=', salesman.id),('product_id.brand_id', '=', brand.id),('move_id.invoice_date','<=', date_end),('move_id.invoice_date','>=', date_start),('move_id.state','=','posted'),('move_id.move_type', '=', 'out_refund')])
        rtn_tot = sum(rtn_line.mapped('price_subtotal'))
        print(sale_tot - rtn_tot)
        return sale_tot - rtn_tot