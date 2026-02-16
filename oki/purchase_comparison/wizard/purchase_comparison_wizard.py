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


class ComparisonWizard(models.TransientModel):
    """Purchase Comparison wizard."""

    _name = 'purchase.comparison.wizard'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    b_type = fields.Selection([('date_range', 'Date Range'), ('yearly/quarterly', 'Yearly/Quarterly'),('yearly', 'Yearly')],
                              default='date_range')
    date_from = fields.Date()
    date_to = fields.Date(default=fields.Date.to_string(date.today()))
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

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

    year = fields.Selection(year_selection, string="Year", default=get_year)
    quarter = fields.Selection([('Q1', 'Q1'), ('Q2', 'Q2'), ('Q3', 'Q3'), ('Q4', 'Q4')])

    supplier_id = fields.Many2one('res.partner')
    brand_ids = fields.Many2many('product.manufacturer')

    report_type = fields.Selection([('summary', 'Summary'), ('detailed', 'Detailed')], default='detailed')
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')

    @api.onchange('supplier_id')
    def get_brand(self):
        """ onchange, brand field domain """
        domain = []
        res = {}
        if self.supplier_id:
            domain.append(('partner_id', '=', self.supplier_id.id))
            p_line = self.env['purchase.order.line'].search(domain)
            brand_lt = []
            for line in p_line:
                if line.product_id.brand_id not in brand_lt:
                    brand_lt.append(line.product_id.brand_id.id)
            res['domain'] = {'brand_ids': [('id', 'in', brand_lt)]}
        return res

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
        report_name = 'Purchase Comparison'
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
        border_text_left = workbook.add_format({'border': 1, 'align': 'left'})
        text_bold = workbook.add_format({'border': 1, 'align': 'left', 'bold': True})

        br_qty_tot = 0
        br_value_tot = 0
        br_prv_qty_tot = 0
        br_prv_value_tot = 0
        if self.b_type == 'date_range':
            cs_grp_gs = workbook.add_format({'color': 'red', 'align': 'center', 'bold': True})
            text_bold = workbook.add_format({'align': 'center', 'bold': True})
            text_bold_right = workbook.add_format({'align': 'right', 'bold': True})
            text_normal_left = workbook.add_format({'align': 'left', })
            text_normal_center = workbook.add_format({'align': 'center', })
            text_normal_right = workbook.add_format({'align': 'right', })
            comp_sheet = workbook.add_worksheet("Purchase Comparison-Date range")
            row = 0
            comp_sheet.write(row, 2, 'SUPPLIER BRAND WISE PURCHASE', cs_grp_gs)

            comp_sheet.write(row, 5, self.company_id.name, text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            comp_sheet.write(row, 8, '', text_bold)
            row = 1
            comp_sheet.write(row, 5, 'CURRENCY: ' + self.company_id.currency_id.name, text_bold)
            row += 1
            comp_sheet.write(row, 2, " Date range from: " + str(self.date_from) + "To:" + str(self.date_to), text_bold)
            comp_sheet.write(row, 3, '', text_bold)
            comp_sheet.write(row, 4, '', text_bold)
            comp_sheet.write(row, 5, '', text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            row += 2
            comp_sheet.write(row, 1, 'Supplier:' + self.supplier_id.name, text_bold)
            row += 2
            # comp_sheet.write(row, 1, 'Brand:' + self.brand_id.name, text_bold)
            # row += 2
            comp_sheet.write(row, 0, 'Part No', text_bold)
            comp_sheet.set_column(row, 1, 20)
            comp_sheet.write(row, 1, 'Item Name', text_bold)
            comp_sheet.set_column(row, 2, 10)
            comp_sheet.write(row, 2, 'Quantity', text_bold)
            comp_sheet.write(row, 3, 'Amount ', text_bold)
            comp_sheet.write(row, 4, 'Total Stock', text_bold)
            comp_sheet.write(row, 5, 'Actual Stock', text_bold)
            comp_sheet.write(row, 6, 'Product sales qty', text_bold)
            comp_sheet.write(row, 7, 'Product sales value', text_bold)
            comp_sheet.write(row, 8, 'Reserved products quantity', text_bold)
            comp_sheet.write(row, 9, 'Reserved products value', text_bold)
            comp_sheet.write(row, 10, 'On order products qty', text_bold)
            comp_sheet.write(row, 11, 'On order products value', text_bold)
            comp_sheet.write(row, 12, 'Current stock value', text_bold)
            row += 1
            # comp_sheet.write(row, 1, 'Sup:'+self.supplier_id.name, text_bold)
            # row += 1
            # comp_sheet.write(row, 1, 'Brand:'+self.brand_id.name, text_bold)
            # row+=1
            domain = [('order_id.partner_id', '=', self.supplier_id.id),
                      ('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                      ('order_id.state', 'in', ['purchase', 'done'])]
            if self.brand_ids:
                domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
            domain_list = []
            po_line = self.env['purchase.order.line'].search(domain)
            products = po_line.mapped('product_id')
            for prd in products:
                value = self.env['stock.valuation.layer'].search([('product_id', '=', prd.id)])
                product_value = sum(value.mapped('value'))
                onorderd_value = 0
                onorderd_qty = 0
                p_po_lines = po_line.filtered(lambda m: m.product_id == prd)
                p_qty = 0
                p_value = 0
                company_currency = self.env.company.currency_id
                s_value = 0
                s_qty = 0
                reserve_value = 0
                r_qty = 0
                for po in p_po_lines:
                    # print("po.currency_id.name",po.currency_id.name)
                    # print("price-->",po.currency_id._convert(po.price_unit,company_currency,self.env.company,fields.Date.today()))
                    p_qty += po.qty_received
                    p_value += po.qty_received * po.currency_id._convert(po.price_unit, company_currency,
                                                                         self.env.company, fields.Date.today())

                    if po.product_qty > po.qty_received and not po.ignored_remaining:
                        onorderd_qty += (po.product_qty - po.qty_received)
                        onorderd_value += (po.product_qty - po.qty_received) * po.currency_id._convert(po.price_unit,
                                                                                                       company_currency,
                                                                                                       self.env.company,
                                                                                                       fields.Date.today())
                    if len(p_po_lines) > 0:
                        # sale
                        so_line = self.env['sale.order.line'].search(
                            [('product_id', '=', prd.id), ('order_id.date_order', '<=', self.date_to),
                             ('order_id.date_order', '>', self.date_from), ('order_id.state', 'in', ['sale', 'done','approved'])])
                        for so in so_line:
                            s_qty += so.qty_delivered
                            s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                                  self.env.company, fields.Date.today())
                            if so.product_uom_qty > so.qty_delivered:
                                r_qty += (so.product_uom_qty - so.qty_delivered)
                                reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                                    so.price_unit, company_currency, self.env.company, fields.Date.today())
                        total_stock = prd.qty_available
                        actual_stock = total_stock + onorderd_qty - r_qty
                br_qty_tot += p_qty
                br_value_tot += p_value
                if prd.default_code:
                    comp_sheet.write(row, 0, prd.default_code, text_normal_left)
                else:
                    comp_sheet.write(row, 0, '', text_normal_left)

                comp_sheet.write(row, 1, prd.name, text_normal_left)
                comp_sheet.write(row, 2, p_qty, text_normal_center)
                comp_sheet.write(row, 3, p_value, text_normal_right)
                comp_sheet.write(row, 4, total_stock, text_normal_center)
                comp_sheet.write(row, 5, actual_stock, text_normal_center)
                comp_sheet.write(row, 6, s_qty, text_normal_center)
                comp_sheet.write(row, 7, s_value, text_normal_right)
                comp_sheet.write(row, 8, r_qty, text_normal_center)
                comp_sheet.write(row, 9, reserve_value, text_normal_right)
                comp_sheet.write(row, 10, onorderd_qty, text_normal_center)
                comp_sheet.write(row, 11, onorderd_value, text_normal_right)
                comp_sheet.write(row, 12, product_value, text_normal_right)
                row += 1
            comp_sheet.write(row, 1, 'Total', text_bold)
            comp_sheet.write(row, 2, br_qty_tot, text_bold)
            comp_sheet.write(row, 3, br_value_tot, text_bold_right)
        elif self.b_type == 'yearly/quarterly' and self.report_type == 'detailed':
            if self.quarter and self.year:
                if self.quarter == 'Q1':
                    date_start = '01-01-' + str(self.year)
                    date_end = '31-03-' + str(self.year)
                    prv_start = '01-01-' + str(int(self.year) - 1)
                    prv_end = '31-03-' + str(int(self.year) - 1)
                elif self.quarter == 'Q2':
                    date_start = '01-04-' + str(self.year)
                    date_end = '30-06-' + str(self.year)
                    prv_start = '01-04-' + str(int(self.year) - 1)
                    prv_end = '30-06-' + str(int(self.year) - 1)
                elif self.quarter == 'Q3':
                    date_start = '01-07-' + str(self.year)
                    date_end = '30-09-' + str(self.year)
                    prv_start = '01-07-' + str(int(self.year) - 1)
                    prv_end = '30-09-' + str(int(self.year) - 1)
                elif self.quarter == 'Q4':
                    date_start = '01-10-' + str(self.year)
                    date_end = '31-12-' + str(self.year)
                    prv_start = '01-10-' + str(int(self.year) - 1)
                    prv_end = '31-12-' + str(int(self.year) - 1)
                self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
                self.date_to = datetime.strptime(date_end, '%d-%m-%Y')
                pr_start = datetime.strptime(prv_start, '%d-%m-%Y')
                pr_end = datetime.strptime(prv_end, '%d-%m-%Y')
            comp_sheet = workbook.add_worksheet("Purchase Comparison-Detailed")
            row = 0
            comp_sheet.write(row, 5, self.company_id.name, text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            comp_sheet.write(row, 8, '', text_bold)
            row = 1
            comp_sheet.write(row, 5, 'CURRENCY: ' + self.company_id.currency_id.name, text_bold)
            row += 1
            comp_sheet.write(row, 2, " Supplier Brand wise purchase Yearly / monthly / quarterly  - DETAILED",
                             text_bold)
            comp_sheet.write(row, 3, '', text_bold)
            comp_sheet.write(row, 4, '', text_bold)
            comp_sheet.write(row, 5, '', text_bold)
            comp_sheet.write(row, 6, '', text_bold)
            comp_sheet.write(row, 7, '', text_bold)
            row += 1
            comp_sheet.write(row, 1, 'Sup:' + self.supplier_id.name, text_bold)
            row += 1
            comp_sheet.write(row, 2, self.quarter + "," + str((int(self.year) - 1)), text_bold)
            comp_sheet.write(row, 3, '', text_bold)
            comp_sheet.write(row, 4, self.quarter + "," + str(self.year), text_bold)
            comp_sheet.write(row, 5, '', text_bold)
            row += 1
            comp_sheet.write(row, 0, 'Part No', text_bold)
            comp_sheet.set_column(row, 1, 20)
            comp_sheet.write(row, 1, 'Item Name', text_bold)
            comp_sheet.set_column(row, 2, 10)
            comp_sheet.write(row, 2, 'Purchase Quantity', text_bold)
            comp_sheet.write(row, 3, 'Amount ', text_bold)
            comp_sheet.write(row, 4, 'Purchase Quantity', text_bold)
            comp_sheet.write(row, 5, 'Amount ', text_bold)
            comp_sheet.write(row, 6, 'Total Stock', text_bold)
            comp_sheet.write(row, 7, 'Actual Stock', text_bold)
            comp_sheet.write(row, 8, 'Product sales qty', text_bold)
            comp_sheet.write(row, 9, 'Product sales value', text_bold)
            comp_sheet.write(row, 10, 'Reserved products qty', text_bold)
            comp_sheet.write(row, 11, 'Reserved products value', text_bold)
            comp_sheet.write(row, 12, 'On order products qty', text_bold)
            comp_sheet.write(row, 13, 'On order products value', text_bold)
            comp_sheet.write(row, 14, 'Current stock value', text_bold)
            row += 1
            # comp_sheet.write(row, 1, 'Brand:' + self.brand_id.name, text_bold)
            # row += 2
            domain = [('order_id.partner_id', '=', self.supplier_id.id),
                      ('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                      ('order_id.state', 'in', ['purchase', 'done'])]
            if self.brand_ids:
                domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
            domain_list = []
            po_line = self.env['purchase.order.line'].search(domain)
            products = po_line.mapped('product_id')
            for prd in products:
                value = self.env['stock.valuation.layer'].search([('product_id', '=', prd.id)])
                product_value = sum(value.mapped('value'))
                onorderd_value = 0
                onorderd_qty = 0
                p_po_lines = po_line.filtered(lambda m: m.product_id == prd)
                p_qty = 0
                p_value = 0
                company_currency = self.env.company.currency_id
                s_value = 0
                s_qty = 0
                reserve_value = 0
                r_qty = 0
                p_prv_qty = 0
                p_prv_value = 0
                for po in p_po_lines:
                    p_qty += po.qty_received
                    p_value += po.qty_received * po.currency_id._convert(po.price_unit, company_currency,
                                                                         self.env.company, fields.Date.today())
                    if po.product_qty > po.qty_received and not po.ignored_remaining:
                        onorderd_qty += (po.product_qty - po.qty_received)
                        onorderd_value += (po.product_qty - po.qty_received) * po.currency_id._convert(
                            po.price_unit, company_currency, self.env.company, fields.Date.today())
                br_qty_tot += p_qty
                br_value_tot += p_value
                if len(p_po_lines) > 0:
                    po_prv_line = self.env['purchase.order.line'].search(
                        [('product_id', '=', prd.id), ('order_id.date_order', '<=', pr_end),
                         ('order_id.date_order', '>', pr_start),
                         ('order_id.partner_id', '<=', self.supplier_id.id),
                         ('order_id.state', 'in', ['purchase', 'done'])])
                    for po in po_prv_line:
                        p_prv_qty += po.product_qty
                        p_prv_value += po.product_qty * po.price_unit
                    # sale
                    so_line = self.env['sale.order.line'].search(
                        [('product_id', '=', prd.id), ('order_id.date_order', '<=', self.date_to),
                         ('order_id.date_order', '>', self.date_from),
                         ('order_id.state', 'in', ['sale', 'done','approved'])])
                    for so in so_line:
                        s_qty += so.qty_delivered
                        s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                              self.env.company,
                                                                              fields.Date.today())
                        if so.product_uom_qty > so.qty_delivered:
                            r_qty += (so.product_uom_qty - so.qty_delivered)
                            reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                                so.price_unit, company_currency, self.env.company, fields.Date.today())

                total_stock = prd.qty_available
                actual_stock = total_stock + onorderd_qty - r_qty
                if prd.default_code:
                    comp_sheet.write(row, 0, prd.default_code, text_bold)
                else:
                    comp_sheet.write(row, 0, '', text_bold)
                comp_sheet.write(row, 1, prd.name, text_bold)
                comp_sheet.write(row, 2, p_prv_qty, text_bold)
                comp_sheet.write(row, 3, p_prv_value, text_bold)
                comp_sheet.write(row, 4, p_qty, text_bold)
                comp_sheet.write(row, 5, p_value, text_bold)
                comp_sheet.write(row, 6, total_stock, text_bold)
                comp_sheet.write(row, 7, actual_stock, text_bold)
                comp_sheet.write(row, 8, s_qty, text_bold)
                comp_sheet.write(row, 9, s_value, text_bold)
                comp_sheet.write(row, 10, r_qty, text_bold)
                comp_sheet.write(row, 11, reserve_value, text_bold)
                comp_sheet.write(row, 12, onorderd_qty, text_bold)
                comp_sheet.write(row, 13, onorderd_value, text_bold)
                comp_sheet.write(row, 14, product_value, text_bold)
                row += 1
            comp_sheet.write(row, 1, 'Brand Total', text_bold)
            comp_sheet.write(row, 2, br_prv_qty_tot, text_bold)
            comp_sheet.write(row, 3, br_prv_value_tot, text_bold)
            comp_sheet.write(row, 4, br_qty_tot, text_bold)
            comp_sheet.write(row, 5, br_value_tot, text_bold)
        elif self.b_type == 'yearly/quarterly' and self.report_type == 'summary':
            text_normal_right = workbook.add_format({'align': 'right'})
            text_normal_left = workbook.add_format({'align': 'left'})
            text_bold_right = workbook.add_format({'align': 'right', 'bold': True})
            text_bold_left = workbook.add_format({'align': 'right', 'bold': True})
            if self.quarter and self.year:
                if self.quarter == 'Q1':
                    date_start = '01-01-' + str(self.year)
                    date_end = '31-03-' + str(self.year)
                    prv_start = '01-01-' + str(int(self.year) - 1)
                    prv_end = '31-03-' + str(int(self.year) - 1)
                elif self.quarter == 'Q2':
                    date_start = '01-04-' + str(self.year)
                    date_end = '30-06-' + str(self.year)
                    prv_start = '01-04-' + str(int(self.year) - 1)
                    prv_end = '30-06-' + str(int(self.year) - 1)
                elif self.quarter == 'Q3':
                    date_start = '01-07-' + str(self.year)
                    date_end = '30-09-' + str(self.year)
                    prv_start = '01-07-' + str(int(self.year) - 1)
                    prv_end = '30-09-' + str(int(self.year) - 1)
                elif self.quarter == 'Q4':
                    date_start = '01-10-' + str(self.year)
                    date_end = '31-12-' + str(self.year)
                    prv_start = '01-10-' + str(int(self.year) - 1)
                    prv_end = '31-12-' + str(int(self.year) - 1)
                self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
                self.date_to = datetime.strptime(date_end, '%d-%m-%Y')
                pr_start = datetime.strptime(prv_start, '%d-%m-%Y')
                pr_end = datetime.strptime(prv_end, '%d-%m-%Y')
                comp_sheet = workbook.add_worksheet("Purchase Comparison-Summary")
                row = 0
                comp_sheet.write(row, 2, self.company_id.name, text_bold)
                comp_sheet.write(row, 3, '', text_bold)
                comp_sheet.write(row, 4, '', text_bold)
                comp_sheet.write(row, 5, '', text_bold)
                row = 1
                comp_sheet.write(row, 2, 'CURRENCY: ' + self.company_id.currency_id.name, text_bold)
                row += 1
                comp_sheet.write(row, 1, " Supplier Brand wise purchase Yearly / monthly / quarterly  - Summary",
                                 text_bold)
                comp_sheet.write(row, 3, '', text_bold)
                comp_sheet.write(row, 4, '', text_bold)
                comp_sheet.write(row, 5, '', text_bold)
                comp_sheet.write(row, 6, '', text_bold)
                comp_sheet.write(row, 7, '', text_bold)
                row += 1
                comp_sheet.write(row, 2, self.quarter + "," + str((int(self.year) - 1)), text_bold)
                comp_sheet.write(row, 3, self.quarter + "," + str(self.year), text_bold)
                row += 1
                comp_sheet.write(row, 0, 'Part No', text_bold)
                comp_sheet.set_column(row, 1, 20)
                comp_sheet.write(row, 1, 'Item Name', text_bold)
                comp_sheet.set_column(row, 2, 10)
                comp_sheet.write(row, 2, 'Amount ', text_bold)
                comp_sheet.write(row, 3, 'Amount', text_bold)
                comp_sheet.write(row, 4, 'Product sales value ', text_bold)
                comp_sheet.write(row, 5, 'Reserved products value', text_bold)
                comp_sheet.write(row, 6, 'On order products value', text_bold)
                comp_sheet.write(row, 7, 'Current stock value', text_bold)
                row += 1
                inc = 1
                p_prv_value = 0
                domain = [('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                          ('order_id.state', 'in', ['purchase', 'done'])]
                if self.brand_ids:
                    domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
                if self.supplier_id:
                    domain.append(('order_id.partner_id', '=', self.supplier_id.id))
                domain_list = []
                po_line = self.env['purchase.order.line'].search(domain)
                brand = po_line.mapped('brand_id')
                company_currency = self.env.company.currency_id
                brand = list(set(brand))
                t_p_prv_value = 0
                t_p_value = 0
                t_s_value = 0
                t_on_ordrd = 0
                t_product_value = 0
                t_reserve_value = 0
                for brd in brand:
                    brd = self.env['product.manufacturer'].search([('name', '=', brd)])
                    if len(brd) > 0:
                        brd = brd[0]
                    value = self.env['stock.valuation.layer'].search([('product_id.brand_id', '=', brd.id)])
                    product_value = sum(value.mapped('value'))
                    # purchase
                    p_po_lines = po_line.filtered(lambda m: m.product_id.brand_id == brd)
                    p_value = 0
                    on_ordrd = 0
                    for po in p_po_lines:
                        p_value += po.product_qty * po.currency_id._convert(po.price_unit, company_currency,
                                                                            self.env.company, fields.Date.today())
                        if po.product_qty > po.qty_received and not po.ignored_remaining:
                            on_ordrd += (po.product_qty - po.qty_received) * po.currency_id._convert(po.price_unit,
                                                                                                     company_currency,
                                                                                                     self.env.company,
                                                                                                     fields.Date.today())
                    # prv_purchase
                    domain = [('order_id.date_order', '<=', pr_end), ('order_id.date_order', '>', pr_start),
                              ('order_id.state', 'in', ['purchase', 'done'])]
                    if self.brand_ids:
                        domain.append(('product_id.brand_id', '=', brd.id))
                    if self.supplier_id:
                        domain.append(('order_id.partner_id', '=', self.supplier_id.id))
                    po_prv_line = self.env['purchase.order.line'].search(domain)
                    p_prv_value = 0
                    for po in po_prv_line:
                        p_prv_value += po.product_qty * po.currency_id._convert(po.price_unit, company_currency,
                                                                                self.env.company, fields.Date.today())
                    # sale
                    so_line = self.env['sale.order.line'].search(
                        [('product_id.brand_id', '=', brd.id), ('order_id.date_order', '<=', self.date_to),
                         ('order_id.date_order', '>', self.date_from), ('order_id.state', 'in', ['sale', 'done','approved'])])
                    s_value = 0
                    reserve_value = 0
                    for so in so_line:
                        s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                              self.env.company, fields.Date.today())
                        reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                            so.price_unit, company_currency, self.env.company, fields.Date.today())

                    if brd.name:
                        comp_sheet.write(row, 0, inc, text_normal_left)
                        inc += 1
                        comp_sheet.write(row, 1, 'Brand:' + brd.name if brd.name else "", text_normal_left)
                        comp_sheet.write(row, 2, p_prv_value, text_normal_right)
                        t_p_prv_value += p_prv_value
                        comp_sheet.write(row, 3, p_value, text_normal_right)
                        t_p_value += p_value
                        comp_sheet.write(row, 4, s_value, text_normal_right)
                        t_s_value += s_value
                        comp_sheet.write(row, 5, reserve_value, text_normal_right)
                        t_reserve_value += reserve_value
                        comp_sheet.write(row, 6, on_ordrd, text_normal_right)
                        t_on_ordrd += on_ordrd
                        comp_sheet.write(row, 7, product_value, text_normal_right)
                        t_product_value += product_value
                        row += 1
                comp_sheet.write(row, 1, 'Total:', text_bold_left)
                comp_sheet.write(row, 2, t_p_prv_value, text_bold_right)
                comp_sheet.write(row, 3, t_p_value, text_bold_right)
                comp_sheet.write(row, 4, t_s_value, text_bold_right)
                comp_sheet.write(row, 5, t_reserve_value, text_bold_right)
                comp_sheet.write(row, 6, t_on_ordrd, text_bold_right)
                comp_sheet.write(row, 7, t_product_value, text_bold_right)
                row += 1

    def create_view(self):
        br_qty_tot = 0
        br_value_tot = 0
        br_prv_qty_tot = 0
        br_prv_value_tot = 0
        if self.b_type == 'date_range':
            domain = [('order_id.partner_id', '=', self.supplier_id.id),
                      ('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                      ('order_id.state', 'in', ['purchase', 'done'])]
            if self.brand_ids:
                domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
            domain_list = []
            po_line = self.env['purchase.order.line'].search(domain)
            products = po_line.mapped('product_id')
            for prd in products:
                value = self.env['stock.valuation.layer'].search([('product_id', '=', prd.id)])
                product_value = sum(value.mapped('value'))
                onorderd_value = 0
                onorderd_qty = 0
                p_po_lines = po_line.filtered(lambda m: m.product_id == prd)
                p_qty = 0
                p_value = 0
                company_currency = self.env.company.currency_id
                s_value = 0
                s_qty = 0
                reserve_value = 0
                r_qty = 0
                for po in p_po_lines:
                    p_qty += po.qty_received
                    p_value += po.qty_received * po.currency_id._convert(po.price_unit, company_currency,
                                                                         self.env.company, fields.Date.today())
                    if po.product_qty > po.qty_received and not po.ignored_remaining:
                        onorderd_qty += (po.product_qty - po.qty_received)
                        onorderd_value += (po.product_qty - po.qty_received) * po.currency_id._convert(po.price_unit,
                                                                                                       company_currency,
                                                                                                       self.env.company,
                                                                                                       fields.Date.today())
                if len(p_po_lines) > 0:
                    # sale
                    so_line = self.env['sale.order.line'].search(
                        [('product_id', '=', prd.id), ('order_id.date_order', '<=', self.date_to),
                         ('order_id.date_order', '>', self.date_from), ('order_id.state', 'in', ['sale', 'done','approved'])])
                    for so in so_line:
                        s_qty += so.qty_delivered
                        s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                              self.env.company, fields.Date.today())
                        if so.product_uom_qty > so.qty_delivered:
                            r_qty += (so.product_uom_qty - so.qty_delivered)
                            reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                                so.price_unit, company_currency, self.env.company, fields.Date.today())
                total_stock = prd.qty_available
                actual_stock = total_stock + onorderd_qty - r_qty
                git_line = self.env['shipment.advice.line'].search([
                    ('purchase_id', 'in', [pt.order_id.id for pt in po_line]),
                    ('vendor_id', '=', self.supplier_id.id), ('product_id', '=', prd.id),
                    ('shipment_id.state', 'in', ['open', 'done'])
                ])
                for git in git_line:
                    compare = self.env['purchase.comparison.brand'].create({
                        'supplier_id': self.supplier_id.id,
                        'brand': prd.brand_id.name,
                        'b_type': self.b_type,
                        'part_no': prd.default_code,
                        'item_name': prd.name,
                        'qty': p_qty,
                        'amt': p_value,
                        'tot_stock': total_stock,
                        'act_stock': actual_stock,
                        'pdt_sales_qty': s_qty,
                        'pdt_sales_val': s_value,
                        'res_pdt_val': reserve_value,
                        'res_pdt_qty': r_qty,
                        'on_ord_pdt_qty': onorderd_qty,
                        'on_ord_pdt_val': onorderd_value,
                        'curr_stock_val': product_value,
                        'git_qty': git.received_packaging_qty,
                        'git_val': git.shipment_id.name
                    })
                    domain_list.append(compare.id)
            return {
                'type': 'ir.actions.act_window',
                'name': 'Supplier Brand Wise Purchase Comparison',
                'domain': [('id', 'in', domain_list)],
                'res_model': 'purchase.comparison.brand',
                'views': [[self.env.ref('purchase_comparison.purchase_compare_brand_tree').id, 'tree']],
                'target': 'main',
            }
        elif self.b_type == 'yearly/quarterly' and self.report_type == 'detailed':
            if self.quarter and self.year:
                domain_list = []
                if self.quarter == 'Q1':
                    date_start = '01-01-' + str(self.year)
                    date_end = '31-03-' + str(self.year)
                    prv_start = '01-01-' + str(int(self.year) - 1)
                    prv_end = '31-03-' + str(int(self.year) - 1)
                elif self.quarter == 'Q2':
                    date_start = '01-04-' + str(self.year)
                    date_end = '30-06-' + str(self.year)
                    prv_start = '01-04-' + str(int(self.year) - 1)
                    prv_end = '30-06-' + str(int(self.year) - 1)
                elif self.quarter == 'Q3':
                    date_start = '01-07-' + str(self.year)
                    date_end = '30-09-' + str(self.year)
                    prv_start = '01-07-' + str(int(self.year) - 1)
                    prv_end = '30-09-' + str(int(self.year) - 1)
                elif self.quarter == 'Q4':
                    date_start = '01-10-' + str(self.year)
                    date_end = '31-12-' + str(self.year)
                    prv_start = '01-10-' + str(int(self.year) - 1)
                    prv_end = '31-12-' + str(int(self.year) - 1)
                self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
                self.date_to = datetime.strptime(date_end, '%d-%m-%Y')
                pr_start = datetime.strptime(prv_start, '%d-%m-%Y')
                pr_end = datetime.strptime(prv_end, '%d-%m-%Y')
                domain = [('order_id.partner_id', '=', self.supplier_id.id),
                          ('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                          ('order_id.state', 'in', ['purchase', 'done'])]
                if self.brand_ids:
                    domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
                po_line = self.env['purchase.order.line'].search(domain)
                products = po_line.mapped('product_id')
                for prd in products:
                    value = self.env['stock.valuation.layer'].search([('product_id', '=', prd.id)])
                    product_value = sum(value.mapped('value'))
                    onorderd_value = 0
                    onorderd_qty = 0
                    p_po_lines = po_line.filtered(lambda m: m.product_id == prd)
                    p_qty = 0
                    p_value = 0
                    company_currency = self.env.company.currency_id
                    s_value = 0
                    s_qty = 0
                    reserve_value = 0
                    r_qty = 0
                    p_prv_qty = 0
                    p_prv_value = 0
                    for po in p_po_lines:
                        p_qty += po.qty_received
                        p_value += po.qty_received * po.currency_id._convert(po.price_unit, company_currency,
                                                                             self.env.company, fields.Date.today())
                        if po.product_qty > po.qty_received and not po.ignored_remaining:
                            onorderd_qty += (po.product_qty - po.qty_received)
                            onorderd_value += (po.product_qty - po.qty_received) * po.currency_id._convert(
                                po.price_unit, company_currency, self.env.company, fields.Date.today())
                    br_qty_tot += p_qty
                    br_value_tot += p_value
                    if len(p_po_lines) > 0:
                        po_prv_line = self.env['purchase.order.line'].search(
                            [('product_id', '=', prd.id), ('order_id.date_order', '<=', pr_end),
                             ('order_id.date_order', '>', pr_start),
                             ('order_id.partner_id', '<=', self.supplier_id.id),
                             ('order_id.state', 'in', ['purchase', 'done'])])
                        for po in po_prv_line:
                            p_prv_qty += po.product_qty
                            p_prv_value += po.product_qty * po.price_unit
                        # sale
                        so_line = self.env['sale.order.line'].search(
                            [('product_id', '=', prd.id), ('order_id.date_order', '<=', self.date_to),
                             ('order_id.date_order', '>', self.date_from),
                             ('order_id.state', 'in', ['sale', 'done','approved'])])
                        for so in so_line:
                            s_qty += so.qty_delivered
                            s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                                  self.env.company,
                                                                                  fields.Date.today())
                            if so.product_uom_qty > so.qty_delivered:
                                r_qty += (so.product_uom_qty - so.qty_delivered)
                                reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                                    so.price_unit, company_currency, self.env.company, fields.Date.today())

                    total_stock = prd.qty_available
                    actual_stock = total_stock + onorderd_qty - r_qty
                    git_line = self.env['shipment.advice.line'].search([
                        ('purchase_id', 'in', [pt.order_id.id for pt in po_line]),
                        ('vendor_id', '=', self.supplier_id.id), ('product_id', '=', prd.id),
                        ('shipment_id.state', 'in', ['open', 'done'])
                    ])
                    for git in git_line:
                        compare = self.env['purchase.comparison.brand'].create({
                            'supplier_id': self.supplier_id.id,
                            'brand': prd.brand_id.name,
                            'quarter': self.quarter,
                            'year': self.year,
                            'b_type': self.b_type,
                            'part_no': prd.default_code,
                            'item_name': prd.name,
                            'curr_qty': p_qty,
                            'curr_amt': p_value,
                            'prv_qty': p_prv_qty,
                            'prv_amt': p_prv_value,
                            'tot_stock': total_stock,
                            'act_stock': actual_stock,
                            'pdt_sales_qty': s_qty,
                            'pdt_sales_val': s_value,
                            'res_pdt_val': reserve_value,
                            'res_pdt_qty': r_qty,
                            'on_ord_pdt_qty': onorderd_qty,
                            'on_ord_pdt_val': onorderd_value,
                            'curr_stock_val': product_value,
                            'git_qty': git.received_packaging_qty,
                            'git_val': git.shipment_id.name
                        })
                        domain_list.append(compare.id)
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Supplier Brand Wise Purchase Comparison',
                    'domain': [('id', 'in', domain_list)],
                    'res_model': 'purchase.comparison.brand',
                    'views': [[self.env.ref('purchase_comparison.purchase_compare_brand_tree_detailed').id, 'tree']],
                    'target': 'main',
                }
        elif self.b_type == 'yearly/quarterly' and self.report_type == 'summary':
            if self.quarter and self.year:
                domain_list = []
                if self.quarter == 'Q1':
                    date_start = '01-01-' + str(self.year)
                    date_end = '31-03-' + str(self.year)
                    prv_start = '01-01-' + str(int(self.year) - 1)
                    prv_end = '31-03-' + str(int(self.year) - 1)
                elif self.quarter == 'Q2':
                    date_start = '01-04-' + str(self.year)
                    date_end = '30-06-' + str(self.year)
                    prv_start = '01-04-' + str(int(self.year) - 1)
                    prv_end = '30-06-' + str(int(self.year) - 1)
                elif self.quarter == 'Q3':
                    date_start = '01-07-' + str(self.year)
                    date_end = '30-09-' + str(self.year)
                    prv_start = '01-07-' + str(int(self.year) - 1)
                    prv_end = '30-09-' + str(int(self.year) - 1)
                elif self.quarter == 'Q4':
                    date_start = '01-10-' + str(self.year)
                    date_end = '31-12-' + str(self.year)
                    prv_start = '01-10-' + str(int(self.year) - 1)
                    prv_end = '31-12-' + str(int(self.year) - 1)
                self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
                self.date_to = datetime.strptime(date_end, '%d-%m-%Y')
                pr_start = datetime.strptime(prv_start, '%d-%m-%Y')
                pr_end = datetime.strptime(prv_end, '%d-%m-%Y')
                inc = 1
                p_prv_value = 0
                domain = [('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                          ('order_id.state', 'in', ['purchase', 'done'])]
                if self.brand_ids:
                    domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
                if self.supplier_id:
                    domain.append(('order_id.partner_id', '=', self.supplier_id.id))
                po_line = self.env['purchase.order.line'].search(domain)
                brand = po_line.mapped('brand_id')
                company_currency = self.env.company.currency_id
                brand = list(set(brand))
                t_p_prv_value = 0
                t_p_value = 0
                t_s_value = 0
                t_on_ordrd = 0
                t_product_value = 0
                t_reserve_value = 0
                for brd in brand:
                    brd = self.env['product.manufacturer'].search([('name', '=', brd)])
                    if len(brd) > 0:
                        brd = brd[0]
                    value = self.env['stock.valuation.layer'].search([('product_id.brand_id', '=', brd.id)])
                    product_value = sum(value.mapped('value'))
                    # purchase
                    p_po_lines = po_line.filtered(lambda m: m.product_id.brand_id == brd)
                    p_value = 0
                    on_ordrd = 0
                    for po in p_po_lines:
                        p_value += po.product_qty * po.currency_id._convert(po.price_unit, company_currency,
                                                                            self.env.company, fields.Date.today())
                        if po.product_qty > po.qty_received and not po.ignored_remaining:
                            on_ordrd += (po.product_qty - po.qty_received) * po.currency_id._convert(po.price_unit,
                                                                                                     company_currency,
                                                                                                     self.env.company,
                                                                                                     fields.Date.today())
                    # prv_purchase
                    domain = [('order_id.date_order', '<=', pr_end), ('order_id.date_order', '>', pr_start),
                              ('order_id.state', 'in', ['purchase', 'done'])]
                    if self.brand_ids:
                        domain.append(('product_id.brand_id', '=', brd.id))
                    if self.supplier_id:
                        domain.append(('order_id.partner_id', '=', self.supplier_id.id))
                    po_prv_line = self.env['purchase.order.line'].search(domain)
                    p_prv_value = 0
                    for po in po_prv_line:
                        p_prv_value += po.product_qty * po.currency_id._convert(po.price_unit, company_currency,
                                                                                self.env.company, fields.Date.today())
                    # sale
                    so_line = self.env['sale.order.line'].search(
                        [('product_id.brand_id', '=', brd.id), ('order_id.date_order', '<=', self.date_to),
                         ('order_id.date_order', '>', self.date_from), ('order_id.state', 'in', ['sale', 'done','approved'])])
                    s_value = 0
                    reserve_value = 0
                    for so in so_line:
                        s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                              self.env.company, fields.Date.today())
                        reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                            so.price_unit, company_currency, self.env.company, fields.Date.today())
                    if brd.name:
                        git_line = self.env['shipment.advice.line'].search([
                            ('purchase_id', 'in', [pt.order_id.id for pt in po_line]),
                            ('vendor_id', '=', self.supplier_id.id),
                            ('product_id', 'in', [pt.product_id.id for pt in po_line]),
                            ('shipment_id.state', 'in', ['open', 'done'])
                        ])
                        if len(git_line) > 0:
                            for git in git_line:
                                compare = self.env['purchase.comparison.brand'].create({
                                    'supplier_id': self.supplier_id.id,
                                    'brand': brd.name,
                                    'b_type': self.b_type,
                                    'year': self.year,
                                    'report_type': self.report_type,
                                    'part_no': inc,
                                    'item_name': brd.name,
                                    'prv_amt': p_prv_value,
                                    'curr_amt': p_value,
                                    'pdt_sales_val': s_value,
                                    'res_pdt_val': reserve_value,
                                    'on_ord_pdt_val': on_ordrd,
                                    'curr_stock_val': product_value,
                                    'git_qty': git.received_packaging_qty,
                                    'git_val': git.shipment_id.name
                                })
                                inc += 1
                                domain_list.append(compare.id)
                        else:
                            compare = self.env['purchase.comparison.brand'].create({
                                'supplier_id': self.supplier_id.id,
                                'brand': brd.name,
                                'b_type': self.b_type,
                                'year': self.year,
                                'report_type': self.report_type,
                                'part_no': inc,
                                'item_name': brd.name,
                                'prv_amt': p_prv_value,
                                'curr_amt': p_value,
                                'pdt_sales_val': s_value,
                                'res_pdt_val': reserve_value,
                                'on_ord_pdt_val': on_ordrd,
                                'curr_stock_val': product_value,
                                'git_qty': False,
                                'git_val': False
                            })
                            inc += 1
                            domain_list.append(compare.id)

                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Supplier Brand Wise Purchase Comparison',
                    'domain': [('id', 'in', domain_list)],
                    'res_model': 'purchase.comparison.brand',
                    'views': [[self.env.ref('purchase_comparison.purchase_compare_brand_tree_summary').id, 'tree']],
                    'target': 'main',
                }
        elif self.b_type == 'yearly' and self.report_type == 'detailed':
            if self.year:
                domain_list = []
                date_start = '01-01-' + str(self.year)
                date_end = '31-12-' + str(self.year)
                prv_start = '01-01-' + str(int(self.year) - 1)
                prv_end = '31-12-' + str(int(self.year) - 1)
                self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
                self.date_to = datetime.strptime(date_end, '%d-%m-%Y')
                pr_start = datetime.strptime(prv_start, '%d-%m-%Y')
                pr_end = datetime.strptime(prv_end, '%d-%m-%Y')
                domain = [('order_id.partner_id', '=', self.supplier_id.id),
                          ('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                          ('order_id.state', 'in', ['purchase', 'done'])]
                if self.brand_ids:
                    domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
                po_line = self.env['purchase.order.line'].search(domain)
                products = po_line.mapped('product_id')
                for prd in products:
                    value = self.env['stock.valuation.layer'].search([('product_id', '=', prd.id)])
                    product_value = sum(value.mapped('value'))
                    onorderd_value = 0
                    onorderd_qty = 0
                    p_po_lines = po_line.filtered(lambda m: m.product_id == prd)
                    p_qty = 0
                    p_value = 0
                    company_currency = self.env.company.currency_id
                    s_value = 0
                    s_qty = 0
                    reserve_value = 0
                    r_qty = 0
                    p_prv_qty = 0
                    p_prv_value = 0
                    for po in p_po_lines:
                        p_qty += po.qty_received
                        p_value += po.qty_received * po.currency_id._convert(po.price_unit, company_currency,
                                                                             self.env.company, fields.Date.today())
                        if po.product_qty > po.qty_received and not po.ignored_remaining:
                            onorderd_qty += (po.product_qty - po.qty_received)
                            onorderd_value += (po.product_qty - po.qty_received) * po.currency_id._convert(
                                po.price_unit, company_currency, self.env.company, fields.Date.today())
                    br_qty_tot += p_qty
                    br_value_tot += p_value
                    if len(p_po_lines) > 0:
                        po_prv_line = self.env['purchase.order.line'].search(
                            [('product_id', '=', prd.id), ('order_id.date_order', '<=', pr_end),
                             ('order_id.date_order', '>', pr_start),
                             ('order_id.partner_id', '<=', self.supplier_id.id),
                             ('order_id.state', 'in', ['purchase', 'done'])])
                        for po in po_prv_line:
                            p_prv_qty += po.product_qty
                            p_prv_value += po.product_qty * po.price_unit
                        # sale
                        so_line = self.env['sale.order.line'].search(
                            [('product_id', '=', prd.id), ('order_id.date_order', '<=', self.date_to),
                             ('order_id.date_order', '>', self.date_from),
                             ('order_id.state', 'in', ['sale', 'done','approved'])])
                        for so in so_line:
                            s_qty += so.qty_delivered
                            s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                                  self.env.company,
                                                                                  fields.Date.today())
                            if so.product_uom_qty > so.qty_delivered:
                                r_qty += (so.product_uom_qty - so.qty_delivered)
                                reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                                    so.price_unit, company_currency, self.env.company, fields.Date.today())

                    total_stock = prd.qty_available
                    actual_stock = total_stock + onorderd_qty - r_qty
                    git_line = self.env['shipment.advice.line'].search([
                        ('purchase_id', 'in', [pt.order_id.id for pt in po_line]),
                        ('vendor_id', '=', self.supplier_id.id), ('product_id', '=', prd.id),
                        ('shipment_id.state', 'in', ['open', 'done'])
                    ])
                    for git in git_line:
                        compare = self.env['purchase.comparison.brand'].create({
                            'supplier_id': self.supplier_id.id,
                            'brand': prd.brand_id.name,
                            'quarter': self.quarter,
                            'year': self.year,
                            'b_type': self.b_type,
                            'part_no': prd.default_code,
                            'item_name': prd.name,
                            'curr_qty': p_qty,
                            'curr_amt': p_value,
                            'prv_qty': p_prv_qty,
                            'prv_amt': p_prv_value,
                            'tot_stock': total_stock,
                            'act_stock': actual_stock,
                            'pdt_sales_qty': s_qty,
                            'pdt_sales_val': s_value,
                            'res_pdt_val': reserve_value,
                            'res_pdt_qty': r_qty,
                            'on_ord_pdt_qty': onorderd_qty,
                            'on_ord_pdt_val': onorderd_value,
                            'curr_stock_val': product_value,
                            'git_qty': git.received_packaging_qty,
                            'git_val': git.shipment_id.name
                        })
                        domain_list.append(compare.id)
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Supplier Brand Wise Purchase Comparison',
                    'domain': [('id', 'in', domain_list)],
                    'res_model': 'purchase.comparison.brand',
                    'views': [[self.env.ref('purchase_comparison.purchase_compare_brand_tree_detailed').id, 'tree']],
                    'target': 'main',
                }
        elif self.b_type == 'yearly' and self.report_type == 'summary':
            if self.year:
                domain_list = []
                date_start = '01-01-' + str(self.year)
                date_end = '31-12-' + str(self.year)
                prv_start = '01-01-' + str(int(self.year) - 1)
                prv_end = '31-12-' + str(int(self.year) - 1)
                self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
                self.date_to = datetime.strptime(date_end, '%d-%m-%Y')
                pr_start = datetime.strptime(prv_start, '%d-%m-%Y')
                pr_end = datetime.strptime(prv_end, '%d-%m-%Y')
                inc = 1
                p_prv_value = 0
                domain = [('order_id.date_order', '<=', self.date_to), ('order_id.date_order', '>', self.date_from),
                          ('order_id.state', 'in', ['purchase', 'done'])]
                if self.brand_ids:
                    domain.append(('product_id.brand_id', 'in', self.brand_ids.ids))
                if self.supplier_id:
                    domain.append(('order_id.partner_id', '=', self.supplier_id.id))
                po_line = self.env['purchase.order.line'].search(domain)
                brand = po_line.mapped('brand_id')
                company_currency = self.env.company.currency_id
                brand = list(set(brand))
                t_p_prv_value = 0
                t_p_value = 0
                t_s_value = 0
                t_on_ordrd = 0
                t_product_value = 0
                t_reserve_value = 0
                for brd in brand:
                    print("brand-------->",brand)
                    brd = self.env['product.manufacturer'].search([('name', '=', brd)])
                    if len(brd) > 0:
                        brd = brd[0]
                    value = self.env['stock.valuation.layer'].search([('product_id.brand_id', '=', brd.id)])
                    product_value = sum(value.mapped('value'))
                    # purchase
                    p_po_lines = po_line.filtered(lambda m: m.product_id.brand_id == brd)
                    p_value = 0
                    on_ordrd = 0
                    for po in p_po_lines:
                        p_value += po.product_qty * po.currency_id._convert(po.price_unit, company_currency,
                                                                            self.env.company, fields.Date.today())
                        if po.product_qty > po.qty_received and not po.ignored_remaining:
                            on_ordrd += (po.product_qty - po.qty_received) * po.currency_id._convert(po.price_unit,
                                                                                                     company_currency,
                                                                                                     self.env.company,
                                                                                                     fields.Date.today())
                    # prv_purchase
                    domain = [('order_id.date_order', '<=', pr_end), ('order_id.date_order', '>', pr_start),
                              ('order_id.state', 'in', ['purchase', 'done'])]
                    if self.brand_ids:
                        domain.append(('product_id.brand_id', '=', brd.id))
                    if self.supplier_id:
                        domain.append(('order_id.partner_id', '=', self.supplier_id.id))
                    po_prv_line = self.env['purchase.order.line'].search(domain)
                    p_prv_value = 0
                    for po in po_prv_line:
                        p_prv_value += po.product_qty * po.currency_id._convert(po.price_unit, company_currency,
                                                                                self.env.company, fields.Date.today())
                    # sale
                    so_line = self.env['sale.order.line'].search(
                        [('product_id.brand_id', '=', brd.id), ('order_id.date_order', '<=', self.date_to),
                         ('order_id.date_order', '>', self.date_from), ('order_id.state', 'in', ['sale', 'done','approved'])])
                    s_value = 0
                    reserve_value = 0
                    for so in so_line:
                        s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                              self.env.company, fields.Date.today())
                        reserve_value += (so.product_uom_qty - so.qty_delivered) * so.currency_id._convert(
                            so.price_unit, company_currency, self.env.company, fields.Date.today())
                    if brd.name:
                        git_line = self.env['shipment.advice.line'].search([
                            ('purchase_id', 'in', [pt.order_id.id for pt in po_line]),
                            ('vendor_id', '=', self.supplier_id.id),
                            ('product_id', 'in', [pt.product_id.id for pt in po_line]),
                            ('shipment_id.state', 'in', ['open', 'done'])
                        ])
                        if len(git_line) > 0:
                            for git in git_line:
                                compare = self.env['purchase.comparison.brand'].create({
                                    'supplier_id': self.supplier_id.id,
                                    'brand': brd.name,
                                    'b_type': self.b_type,
                                    'year': self.year,
                                    'report_type': self.report_type,
                                    'part_no': inc,
                                    'item_name': brd.name,
                                    'prv_amt': p_prv_value,
                                    'curr_amt': p_value,
                                    'pdt_sales_val': s_value,
                                    'res_pdt_val': reserve_value,
                                    'on_ord_pdt_val': on_ordrd,
                                    'curr_stock_val': product_value,
                                    'git_qty': git.received_packaging_qty,
                                    'git_val': git.shipment_id.name
                                })
                                inc += 1
                                domain_list.append(compare.id)
                        else:
                            compare = self.env['purchase.comparison.brand'].create({
                                'supplier_id': self.supplier_id.id,
                                'brand': brd.name,
                                'b_type': self.b_type,
                                'year': self.year,
                                'report_type': self.report_type,
                                'part_no': inc,
                                'item_name': brd.name,
                                'prv_amt': p_prv_value,
                                'curr_amt': p_value,
                                'pdt_sales_val': s_value,
                                'res_pdt_val': reserve_value,
                                'on_ord_pdt_val': on_ordrd,
                                'curr_stock_val': product_value,
                                'git_qty': False,
                                'git_val': False
                            })
                            inc += 1
                            domain_list.append(compare.id)
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Supplier Brand Wise Purchase Comparison',
                    'domain': [('id', 'in', domain_list)],
                    'res_model': 'purchase.comparison.brand',
                    'views': [[self.env.ref('purchase_comparison.purchase_compare_brand_tree_summary').id, 'tree']],
                    'target': 'main',
                }