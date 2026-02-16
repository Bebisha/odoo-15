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

    _name = 'inventory.flow'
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

    year = fields.Selection(year_selection,string="Year",default=get_year,)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    quarter = fields.Selection([('Q1','Q1'),('Q2','Q2'),('Q3','Q3'),('Q4','Q4')])
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    date_from = fields.Date()
    date_end = fields.Date(default=fields.Date.to_string(date.today()))
    product_ids = fields.Many2many('product.product')
    choose_date = fields.Boolean(default=False)
    summary = fields.Boolean(default=False)

    @api.onchange('quarter','year')
    def get_start_end_year(self):
        if self.quarter and self.year:
            if self.quarter =='Q1':
                date_start = '01-01-'+str(self.year)
                date_end = '31-03-'+str(self.year)
            elif self.quarter =='Q2':
                date_start = '01-04-'+str(self.year)
                date_end = '30-06-'+str(self.year)
            elif self.quarter =='Q3':
                date_start = '01-07-'+str(self.year)
                date_end = '30-09-'+str(self.year)
            elif self.quarter =='Q4':
                date_start = '01-10-'+str(self.year)
                date_end = '31-12-'+str(self.year)
            self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
            self.date_end = datetime.strptime(date_end, '%d-%m-%Y')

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
        report_name = 'Inventory Flow Report'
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

    def load_view(self):
        # if self.choose_date:
            flow_list = []
            for prd in self.product_ids:
                qrt_qty = prd.with_context({'to_date': self.date_end}).qty_available
                git_q_mnth = self.env['shipment.advice.line'].search(
                    [('shipment_id.state', '=', 'done'), ('product_id', '=', prd.id),
                     ('shipment_id.arrival_date', '>=', self.date_from),
                     ('shipment_id.arrival_date', '<=', self.date_end)])
                git_q_mnth_cost = sum(git_q_mnth.mapped('received_packaging_qty')) * prd.standard_price
                sale_q_mnth = self.env['sale.order.line'].search(
                    [('order_id.state', '=', 'sale'), ('product_id', '=', prd.id),
                     ('order_id.date_order', '>=', self.date_from), ('order_id.date_order', '<=', self.date_end),
                     ('qty_delivered', '=', 0.0)])
                sale_q_mnth_cost = sum(sale_q_mnth.mapped('product_uom_qty')) * prd.standard_price
                inv_value = (qrt_qty * prd.standard_price) + git_q_mnth_cost - sale_q_mnth_cost
                flow_view_id = self.env['inventory.flow.view'].create(
                    {'product_id': prd.id, 'date_from': self.date_from, 'date_to': self.date_end,
                     'ex_inventory': qrt_qty, 'ex_inbound': git_q_mnth_cost, 'ex_outbound':sale_q_mnth_cost,
                     'inventory_value': inv_value})
                flow_list.append(flow_view_id.id)
            action = self.env.ref('sales_reports.action_inventory_flow').read()[0]
            action['domain'] = [('id', 'in', flow_list)]
            return action


    def generate_xlsx_report(self, workbook, data=None, objs=None):
        bold = workbook.add_format({'bold': True})
        cs_grp_gs = workbook.add_format({'color': 'red', 'align': 'center'})
        text_bold = workbook.add_format({'align': 'center', 'bold': True})
        reorder_sheet = workbook.add_worksheet("SUPPLIER BRAND REPORT")
        row = 0
        float_format = workbook.add_format({
            'num_format': '0.00',  # Format for two decimal places
            'align': 'right',
            'bold': True
        })
        company_currency = self.env.company.currency_id
        # reorder_sheet.write()
        if not self.product_ids:
            self.product_ids = self.env['product.product'].search([('detailed_type','=','product')])
        if self.summary:
            if self.choose_date:
                reorder_sheet.write(row, 3, 'INVENTORY FLOW REPORT', cs_grp_gs)
                row += 1
                reorder_sheet.write(row, 0, self.company_id.name, bold)
                reorder_sheet.write(row, 4, 'Date Range', bold)
                row += 1
                reorder_sheet.write(row, 4, "  From " + str(self.date_from) + " To " + str(self.date_end), text_bold)
                row += 1
                reorder_sheet.write(row, 1, '', bold)
                reorder_sheet.write(row, 2, '', bold)
                row += 1
                reorder_sheet.set_column(row, 1, 10)
                reorder_sheet.set_column(row, 2, 10)
                reorder_sheet.write(row, 4, 'In AED', bold)
                reorder_sheet.set_column(row, 9, 13)
                reorder_sheet.write(row, 5, 'In $', bold)
                row += 1
                reorder_sheet.set_column(6, 0, 50)
                reorder_sheet.write(row, 0, 'Ex-Stock Inventory ', bold)
                usd = self.env['res.currency'].search([('name', '=', 'USD')])
                stock_value_entry = self.env['stock.valuation.layer'].search([('product_id','in',self.product_ids.ids),('create_date','<=',self.date_end)])
                stock_value = sum(stock_value_entry.mapped('value'))
                reorder_sheet.write(row, 4, stock_value, float_format)
                reorder_sheet.write(row, 5, self.currency_id.compute(stock_value, usd), float_format)
                git_q_mnth = self.env['shipment.advice.line'].search(
                    [('shipment_id.state', 'not in', ['draft','cancel']), ('product_id', 'in',self.product_ids.ids),
                     ('shipment_id.arrival_date', '>=', self.date_from),
                     ('shipment_id.arrival_date', '<=', self.date_end)])
                git_q_mnth_cost = 0
                for git in git_q_mnth:
                    git_q_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                    git.price,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
                # git_q_mnth_cost = sum(git_q_mnth.mapped('received_packaging_qty')) * prd.standard_price
                row += 1
                reorder_sheet.write(row, 0, 'Expected inbound during the month', bold)
                reorder_sheet.write(row, 4, git_q_mnth_cost, float_format)
                reorder_sheet.write(row, 5, self.currency_id.compute(git_q_mnth_cost, usd), float_format)
                sale_q_mnth_cost = 0
                sale_q_mnth = self.env['sale.order.line'].search(
                    [('order_id.state', 'not in', ['draft','cancel']), ('product_id', 'in',self.product_ids.ids),
                     ('est_ship_date', '>=', self.date_from), ('est_ship_date', '<=', self.date_end),
                     ])
                for sale in sale_q_mnth:
                    sale_q_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                    sale.price_unit,
                    company_currency,
                    self.env.company,
                    fields.Date.today()
                )
                row += 1
                reorder_sheet.write(row, 0, 'Expected outbound during the month', bold)
                reorder_sheet.write(row, 4, sale_q_mnth_cost, float_format)
                reorder_sheet.write(row, 5, self.currency_id.compute(sale_q_mnth_cost, usd), float_format)
                row += 1
                reorder_sheet.write(row, 0, 'Inventory value by end of the month', bold)
                reorder_sheet.write(row, 4, (stock_value+git_q_mnth_cost-sale_q_mnth_cost), float_format)
                reorder_sheet.write(row, 5,
                                    self.currency_id.compute((stock_value + git_q_mnth_cost - sale_q_mnth_cost),
                                                             usd), float_format)
                row += 1
            else:
                if self.quarter == 'Q1':
                    month_1 = 'Jan'
                    start_date1 = datetime.strptime('01-01-' + str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('31-01-' + str(self.year), '%d-%m-%Y')
                    month_2 = 'Feb'
                    start_date2 = datetime.strptime('01-02-' + str(self.year), '%d-%m-%Y')
                    end_date2 = datetime.strptime('28-02-' + str(self.year), '%d-%m-%Y')
                    month_3 = 'March'
                    start_date3 = datetime.strptime('01-03-' + str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('31-03-' + str(self.year), '%d-%m-%Y')
                elif self.quarter == 'Q2':
                    month_1 = 'April'
                    start_date1 = datetime.strptime('01-04-' + str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('30-04-' + str(self.year), '%d-%m-%Y')
                    month_2 = 'May'
                    start_date2 = datetime.strptime('01-05-' + str(self.year), '%d-%m-%Y')
                    end_date2 = datetime.strptime('31-05-' + str(self.year), '%d-%m-%Y')
                    month_3 = 'June'
                    start_date3 = datetime.strptime('01-06-' + str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('30-06-' + str(self.year), '%d-%m-%Y')
                elif self.quarter == 'Q3':
                    month_1 = 'July'
                    start_date1 = datetime.strptime('01-07-' + str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('31-07-' + str(self.year), '%d-%m-%Y')
                    month_2 = 'Agst'
                    start_date2 = datetime.strptime('01-08-' + str(self.year), '%d-%m-%Y')
                    end_date2 = datetime.strptime('31-08-' + str(self.year), '%d-%m-%Y')
                    month_3 = 'Sep'
                    start_date3 = datetime.strptime('01-09-' + str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('30-09-' + str(self.year), '%d-%m-%Y')
                elif self.quarter == 'Q4':
                    month_1 = 'Oct'
                    start_date1 = datetime.strptime('01-10-' + str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('31-10-' + str(self.year), '%d-%m-%Y')
                    month_2 = 'Nov'
                    start_date2 = datetime.strptime('01-11-' + str(self.year), '%d-%m-%Y')
                    end_date2 = datetime.strptime('30-11-' + str(self.year), '%d-%m-%Y')
                    month_3 = 'Dec'
                    start_date3 = datetime.strptime('01-12-' + str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('31-12-' + str(self.year), '%d-%m-%Y')
                reorder_sheet.write(row, 3, 'INVENTORY FLOW REPORT', cs_grp_gs)
                row += 1
                reorder_sheet.write(row, 0, self.company_id.name, bold)
                reorder_sheet.write(row, 1, '', bold)
                reorder_sheet.write(row, 2, '', bold)
                row += 1
                reorder_sheet.write(row, 0, 'YEAR ' + self.year, cs_grp_gs)
                row += 1
                reorder_sheet.write(row, 3, 'MONTH WISE', bold)
                reorder_sheet.write(row, 9, 'QUARTER WISE', bold)
                row += 1
                reorder_sheet.write(row, 1, month_1, bold)
                reorder_sheet.write(row, 2, month_1, bold)
                reorder_sheet.write(row, 3, month_2, bold)
                reorder_sheet.write(row, 4, month_2, bold)
                reorder_sheet.write(row, 5, month_3, bold)
                reorder_sheet.write(row, 6, month_3, bold)

                reorder_sheet.write(row, 8, "   " + month_1 + "," + month_2 + "," + month_3, text_bold)
                row += 1
                reorder_sheet.set_column(row, 1, 10)
                reorder_sheet.set_column(row, 2, 10)
                reorder_sheet.write(row, 1, 'Monthly (AED)', bold)
                reorder_sheet.write(row, 2, 'Monthly ($)', bold)
                reorder_sheet.set_column(row, 3, 10)
                reorder_sheet.write(row, 3, 'Monthly (AED)', bold)
                reorder_sheet.set_column(row, 4, 10)
                reorder_sheet.write(row, 4, 'Monthly ($)', bold)
                reorder_sheet.set_column(row, 5, 10)
                reorder_sheet.write(row, 5, 'Monthly (AED)', bold)
                reorder_sheet.set_column(row, 6, 10)
                reorder_sheet.write(row, 6, 'Monthly ($)', bold)
                reorder_sheet.set_column(row, 8, 13)
                reorder_sheet.write(row, 8, 'Quarterly (AED)', bold)
                reorder_sheet.set_column(row, 9, 13)
                reorder_sheet.write(row, 9, 'Quarterly ($)', bold)
                row += 1
                reorder_sheet.set_column(6, 0, 50)
                reorder_sheet.write(row, 0, 'Ex-Stock Inventory ', bold)
                stock_value_entry = self.env['stock.valuation.layer'].search(
                    [('product_id', 'in',self.product_ids.ids), ('create_date', '<=', end_date1)])
                m1_qty = sum(stock_value_entry.mapped('value'))
                stock_value_entry = self.env['stock.valuation.layer'].search(
                    [('product_id', 'in',self.product_ids.ids), ('create_date', '<=', end_date2)])
                m2_qty = sum(stock_value_entry.mapped('value'))
                stock_value_entry = self.env['stock.valuation.layer'].search(
                    [('product_id', 'in',self.product_ids.ids), ('create_date', '<=', end_date3)])
                m3_qty = sum(stock_value_entry.mapped('value'))
                stock_value_entry = self.env['stock.valuation.layer'].search(
                    [('product_id', 'in',self.product_ids.ids), ('create_date', '<=', self.date_end)])
                qrt_qty = sum(stock_value_entry.mapped('value'))
                usd = self.env['res.currency'].search([('name', '=', 'USD')])
                reorder_sheet.write(row, 1, m1_qty, float_format)
                reorder_sheet.write(row, 2, self.currency_id.compute(m1_qty, usd), float_format)
                reorder_sheet.write(row, 3, m2_qty, float_format)
                reorder_sheet.write(row, 4, self.currency_id.compute(m2_qty, usd), float_format)
                reorder_sheet.write(row, 5, m3_qty, float_format)
                reorder_sheet.write(row, 6, self.currency_id.compute(m3_qty, usd), float_format)
                reorder_sheet.write(row, 8, qrt_qty, float_format)
                reorder_sheet.write(row, 9, self.currency_id.compute(qrt_qty, usd), float_format)
                git_m1_mnth_cost = 0
                git_m1_mnth = self.env['shipment.advice.line'].search(
                    [('shipment_id.state', 'not in', ['draft', 'cancel']),
                     ('product_id', 'in',self.product_ids.ids),
                     ('shipment_id.arrival_date', '>=', start_date1),
                     ('shipment_id.arrival_date', '<=', end_date1)])
                for git in git_m1_mnth:
                    git_m1_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                        git.price,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                git_m2_mnth_cost = 0
                git_m2_mnth = self.env['shipment.advice.line'].search(
                    [('shipment_id.state', 'not in', ['draft', 'cancel']),
                     ('product_id', 'in',self.product_ids.ids),
                     ('shipment_id.arrival_date', '>=', start_date2),
                     ('shipment_id.arrival_date', '<=', end_date2)])
                for git in git_m2_mnth:
                    git_m2_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                        git.price,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                git_m3_mnth_cost = 0
                git_m3_mnth = self.env['shipment.advice.line'].search(
                    [('shipment_id.state', 'not in', ['draft', 'cancel']),
                     ('product_id', 'in',self.product_ids.ids),
                     ('shipment_id.arrival_date', '>=', start_date3),
                     ('shipment_id.arrival_date', '<=', end_date3)])
                for git in git_m3_mnth:
                    git_m3_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                        git.price,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                git_q_mnth_cost = 0
                git_q_mnth = self.env['shipment.advice.line'].search(
                    [('shipment_id.state', 'not in', ['draft', 'cancel']),
                     ('product_id', 'in',self.product_ids.ids),
                     ('shipment_id.arrival_date', '>=', self.date_from),
                     ('shipment_id.arrival_date', '<=', self.date_end)])
                for git in git_q_mnth:
                    git_q_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                        git.price,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                row += 1
                reorder_sheet.write(row, 0, 'Expected inbound during the month and quarter', bold)
                reorder_sheet.write(row, 1, git_m1_mnth_cost, float_format)
                reorder_sheet.write(row, 2, self.currency_id.compute(git_m1_mnth_cost, usd), float_format)
                reorder_sheet.write(row, 3, git_m2_mnth_cost, float_format)
                reorder_sheet.write(row, 4, self.currency_id.compute(git_m2_mnth_cost, usd), float_format)
                reorder_sheet.write(row, 5, git_m3_mnth_cost, float_format)
                reorder_sheet.write(row, 6, self.currency_id.compute(git_m3_mnth_cost, usd), float_format)
                reorder_sheet.write(row, 8, git_q_mnth_cost, float_format)
                reorder_sheet.write(row, 9, self.currency_id.compute(git_q_mnth_cost, usd), float_format)

                sale_m1_mnth_cost = 0
                sale_m1_mnth = self.env['sale.order.line'].search(
                    [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', 'in',self.product_ids.ids),
                     ('est_ship_date', '>=', start_date1), ('est_ship_date', '<=', end_date1),
                     ])
                for sale in sale_m1_mnth:
                    sale_m1_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                        sale.price_unit,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                sale_m2_mnth_cost = 0
                sale_m2_mnth = self.env['sale.order.line'].search(
                    [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', 'in',self.product_ids.ids),
                     ('est_ship_date', '>=', start_date2), ('est_ship_date', '<=', end_date2),
                     ])
                for sale in sale_m2_mnth:
                    sale_m2_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                        sale.price_unit,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                sale_m3_mnth_cost = 0
                sale_m3_mnth = self.env['sale.order.line'].search(
                    [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', 'in',self.product_ids.ids),
                     ('est_ship_date', '>=', start_date3), ('est_ship_date', '<=', end_date3),
                     ])
                for sale in sale_m3_mnth:
                    sale_m3_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                        sale.price_unit,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                sale_q_mnth_cost = 0
                sale_q_mnth = self.env['sale.order.line'].search(
                    [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', 'in',self.product_ids.ids),
                     ('est_ship_date', '>=', self.date_from), ('est_ship_date', '<=', self.date_end),
                     ])
                for sale in sale_q_mnth:
                    sale_q_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                        sale.price_unit,
                        company_currency,
                        self.env.company,
                        fields.Date.today()
                    )
                row += 1
                reorder_sheet.write(row, 0, 'Expected outbound during the month and quarter', bold)
                reorder_sheet.write(row, 1, sale_m1_mnth_cost, float_format)
                reorder_sheet.write(row, 2, self.currency_id.compute(sale_m1_mnth_cost, usd), float_format)
                reorder_sheet.write(row, 3, sale_m2_mnth_cost, float_format)
                reorder_sheet.write(row, 4, self.currency_id.compute(sale_m2_mnth_cost, usd), float_format)
                reorder_sheet.write(row, 5, sale_m3_mnth_cost, float_format)
                reorder_sheet.write(row, 6, self.currency_id.compute(sale_m3_mnth_cost, usd), float_format)
                reorder_sheet.write(row, 8, sale_q_mnth_cost, float_format)
                reorder_sheet.write(row, 9, self.currency_id.compute(sale_q_mnth_cost, usd), float_format)

                row += 1
                reorder_sheet.write(row, 0, 'Inventory value by end of the month and quarter', bold)
                reorder_sheet.write(row, 1, m1_qty + git_m1_mnth_cost - sale_m1_mnth_cost, bold)
                reorder_sheet.write(row, 2,
                                    self.currency_id.compute(m1_qty + git_m1_mnth_cost - sale_m1_mnth_cost, usd),
                                    float_format)
                reorder_sheet.write(row, 3, m2_qty + git_m2_mnth_cost - sale_m2_mnth_cost, float_format)
                reorder_sheet.write(row, 4,
                                    self.currency_id.compute(m2_qty + git_m2_mnth_cost - sale_m2_mnth_cost, usd),
                                    float_format)
                reorder_sheet.write(row, 5, m3_qty + git_m3_mnth_cost - sale_m3_mnth_cost, float_format)
                reorder_sheet.write(row, 6,
                                    self.currency_id.compute(m3_qty + git_m3_mnth_cost - sale_m3_mnth_cost, usd),
                                    float_format)
                reorder_sheet.write(row, 8, qrt_qty + git_q_mnth_cost - sale_q_mnth_cost, float_format)
                reorder_sheet.write(row, 9,
                                    self.currency_id.compute(qrt_qty + git_q_mnth_cost - sale_q_mnth_cost, usd),
                                    float_format)
                row += 2

        else:
            if self.choose_date:
                reorder_sheet.write(row, 3, 'INVENTORY FLOW REPORT', cs_grp_gs)
                row += 1
                reorder_sheet.write(row, 0, self.company_id.name, bold)
                reorder_sheet.write(row, 4, 'Date Range', bold)
                row += 1
                reorder_sheet.write(row, 4, "  From " + str(self.date_from) + " To " + str(self.date_end), text_bold)
                row += 1
                reorder_sheet.write(row, 1, '', bold)
                reorder_sheet.write(row, 2, '', bold)
                row += 1
                for prd in self.product_ids:
                    reorder_sheet.write(row, 0, 'Product:' + prd.name, cs_grp_gs)
                    row += 1
                    reorder_sheet.set_column(row, 1, 10)
                    reorder_sheet.set_column(row, 2, 10)
                    reorder_sheet.write(row, 4, 'In AED', bold)
                    reorder_sheet.set_column(row, 9, 13)
                    reorder_sheet.write(row, 5, 'In $', bold)
                    row += 1
                    reorder_sheet.set_column(6, 0, 50)
                    reorder_sheet.write(row, 0, 'Ex-Stock Inventory ', bold)
                    usd = self.env['res.currency'].search([('name', '=', 'USD')])
                    stock_value_entry = self.env['stock.valuation.layer'].search(
                        [('product_id', '=', prd.id), ('create_date', '<=', self.date_end)])
                    stock_value = sum(stock_value_entry.mapped('value'))
                    reorder_sheet.write(row, 4, stock_value, float_format)
                    reorder_sheet.write(row, 5, self.currency_id.compute(stock_value, usd), float_format)
                    git_q_mnth = self.env['shipment.advice.line'].search(
                        [('shipment_id.state', 'not in', ['draft', 'cancel']),
                         ('product_id',  '=', prd.id),
                         ('shipment_id.arrival_date', '>=', self.date_from),
                         ('shipment_id.arrival_date', '<=', self.date_end)])
                    git_q_mnth_cost = 0
                    for git in git_q_mnth:
                        git_q_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                            git.price,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    # git_q_mnth_cost = sum(git_q_mnth.mapped('received_packaging_qty')) * prd.standard_price
                    row += 1
                    reorder_sheet.write(row, 0, 'Expected inbound during the month', bold)
                    reorder_sheet.write(row, 4, git_q_mnth_cost, float_format)
                    reorder_sheet.write(row, 5, self.currency_id.compute(git_q_mnth_cost, usd), float_format)
                    sale_q_mnth_cost = 0
                    sale_q_mnth = self.env['sale.order.line'].search(
                        [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id',  '=', prd.id),
                         ('est_ship_date', '>=', self.date_from), ('est_ship_date', '<=', self.date_end),
                         ])
                    for sale in sale_q_mnth:
                        sale_q_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                            sale.price_unit,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    row += 1
                    reorder_sheet.write(row, 0, 'Expected outbound during the month', bold)
                    reorder_sheet.write(row, 4, sale_q_mnth_cost, float_format)
                    reorder_sheet.write(row, 5, self.currency_id.compute(sale_q_mnth_cost, usd), float_format)
                    row += 1
                    reorder_sheet.write(row, 0, 'Inventory value by end of the month', bold)
                    reorder_sheet.write(row, 4, (stock_value + git_q_mnth_cost - sale_q_mnth_cost), float_format)
                    reorder_sheet.write(row, 5,
                                        self.currency_id.compute((stock_value + git_q_mnth_cost - sale_q_mnth_cost),
                                                                 usd), float_format)
                    row += 1

            else:
                if self.quarter == 'Q1':
                    month_1 = 'Jan'
                    start_date1 =datetime.strptime('01-01-'+str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('31-01-'+str(self.year), '%d-%m-%Y')
                    month_2 = 'Feb'
                    start_date2 =datetime.strptime('01-02-'+str(self.year), '%d-%m-%Y')
                    end_date2 = datetime.strptime('28-02-'+str(self.year), '%d-%m-%Y')
                    month_3 = 'March'
                    start_date3 =datetime.strptime('01-03-'+str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('31-03-'+str(self.year), '%d-%m-%Y')
                elif self.quarter == 'Q2':
                    month_1 = 'April'
                    start_date1 =datetime.strptime('01-04-'+str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('30-04-'+str(self.year), '%d-%m-%Y')
                    month_2 = 'May'
                    start_date2 =datetime.strptime('01-05-'+str(self.year), '%d-%m-%Y')
                    end_date2 = datetime.strptime('31-05-'+str(self.year), '%d-%m-%Y')
                    month_3 = 'June'
                    start_date3 =datetime.strptime('01-06-'+str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('30-06-'+str(self.year), '%d-%m-%Y')
                elif self.quarter == 'Q3':
                    month_1 = 'July'
                    start_date1 =datetime.strptime('01-07-'+str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('31-07-'+str(self.year), '%d-%m-%Y')
                    month_2 = 'Agst'
                    start_date2 ='01-08-'+str(self.year)
                    end_date2 = datetime.strptime('31-08-'+str(self.year), '%d-%m-%Y')
                    month_3 = 'Sep'
                    start_date3 =datetime.strptime('01-09-'+str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('30-09-'+str(self.year), '%d-%m-%Y')
                elif self.quarter == 'Q4':
                    month_1 = 'Oct'
                    start_date1 =datetime.strptime('01-10-'+str(self.year), '%d-%m-%Y')
                    end_date1 = datetime.strptime('31-10-'+str(self.year), '%d-%m-%Y')
                    month_2 = 'Nov'
                    start_date2 =datetime.strptime('01-11-'+str(self.year), '%d-%m-%Y')
                    end_date2 = datetime.strptime('30-11-'+str(self.year), '%d-%m-%Y')
                    month_3 = 'Dec'
                    start_date3 =datetime.strptime('01-12-'+str(self.year), '%d-%m-%Y')
                    end_date3 = datetime.strptime('31-12-'+str(self.year), '%d-%m-%Y')
                reorder_sheet.write(row, 3,'INVENTORY FLOW REPORT', cs_grp_gs)
                row += 1
                reorder_sheet.write(row, 0, 'YEAR '+self.year, cs_grp_gs)
                row += 1
                reorder_sheet.write(row, 0, self.company_id.name, bold)
                reorder_sheet.write(row, 1, '', bold)
                reorder_sheet.write(row, 2, '', bold)
                row += 1
                for prd in self.product_ids:
                    reorder_sheet.write(row, 0, 'Product:' + prd.name, cs_grp_gs)
                    row += 1
                    reorder_sheet.write(row, 3, 'MONTH WISE', bold)
                    reorder_sheet.write(row, 9, 'QUARTER WISE', bold)
                    row += 1
                    reorder_sheet.write(row, 1, month_1, bold)
                    reorder_sheet.write(row, 2, month_1, bold)
                    reorder_sheet.write(row, 3, month_2, bold)
                    reorder_sheet.write(row, 4, month_2, bold)
                    reorder_sheet.write(row, 5, month_3, bold)
                    reorder_sheet.write(row, 6, month_3, bold)

                    reorder_sheet.write(row, 8, "   " + month_1 + "," + month_2 + "," + month_3, text_bold)
                    row += 1
                    reorder_sheet.set_column(row, 1, 10)
                    reorder_sheet.set_column(row, 2, 10)
                    reorder_sheet.write(row, 1, 'Monthly (AED)', bold)
                    reorder_sheet.write(row, 2, 'Monthly ($)', bold)
                    reorder_sheet.set_column(row, 3, 10)
                    reorder_sheet.write(row, 3, 'Monthly (AED)', bold)
                    reorder_sheet.set_column(row, 4, 10)
                    reorder_sheet.write(row, 4, 'Monthly ($)', bold)
                    reorder_sheet.set_column(row, 5, 10)
                    reorder_sheet.write(row, 5, 'Monthly (AED)', bold)
                    reorder_sheet.set_column(row, 6, 10)
                    reorder_sheet.write(row, 6, 'Monthly ($)', bold)
                    reorder_sheet.set_column(row, 8, 13)
                    reorder_sheet.write(row, 8, 'Quarterly (AED)', bold)
                    reorder_sheet.set_column(row, 9, 13)
                    reorder_sheet.write(row, 9, 'Quarterly ($)', bold)
                    row += 1
                    reorder_sheet.set_column(6, 0, 50)
                    reorder_sheet.write(row, 0, 'Ex-Stock Inventory ', bold)
                    stock_value_entry = self.env['stock.valuation.layer'].search(
                        [('product_id', '=', prd.id), ('create_date', '<=',end_date1)])
                    m1_qty = sum(stock_value_entry.mapped('value'))
                    stock_value_entry = self.env['stock.valuation.layer'].search(
                        [('product_id', '=', prd.id), ('create_date', '<=', end_date2)])
                    m2_qty = sum(stock_value_entry.mapped('value'))
                    stock_value_entry = self.env['stock.valuation.layer'].search(
                        [('product_id', '=', prd.id), ('create_date', '<=', end_date3)])
                    m3_qty = sum(stock_value_entry.mapped('value'))
                    stock_value_entry = self.env['stock.valuation.layer'].search(
                        [('product_id', '=', prd.id), ('create_date', '<=', self.date_end)])
                    qrt_qty = sum(stock_value_entry.mapped('value'))
                    usd = self.env['res.currency'].search([('name', '=', 'USD')])
                    reorder_sheet.write(row, 1, m1_qty, float_format)
                    reorder_sheet.write(row, 2, self.currency_id.compute(m1_qty, usd), float_format)
                    reorder_sheet.write(row, 3, m2_qty, float_format)
                    reorder_sheet.write(row, 4, self.currency_id.compute(m2_qty, usd), float_format)
                    reorder_sheet.write(row, 5, m3_qty, float_format)
                    reorder_sheet.write(row, 6, self.currency_id.compute(m3_qty, usd), float_format)
                    reorder_sheet.write(row, 8, qrt_qty, float_format)
                    reorder_sheet.write(row, 9, self.currency_id.compute(qrt_qty, usd), float_format)
                    git_m1_mnth_cost = 0
                    git_m1_mnth = self.env['shipment.advice.line'].search(
                        [('shipment_id.state', 'not in', ['draft', 'cancel']),
                         ('product_id', '=', prd.id),
                         ('shipment_id.arrival_date', '>=', start_date1),
                         ('shipment_id.arrival_date', '<=', end_date1)])
                    for git in git_m1_mnth:
                        git_m1_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                            git.price,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    git_m2_mnth_cost = 0
                    git_m2_mnth = self.env['shipment.advice.line'].search(
                        [('shipment_id.state', 'not in', ['draft', 'cancel']),
                         ('product_id', '=', prd.id),
                         ('shipment_id.arrival_date', '>=', start_date2),
                         ('shipment_id.arrival_date', '<=', end_date2)])
                    for git in git_m2_mnth:
                        git_m2_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                            git.price,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    git_m3_mnth_cost = 0
                    git_m3_mnth = self.env['shipment.advice.line'].search(
                        [('shipment_id.state', 'not in', ['draft', 'cancel']),
                         ('product_id', '=', prd.id),
                         ('shipment_id.arrival_date', '>=', start_date3),
                         ('shipment_id.arrival_date', '<=', end_date3)])
                    for git in git_m3_mnth:
                        git_m3_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                            git.price,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    git_q_mnth_cost = 0
                    git_q_mnth = self.env['shipment.advice.line'].search(
                        [('shipment_id.state', 'not in', ['draft', 'cancel']),
                         ('product_id', '=', prd.id),
                         ('shipment_id.arrival_date', '>=',  self.date_from),
                         ('shipment_id.arrival_date', '<=', self.date_end)])
                    for git in git_q_mnth:
                        git_q_mnth_cost += git.shipped_packaging_qty * git.purchase_id.currency_id._convert(
                            git.price,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    row += 1
                    reorder_sheet.write(row, 0, 'Expected inbound during the month and quarter', bold)
                    reorder_sheet.write(row, 1, git_m1_mnth_cost, float_format)
                    reorder_sheet.write(row, 2, self.currency_id.compute(git_m1_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 3, git_m2_mnth_cost, float_format)
                    reorder_sheet.write(row, 4, self.currency_id.compute(git_m2_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 5, git_m3_mnth_cost, float_format)
                    reorder_sheet.write(row, 6, self.currency_id.compute(git_m3_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 8, git_q_mnth_cost, float_format)
                    reorder_sheet.write(row, 9, self.currency_id.compute(git_q_mnth_cost, usd), float_format)

                    sale_m1_mnth_cost = 0
                    sale_m1_mnth = self.env['sale.order.line'].search(
                        [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', '=', prd.id),
                         ('est_ship_date', '>=', start_date1), ('est_ship_date', '<=', end_date1),
                         ])
                    for sale in sale_m1_mnth:
                        sale_m1_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                            sale.price_unit,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    sale_m2_mnth_cost = 0
                    sale_m2_mnth = self.env['sale.order.line'].search(
                        [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', '=', prd.id),
                         ('est_ship_date', '>=', start_date2), ('est_ship_date', '<=', end_date2),
                         ])
                    for sale in sale_m2_mnth:
                        sale_m2_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                            sale.price_unit,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    sale_m3_mnth_cost = 0
                    sale_m3_mnth = self.env['sale.order.line'].search(
                        [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', '=', prd.id),
                         ('est_ship_date', '>=', start_date3), ('est_ship_date', '<=', end_date3),
                         ])
                    for sale in sale_m3_mnth:
                        sale_m3_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                            sale.price_unit,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    sale_q_mnth_cost = 0
                    sale_q_mnth = self.env['sale.order.line'].search(
                        [('order_id.state', 'not in', ['draft', 'cancel']), ('product_id', '=', prd.id),
                         ('est_ship_date', '>=', self.date_from), ('est_ship_date', '<=', self.date_end),
                         ])
                    for sale in sale_q_mnth:
                        sale_q_mnth_cost += sale.product_uom_qty * sale.order_id.currency_id._convert(
                            sale.price_unit,
                            company_currency,
                            self.env.company,
                            fields.Date.today()
                        )
                    row += 1
                    reorder_sheet.write(row, 0, 'Expected outbound during the month and quarter', bold)
                    reorder_sheet.write(row, 1, sale_m1_mnth_cost, float_format)
                    reorder_sheet.write(row, 2, self.currency_id.compute(sale_m1_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 3, sale_m2_mnth_cost, float_format)
                    reorder_sheet.write(row, 4, self.currency_id.compute(sale_m2_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 5, sale_m3_mnth_cost, float_format)
                    reorder_sheet.write(row, 6, self.currency_id.compute(sale_m3_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 8, sale_q_mnth_cost, float_format)
                    reorder_sheet.write(row, 9, self.currency_id.compute(sale_q_mnth_cost, usd), float_format)

                    row += 1
                    reorder_sheet.write(row, 0, 'Inventory value by end of the month and quarter', bold)
                    reorder_sheet.write(row, 1, m1_qty  + git_m1_mnth_cost - sale_m1_mnth_cost, bold)
                    reorder_sheet.write(row, 2,
                                        self.currency_id.compute(m1_qty  + git_m1_mnth_cost - sale_m1_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 3, m2_qty+ git_m2_mnth_cost - sale_m2_mnth_cost, float_format)
                    reorder_sheet.write(row, 4,
                                        self.currency_id.compute(m2_qty+ git_m2_mnth_cost - sale_m2_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 5, m3_qty + git_m3_mnth_cost - sale_m3_mnth_cost, float_format)
                    reorder_sheet.write(row, 6,
                                        self.currency_id.compute(m3_qty + git_m3_mnth_cost - sale_m3_mnth_cost, usd), float_format)
                    reorder_sheet.write(row, 8, qrt_qty+ git_q_mnth_cost - sale_q_mnth_cost, float_format)
                    reorder_sheet.write(row, 9,
                                        self.currency_id.compute(qrt_qty+ git_q_mnth_cost - sale_q_mnth_cost, usd), float_format)
                    row+=2



class InventoryView(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'inventory.flow.view'

    product_id = fields.Many2one("product.product")
    date_from = fields.Date()
    date_to = fields.Date(default=fields.Date.to_string(date.today()))
    ex_inventory = fields.Float(string='Expected Inventory')
    ex_inbound = fields.Float(string='Expected Inbound')
    ex_outbound = fields.Float(string='Expected Outbound')
    inventory_value = fields.Float()