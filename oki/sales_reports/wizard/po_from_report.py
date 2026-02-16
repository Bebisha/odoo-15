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


class ReprderForm(models.Model):
    _name = 'reorder.data'
    _description = 're-order Form'
    _rec_name = 'supplier_id'

    date = fields.Date(default=fields.Date.to_string(date.today()))
    supplier_id = fields.Many2one('res.partner')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    state = fields.Selection([('draft', 'Draft'), ('po_created', 'PO Created')], default='draft')
    data_line_ids = fields.One2many('reorder.data.line', 'reorder_id')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def export_record(self):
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
        report_name = 'Re-order Excel'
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
        cs_grp_gs = workbook.add_format({'border': 1, 'color': 'red', 'align': 'center'})
        text_bold = workbook.add_format({'border': 1, 'bg_color': '#ddd4f3', 'align': 'left', 'bold': True})
        date_format = workbook.add_format({'num_format': 'dd-mm-yyyy','bold': True})
        float_format = workbook.add_format({'num_format': '0.00','bold': True})
        reorder_sheet = workbook.add_worksheet("RE-ORDER REPORT")
        row = 0
        date_style = workbook.add_format({'text_wrap': True, 'num_format': 'dd-mm-yyyy'})
        # reorder_sheet.write(row, 0, 'id', bold)
        # reorder_sheet.set_column(row, 0, 20)
        # reorder_sheet.write(row, 1, 'supplier_id', bold)
        reorder_sheet.write(row, 1, 'SUPPLIER', bold)
        # reorder_sheet.write(row, 2,'date', date_style)
        # reorder_sheet.write(row, 2, 'company_id', bold)
        reorder_sheet.write(row, 2, 'COMPANY', bold)
        reorder_sheet.set_column(row, 2, 20)
        # reorder_sheet.write(row, 3, 'data_line_ids/id', bold)
        # reorder_sheet.write(row, 4, 'data_line_ids/default_code', bold)
        reorder_sheet.write(row, 3, 'PART NUMBER', bold)
        reorder_sheet.set_column(row, 3, 20)
        reorder_sheet.write(row, 4, 'PRODUCT', bold)
        reorder_sheet.set_column(row, 4, 20)
        reorder_sheet.write(row, 5, 'BRAND', bold)
        reorder_sheet.set_column(row, 5, 20)
        reorder_sheet.write(row, 6, 'ETA', bold)
        reorder_sheet.set_column(row, 6, 20)
        reorder_sheet.write(row, 7, 'GIT', bold)
        # reorder_sheet.write(row, 6, 'data_line_ids/lot_id', bold)
        reorder_sheet.set_column(row, 7, 20)
        # reorder_sheet.write(row, 7, 'data_line_ids/sale_qty', bold)
        reorder_sheet.write(row, 8, 'SALE QTY', bold)
        reorder_sheet.set_column(row, 8, 20)
        # reorder_sheet.write(row, 8, 'data_line_ids/tot_sale_amount', bold)
        reorder_sheet.write(row, 9, 'SALE AMOUNT', bold)
        reorder_sheet.set_column(row, 9, 20)
        # reorder_sheet.write(row, 9, 'data_line_ids/total_cost', bold)
        reorder_sheet.write(row, 10, 'TOTAL COST', bold)
        reorder_sheet.set_column(row, 10, 20)
        # reorder_sheet.write(row, 10, 'data_line_ids/profit', bold)
        reorder_sheet.write(row, 11, 'PROFIT', bold)
        reorder_sheet.set_column(row, 11, 20)
        reorder_sheet.write(row, 12, 'PROFIT %', bold)
        # reorder_sheet.write(row, 11, 'data_line_ids/profit_per', bold)
        reorder_sheet.set_column(row, 12, 20)
        # reorder_sheet.write(row, 12, 'data_line_ids/cur_stock', bold)
        reorder_sheet.write(row, 13, 'CURRENT STOCK', bold)
        reorder_sheet.set_column(row, 13, 20)
        reorder_sheet.write(row, 14, 'RESERVED STOCK', bold)
        # reorder_sheet.write(row, 13, 'data_line_ids/reverse_stock', bold)
        reorder_sheet.set_column(row, 14, 20)
        # reorder_sheet.write(row, 14, 'data_line_ids/on_ordered', bold)
        reorder_sheet.write(row, 15, 'ON ORDERED', bold)
        reorder_sheet.set_column(row, 15, 20)
        # reorder_sheet.write(row, 16, 'data_line_ids/eta_git', date_style)
        reorder_sheet.write(row, 16, 'ACTUAL STOCK', bold)
        # reorder_sheet.write(row, 15, 'data_line_ids/actual_stk', bold)
        reorder_sheet.set_column(row, 16, 20)
        # reorder_sheet.write(row, 16, 'data_line_ids/monthly_sale', bold)
        reorder_sheet.write(row, 17, 'MONTHLY SALE', bold)
        reorder_sheet.set_column(row, 17, 20)
        reorder_sheet.write(row, 18, 'MONTHLY INV', bold)
        # reorder_sheet.write(row, 17, 'data_line_ids/month_inv', bold)
        reorder_sheet.set_column(row, 18, 20)
        reorder_sheet.write(row, 19, 'RESERVED PRODUCT VALUE', bold)
        # reorder_sheet.write(row, 18, 'data_line_ids/reserved_prdct_value', bold)
        reorder_sheet.set_column(row, 19, 20)
        # reorder_sheet.write(row, 19, 'data_line_ids/onordered_prdct_value', bold)
        reorder_sheet.write(row, 20, 'ON ORDERED PRODUCT VALUE', bold)
        reorder_sheet.set_column(row, 20, 20)
        # reorder_sheet.write(row, 20, 'data_line_ids/current_invntory_value', bold)
        reorder_sheet.write(row, 21, 'CURRENT INV VALUE', bold)
        reorder_sheet.set_column(row, 21, 20)
        reorder_sheet.write(row, 22, 'REORDER QTY', bold)
        # reorder_sheet.write(row, 21, 'data_line_ids/reordrd_qty', bold)
        reorder_sheet.set_column(row, 22, 20)
        row += 1
        for rec in self:
            ir_model_data = self.sudo().env['ir.model.data']
            postfix = 0
            name = '%s_%s' % (self._table, self.id)
            while ir_model_data.search([('module', '=', '__export__'), ('name', '=', name)]):
                postfix += 1
                name = '%s_%s_%s' % (self._table, self.id, postfix)
            ir_model_data.create({
                'model': self._name,
                'res_id': self.id,
                'module': '__export__',
                'name': name, })
            # reorder_sheet.write(row, 0, rec.get_metadata()[0].get('xmlid'), bold)
            # reorder_sheet.write(row, 0, rec.id, bold)
            reorder_sheet.write(row, 1, rec.supplier_id.display_name, bold)
            # reorder_sheet.write(row, 2, rec.date, bold)
            reorder_sheet.write(row, 2, rec.company_id.name, bold)
            for line in rec.data_line_ids:
                ir_model_data = self.sudo().env['ir.model.data']
                postfix = 0
                name = '%s_%s' % (line._table, line.id)
                while ir_model_data.search([('module', '=', '__export__'), ('name', '=', name)]):
                    postfix += 1
                    name = '%s_%s_%s' % (line._table, line.id, postfix)
                ir_model_data.create({
                    'model': line._name,
                    'res_id': line.id,
                    'module': '__export__',
                    'name': name, })
                # reorder_sheet.write(row, 3, line.get_metadata()[0].get('xmlid'), bold)
                # reorder_sheet.write(row, 3, line.id, bold)
                reorder_sheet.write(row, 3, line.default_code, bold)
                reorder_sheet.write(row, 4, line.product_id.name, bold)
                reorder_sheet.write(row, 5, line.product_id.brand_id.name, bold)
                reorder_sheet.write(row, 6, line.expected_time_arrival if line.expected_time_arrival else '', date_format)
                reorder_sheet.write(row, 7, line.git, float_format)
                reorder_sheet.write(row, 8, line.sale_qty, float_format)
                reorder_sheet.write(row, 9, line.tot_sale_amount, float_format)
                reorder_sheet.write(row, 10, line.total_cost, float_format)
                reorder_sheet.write(row, 11, line.profit, float_format)
                reorder_sheet.write(row, 12, line.profit_per, float_format)
                reorder_sheet.write(row, 13, line.cur_stock, float_format)
                reorder_sheet.write(row, 14, line.reverse_stock, float_format)
                reorder_sheet.write(row, 15, line.on_ordered, float_format)
                # reorder_sheet.write(row, 16,line.eta_git, bold)
                reorder_sheet.write(row, 16, line.actual_stk, float_format)
                reorder_sheet.write(row, 17, line.monthly_sale, float_format)
                reorder_sheet.write(row, 18, line.month_inv, float_format)
                reorder_sheet.write(row, 19, line.reserved_prdct_value, float_format)
                reorder_sheet.write(row, 20, line.onordered_prdct_value, float_format)
                reorder_sheet.write(row, 21, line.current_invntory_value, float_format)
                reorder_sheet.write(row, 22, line.reordrd_qty, float_format)
                row += 1

    def create_po(self):
        vals = []
        for line in self.data_line_ids:
            if line.reordrd_qty > 0:
                vals.append((0, 0, {
                    'product_id': line.product_id.id,
                    'product_qty': line.reordrd_qty,
                    'price_unit': line.total_cost / line.reordrd_qty,
                }))
        po = self.env['purchase.order'].create({'partner_id': self.supplier_id.id, 'order_line': vals})
        self.state = 'po_created'
        return {
            'name': _('PO'),
            'view_mode': 'form',
            'res_model': 'purchase.order',
            'view_id': self.env.ref('purchase.purchase_order_form').id,
            'type': 'ir.actions.act_window',
            'res_id': po.id,
        }


class ReprderFormLine(models.Model):
    _name = 'reorder.data.line'
    _description = 're-order Form line'

    state = fields.Selection([('draft', 'Draft'), ('po_created', 'PO Created')], default='draft')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    supplier_id = fields.Many2one('res.partner')
    reorder_id = fields.Many2one('reorder.data')
    default_code = fields.Char()
    product_id = fields.Many2one('product.product')
    lot_id = fields.Many2one('stock.production.lot')
    sale_qty = fields.Float()
    tot_sale_amount = fields.Float()
    total_cost = fields.Float()
    profit = fields.Float()
    profit_per = fields.Float()
    cur_stock = fields.Float()
    reverse_stock = fields.Float()
    on_ordered = fields.Float()
    eta_git = fields.Date()
    actual_stk = fields.Float()
    monthly_sale = fields.Float()
    month_inv = fields.Float()
    reserved_prdct_value = fields.Float()
    onordered_prdct_value = fields.Float()
    current_invntory_value = fields.Float()
    reordrd_qty = fields.Float()
    git = fields.Float()
    brand_id = fields.Many2one('product.manufacturer', string='Brand', related='product_id.brand_id')
    expected_time_arrival = fields.Date(string='ETA', readonly=True)
