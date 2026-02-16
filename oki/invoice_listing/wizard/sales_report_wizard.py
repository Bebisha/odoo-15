import time
from odoo.tools import float_is_zero
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_repr
import time

import xlsxwriter
from io import BytesIO

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class SalesWizard(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'sales.report.wizard'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    date_from = fields.Date(default=time.strftime('%Y-01-01'))
    date_to = fields.Date(default=lambda self: date.today())
    report_type = fields.Selection([('summary', 'Summary'), ('detailed', 'Detailed')], default='summary')
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    date_inv = fields.Date(string='Date')
    inv_no = fields.Char(string='Invoice No')
    code = fields.Char(string='Code')
    customer_det = fields.Char(string='Customer')
    customer_po_no = fields.Char(string='Customer Po No')
    discount = fields.Float(string='Discount')
    amount = fields.Float(string='Amount')
    cost = fields.Float(string='Cost')
    profit = fields.Float(string='Profit')
    profit_percnt = fields.Float(string='Profit %')
    part_no = fields.Char(string='Part No')
    item_name = fields.Char(string="Item Name")
    brand_id = fields.Many2one('product.manufacturer', store=True)
    boe_ref = fields.Char(string="GRV")
    location_id = fields.Char(string="Location")
    qty = fields.Float(string="Quantity")
    price = fields.Float(string="Price")
    do_no = fields.Char(string='DO No')
    po_no = fields.Char(string='PO No')
    boe_no = fields.Char(string='BOE No')
    op_type = fields.Selection([('fze-llc', 'FZE to LLC'), ('llc-fze', 'LLC to FZE')],string="Report Type",default='fze-llc')
    def _print_report(self, data):
        res = {}
        data = {
            'model': 'sales.report.wizard',
            'form': self.read()[0]
        }
        return self.env.ref('invoice_listing.action_sales_report_statement').with_context(landscape=True).report_action(
            self, data=data)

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
        report_name = 'Invoice Listing'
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

        bold = workbook.add_format({'bold': True, 'bg_color': '#afcaf3', 'color': 'green'})
        border_text_left = workbook.add_format({'border': 1, 'bg_color': '#afcaf3', 'align': 'left'})
        text_bold = workbook.add_format({'border': 1, 'bg_color': '#b5c910', 'align': 'left', 'bold': True})
        rebate_sheet = workbook.add_worksheet("Invoice Listing")
        row = 0
        rebate_sheet.write(row, 1, "Date From:" + str(self.date_from) + "- Date To:" + str(self.date_to),
                           border_text_left)
        rebate_sheet.write(row, 2, "", border_text_left)
        rebate_sheet.write(row, 3, "", border_text_left)
        if self.report_type == 'summary':
            row = 1
            rebate_sheet.write(row, 4, "INVOICE LISTING -Summary", text_bold)
            rebate_sheet.write(row, 5, '', text_bold)
            row += 1
            col = 0
            rebate_sheet.write(row, col, 'Date', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Inv No', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Code', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Customer', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Discount', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Amount', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Cost', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Profit', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Profit%', border_text_left)
            row += 1
            g_total = 0
            amount_total = 0
            discount = 0
            less_discount = 0
            credit_sale = 0
            add_freight = 0
            total_sale = 0
            less_return = 0
            net_sale = 0
            sale_return = self.env['account.move'].search(
                [('invoice_date', '<=', self.date_to), ('invoice_date', '>=', self.date_from),
                 ('move_type', '=', 'out_refund'),
                 ('state', '=', 'posted')])
            less_return = sum(sale_return.mapped('amount_total'))
            invoice = self.env['account.move'].search(
                [('invoice_date', '<=', self.date_to), ('invoice_date', '>=', self.date_from),
                 ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')])
            g_total = sum(invoice.mapped('amount_untaxed'))
            amount_total = sum(invoice.mapped('amount_total'))
            less_discount = g_total - sum(invoice.mapped('amount_discount'))
            total_sale = amount_total + add_freight
            net_sale = total_sale - less_return
            for inv in invoice:
                cost = 0
                for line in inv.invoice_line_ids:
                    cost += line.cost * line.quantity
                margin = inv.amount_untaxed - cost - inv.amount_discount
                margin_per = (margin / inv.amount_untaxed) * 100 if inv.amount_untaxed != 0 else 0
                col = 0
                rebate_sheet.write(row, col, str(inv.invoice_date), border_text_left)
                col += 1
                rebate_sheet.write(row, col, inv.name, border_text_left)
                col += 1
                rebate_sheet.write(row, col, inv.partner_id.cust_sequence, border_text_left)
                col += 1
                rebate_sheet.write(row, col, inv.partner_id.name, border_text_left)
                col += 1
                rebate_sheet.write(row, col, inv.amount_discount, border_text_left)
                col += 1
                rebate_sheet.write(row, col, inv.amount_untaxed, border_text_left)
                col += 1
                rebate_sheet.write(row, col, " %.2f" % float(cost), border_text_left)
                col += 1
                rebate_sheet.write(row, col,  " %.2f" % float(margin), border_text_left)
                col += 1
                rebate_sheet.write(row, col,  " %.2f" % float(margin_per), border_text_left)
                row += 1
            row += 1
            n_format = workbook.add_format({'num_format': '0.00'})
            rebate_sheet.write(row, 5, 'Grand Total', border_text_left)
            rebate_sheet.write(row, 6, g_total, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Gross Sales', border_text_left)
            rebate_sheet.write(row, 6, amount_total, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Less Discount', border_text_left)
            rebate_sheet.write(row, 6, float(less_discount), n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Credit Sales', border_text_left)
            rebate_sheet.write(row, 6, credit_sale, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Add Freight', border_text_left)
            rebate_sheet.write(row, 6, add_freight, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Total Sales', border_text_left)
            rebate_sheet.write(row, 6, total_sale, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Less Return', border_text_left)
            rebate_sheet.write(row, 6, less_return, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Net Sales', border_text_left)
            rebate_sheet.write(row, 6, net_sale, n_format)

            # rebate_sheet.write(row, col, "Grand Total", border_text_left)
        else:
            row = 1
            rebate_sheet.write(row, 2, "INVOICE LISTING -Detailed", text_bold)
            rebate_sheet.write(row, 3, '', text_bold)
            rebate_sheet.write(row, 4, '', text_bold)
            rebate_sheet.write(row, 5, '', text_bold)
            row += 1
            sale_return = self.env['account.move'].search(
                [('invoice_date', '<=', self.date_to), ('invoice_date', '>=', self.date_from),
                 ('move_type', '=', 'out_refund'),
                 ('state', '=', 'posted')])
            less_return = sum(sale_return.mapped('amount_total'))
            invoice = self.env['account.move'].search(
                [('invoice_date', '<=', self.date_to), ('invoice_date', '>=', self.date_from),
                 ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')], order='partner_id asc')
            data = []
            inv_line = []
            amount_total = sum(invoice.mapped('amount_total'))
            discount = sum(invoice.mapped('amount_discount'))
            less_discount = amount_total - discount
            credit_sale = 0
            add_freight = 0
            total_sale = amount_total + credit_sale + add_freight
            net_sale = total_sale - less_return
            for inv in invoice.invoice_line_ids:
                inv_line.append(inv)
            row += 1
            col = 0
            rebate_sheet.write(row, col, 'Date', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Inv No', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Customer', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Part No', border_text_left)
            col += 1
            rebate_sheet.set_column(row, col, 20)
            rebate_sheet.write(row, col, 'Item Name', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Location', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Quantity', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Price', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'Amount', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'DO No', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'PO No', border_text_left)
            col += 1
            rebate_sheet.set_column(row, col, 20)
            rebate_sheet.write(row, col, 'GRV', border_text_left)
            col += 1
            rebate_sheet.write(row, col, 'BOE No', border_text_left)
            col += 1
            if len(inv_line) > 0:
                inr = 0
                partner = inv_line[0].partner_id.id
                total = 0
                g_total = 0
                while (inr < len(inv_line)):
                    if inv_line[inr].partner_id.id == partner:
                        res = inv_line[inr].move_id._get_invoiced_lot_values_by_product(inv_line[inr].product_id.id)
                        if len(res) > 0:
                            for rs in res:
                                lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                                qty_float = float(rs['quantity'].replace(',', '')) if 'quantity' in rs and rs[
                                    'quantity'] else 0.0
                                row += 1
                                col = 0
                                rebate_sheet.write(row, col, str(inv_line[inr].move_id.invoice_date), border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].move_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].move_id.partner_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].product_id.default_code, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].product_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, '', border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, qty_float, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].price_unit, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, qty_float * float(inv_line[inr].price_unit),
                                                   border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, lot.picking_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, lot.purchase_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, rs['lot_name'], border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, lot.picking_id.po_boe_no, border_text_left)
                                col += 1
                                # line_data ={'type':'line','date':inv_line[inr].move_id.invoice_date,'inv_no':inv_line[inr].move_id.name,'cust':inv_line[inr].move_id.partner_id.name,'part_no':inv_line[inr].product_id.default_code,'name':inv_line[inr].product_id.name,'lot_name':rs['lot_name'],'location':'','qty':rs['quantity'],'price':inv_line[inr].price_unit,'amount':float(rs['quantity']) *float(inv_line[inr].price_unit),'do':lot.picking_id.name,'po':lot.purchase_id.name,'boe':lot.boe_id.name}
                                # data.append(line_data)
                                total += qty_float * float(inv_line[inr].price_unit)
                                g_total += qty_float * float(inv_line[inr].price_unit)
                        else:
                            row += 1
                            col = 0
                            rebate_sheet.write(row, col, str(inv_line[inr].move_id.invoice_date), border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].move_id.name, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].move_id.partner_id.name, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].product_id.default_code, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].product_id.name, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].quantity, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].price_unit, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].quantity * inv_line[inr].price_unit,
                                               border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            # line_data = {'type': 'line', 'date': inv_line[inr].move_id.invoice_date,
                            #              'inv_no': inv_line[inr].move_id.name, 'cust': inv_line[inr].move_id.partner_id.name,
                            #              'part_no': inv_line[inr].product_id.default_code, 'name': inv_line[inr].product_id.name,'lot_name':'',
                            #              'location': '', 'qty':inv_line[inr].quantity, 'price': inv_line[inr].price_unit,
                            #              'amount': inv_line[inr].quantity * inv_line[inr].price_unit, 'do': '',
                            #              'po': '', 'boe': ''}
                            # data.append(line_data)
                            total += inv_line[inr].quantity * inv_line[inr].price_unit
                            g_total += inv_line[inr].quantity * inv_line[inr].price_unit
                    else:
                        row += 1
                        col = 0
                        # rebate_sheet.write_merge(row, row, col + 1, col + 2, date, text_left)
                        rebate_sheet.write(row, col, "Customer Total", bold)
                        rebate_sheet.write(row, col + 1, "", border_text_left)
                        rebate_sheet.write(row, col + 2, "", border_text_left)
                        rebate_sheet.write(row, col + 3, "", border_text_left)
                        rebate_sheet.write(row, col + 4, "", border_text_left)
                        rebate_sheet.write(row, col + 5, "", border_text_left)
                        rebate_sheet.write(row, col + 6, "", border_text_left)
                        rebate_sheet.write(row, col + 7, "", border_text_left)
                        col += 7
                        rebate_sheet.write(row, col, total, bold)
                        rebate_sheet.write(row, col + 1, "", border_text_left)
                        rebate_sheet.write(row, col + 2, "", border_text_left)
                        rebate_sheet.write(row, col + 3, "", border_text_left)
                        rebate_sheet.write(row, col + 4, "", border_text_left)
                        rebate_sheet.write(row, col + 5, "", border_text_left)
                        partner = inv_line[inr].partner_id.id
                        res = inv_line[inr].move_id._get_invoiced_lot_values_by_product(inv_line[inr].product_id.id)
                        if len(res) > 0:
                            for rs in res:
                                lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                                qty_float = float(rs['quantity'].replace(',', '')) if 'quantity' in rs and rs[
                                    'quantity'] else 0.0
                                row += 1
                                col = 0
                                rebate_sheet.write(row, col, str(inv_line[inr].move_id.invoice_date), border_text_left)
                                col += 1

                                rebate_sheet.write(row, col, inv_line[inr].move_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].move_id.partner_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].product_id.default_code, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].product_id.name, border_text_left)
                                col += 1

                                rebate_sheet.write(row, col, '', border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, qty_float, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, inv_line[inr].price_unit, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, qty_float * float(inv_line[inr].price_unit),
                                                   border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, lot.picking_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, lot.purchase_id.name, border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, rs['lot_name'], border_text_left)
                                col += 1
                                rebate_sheet.write(row, col, lot.picking_id.po_boe_no, border_text_left)
                                col += 1
                                total += qty_float * float(inv_line[inr].price_unit)
                                g_total += qty_float * float(inv_line[inr].price_unit)
                        else:
                            row += 1
                            col = 0
                            rebate_sheet.write(row, col, str(inv_line[inr].move_id.invoice_date), border_text_left)
                            col += 1

                            rebate_sheet.write(row, col, inv_line[inr].move_id.name, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].move_id.partner_id.name, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].product_id.default_code, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].product_id.name, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].quantity, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].price_unit, border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, inv_line[inr].quantity * inv_line[inr].price_unit,
                                               border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            rebate_sheet.write(row, col, '', border_text_left)
                            col += 1
                            # line_data = {'type': 'line', 'date': inv_line[inr].move_id.invoice_date,
                            #              'inv_no': inv_line[inr].move_id.name,
                            #              'cust': inv_line[inr].move_id.partner_id.name,
                            #              'part_no': inv_line[inr].product_id.default_code,
                            #              'name': inv_line[inr].product_id.name, 'lot_name': '',
                            #              'location': '', 'qty': inv_line[inr].quantity,
                            #              'price': inv_line[inr].price_unit,
                            #              'amount': inv_line[inr].quantity * inv_line[inr].price_unit, 'do': '',
                            #              'po': '', 'boe': ''}
                            # data.append(line_data)
                            total += inv_line[inr].quantity * inv_line[inr].price_unit
                            g_total += inv_line[inr].quantity * inv_line[inr].price_unit
                    inr += 1
                row += 1
                col = 0
                rebate_sheet.write(row, col, "Customer Total", bold)
                rebate_sheet.write(row, col + 1, "", border_text_left)
                rebate_sheet.write(row, col + 2, "", border_text_left)
                rebate_sheet.write(row, col + 3, "", border_text_left)
                rebate_sheet.write(row, col + 4, "", border_text_left)
                rebate_sheet.write(row, col + 5, "", border_text_left)
                rebate_sheet.write(row, col + 6, "", border_text_left)
                rebate_sheet.write(row, col + 7, "", border_text_left)
                col += 7
                rebate_sheet.write(row, col, total, bold)
                rebate_sheet.write(row, col + 1, "", border_text_left)
                rebate_sheet.write(row, col + 2, "", border_text_left)
                rebate_sheet.write(row, col + 3, "", border_text_left)
                rebate_sheet.write(row, col + 4, "", border_text_left)
                rebate_sheet.write(row, col + 5, "", border_text_left)
            row += 1
            n_format = workbook.add_format({'num_format': '0.00'})
            rebate_sheet.write(row, 5, 'Grand Total', border_text_left)
            rebate_sheet.write(row, 6, g_total, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Gross Sales', border_text_left)
            rebate_sheet.write(row, 6, amount_total, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Less Discount', border_text_left)
            rebate_sheet.write(row, 6, float(less_discount), n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Credit Sales', border_text_left)
            rebate_sheet.write(row, 6, credit_sale, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Add Freight', border_text_left)
            rebate_sheet.write(row, 6, add_freight, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Total Sales', border_text_left)
            rebate_sheet.write(row, 6, total_sale, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Less Return', border_text_left)
            rebate_sheet.write(row, 6, less_return, n_format)
            row += 1
            rebate_sheet.write(row, 5, 'Net Sales', border_text_left)
            rebate_sheet.write(row, 6, net_sale, n_format)

    def action_view_intercompany_tree(self):
        if self.op_type == 'fze-llc':
            invoice = self.env['account.move'].search(
                [('partner_id.is_llc', '=', True),
                 ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')])
        else:
            invoice = self.env['account.move'].search(
                [('partner_id.is_partner_oki', '=', True),
                 ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')])
        data_list = []
        for inv in invoice:
                cost = 0
                for line in inv.invoice_line_ids:
                    cost += line.cost * line.quantity
                margin = inv.amount_untaxed - cost - inv.amount_discount
                margin_per = (margin / inv.amount_untaxed) * 100 if inv.amount_untaxed != 0 else 0
                record = self.env['sales.report.wizard'].create({
                    'date_inv': inv.invoice_date,
                    'inv_no': inv.name,
                    'code': inv.partner_id.cust_sequence,
                    'customer_det': inv.partner_id.name,
                    'discount': inv.amount_discount,
                    'amount': inv.amount_untaxed,
                    'cost': cost,
                    'profit': margin,
                    'profit_percnt': margin_per
                })
                data_list.append(record.id)
        view_id = self.env.ref('invoice_listing.sales_summary_wizard_tree_view_id').id
        return {
            'name': _('Invoice Listing'),
            'view_mode': 'tree',
            'res_model': 'sales.report.wizard',
            'domain': [('id', 'in', data_list)],
            'view_id': view_id,
            'type': 'ir.actions.act_window',
            'target': 'main'
        }

    def action_view_tree(self):
        if self.report_type == 'summary':
            domain_list = []
            invoice = self.env['account.move'].search(
                [('invoice_date', '<=', self.date_to), ('invoice_date', '>=', self.date_from),
                 ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')])
            for inv in invoice:
                cost = 0
                for line in inv.invoice_line_ids:
                    cost += line.cost * line.quantity
                margin = inv.amount_untaxed - cost - inv.amount_discount
                margin_per = (margin / inv.amount_untaxed) * 100 if inv.amount_untaxed != 0 else 0
                record = self.env['sales.report.wizard'].create({
                    'date_inv': inv.invoice_date,
                    'inv_no': inv.name,
                    'code': inv.partner_id.cust_sequence,
                    'customer_det': inv.partner_id.name,
                    'discount': inv.amount_discount,
                    'amount': inv.amount_untaxed,
                    'cost': cost,
                    'profit': margin,
                    'profit_percnt': margin_per
                })
                domain_list.append(record.id)
            view_id = self.env.ref('invoice_listing.sales_summary_wizard_tree_view_id').id
        else:
            domain_list = []
            sale_return = self.env['account.move'].search(
                [('invoice_date', '<=', self.date_to), ('invoice_date', '>=', self.date_from),
                 ('move_type', '=', 'out_refund'),
                 ('state', '=', 'posted')])
            less_return = sum(sale_return.mapped('amount_total'))
            invoice = self.env['account.move'].search(
                [('invoice_date', '<=', self.date_to), ('invoice_date', '>=', self.date_from),
                 ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')], order='partner_id asc')
            data = []
            inv_line = []
            amount_total = sum(invoice.mapped('amount_total'))
            discount = sum(invoice.mapped('amount_discount'))
            less_discount = amount_total - discount
            credit_sale = 0
            add_freight = 0
            total_sale = amount_total + credit_sale + add_freight
            net_sale = total_sale - less_return
            for inv in invoice.invoice_line_ids:
                inv_line.append(inv)
            if len(inv_line) > 0:
                inr = 0
                partner = inv_line[0].partner_id.id
                total = 0
                g_total = 0
                while (inr < len(inv_line)):
                    if inv_line[inr].partner_id.id == partner:
                        res = inv_line[inr].move_id._get_invoiced_lot_values_by_product(inv_line[inr].product_id.id)
                        if len(res) > 0:
                            for rs in res:
                                print("rs---->",rs)
                                lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                                qty_float = float(rs['quantity'].replace(',', '')) if 'quantity' in rs and rs[
                                    'quantity'] else 0.0

                                record = self.env['sales.report.wizard'].create({
                                    'date_inv': inv_line[inr].move_id.invoice_date,
                                    'inv_no': inv_line[inr].move_id.name,
                                    'customer_det': inv_line[inr].move_id.partner_id.name,
                                    'customer_po_no':inv_line[inr].move_id.ref,
                                    'part_no': inv_line[inr].product_id.default_code,
                                    'item_name': inv_line[inr].product_id.name,
                                    'brand_id':inv_line[inr].product_id.brand_id.id,
                                    'boe_ref': rs['lot_name'],
                                    'location_id':lot.picking_id.location_dest_id.complete_name,
                                    'qty': qty_float,
                                    'price': inv_line[inr].price_unit,
                                    'amount': qty_float * float(inv_line[inr].price_unit),
                                    'do_no': lot.picking_id.name,
                                    'po_no': lot.purchase_id.name,
                                    # 'boe_no': lot.boe_id.name
                                })
                                domain_list.append(record.id)
                        else:
                            record = self.env['sales.report.wizard'].create({
                                'date_inv': inv_line[inr].move_id.invoice_date,
                                'inv_no': inv_line[inr].move_id.name,
                                'customer_det': inv_line[inr].move_id.partner_id.name,
                                'customer_po_no': inv_line[inr].move_id.ref,
                                'part_no': inv_line[inr].product_id.default_code,
                                'item_name': inv_line[inr].product_id.name,
                                'brand_id': inv_line[inr].product_id.brand_id.id,
                                # 'boe_ref': rs['lot_name'],
                                'qty': inv_line[inr].quantity,
                                'price': inv_line[inr].price_unit,
                                'amount': inv_line[inr].quantity * inv_line[inr].price_unit,
                                # 'do_no': lot.picking_id.name,
                                # 'po_no': lot.purchase_id.name,
                                # 'boe_no': lot.boe_id.name
                            })
                            domain_list.append(record.id)
                    else:
                        partner = inv_line[inr].partner_id.id
                        res = inv_line[inr].move_id._get_invoiced_lot_values_by_product(inv_line[inr].product_id.id)
                        if len(res) > 0:
                            for rs in res:
                                lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                                qty_float = float(rs['quantity'].replace(',', '')) if 'quantity' in rs and rs[
                                    'quantity'] else 0.0
                                record = self.env['sales.report.wizard'].create({
                                    'date_inv': inv_line[inr].move_id.invoice_date,

                                    'inv_no': inv_line[inr].move_id.name,
                                    'customer_det': inv_line[inr].move_id.partner_id.name,
                                    'customer_po_no': inv_line[inr].move_id.ref,
                                    'part_no': inv_line[inr].product_id.default_code,
                                    'item_name': inv_line[inr].product_id.name,
                                    'brand_id': inv_line[inr].product_id.brand_id.id,
                                    'boe_ref': rs['lot_name'],
                                    'qty': qty_float,
                                    'price': inv_line[inr].price_unit,
                                    'amount': qty_float * float(inv_line[inr].price_unit),
                                    # 'do_no': lot.picking_id.name,
                                    # 'po_no': lot.purchase_id.name,
                                    # 'boe_no': lot.boe_id.name
                                    'location_id': lot.picking_id.location_dest_id.complete_name,
                                    'do_no': lot.picking_id.name,
                                    'po_no': lot.purchase_id.name,
                                })
                                domain_list.append(record.id)
                        else:
                            record = self.env['sales.report.wizard'].create({
                                'date_inv': inv_line[inr].move_id.invoice_date,
                                'inv_no': inv_line[inr].move_id.name,
                                'customer_det': inv_line[inr].move_id.partner_id.name,
                                'customer_po_no': inv_line[inr].move_id.ref,
                                'part_no': inv_line[inr].product_id.default_code,
                                'item_name': inv_line[inr].product_id.name,
                                'brand_id': inv_line[inr].product_id.brand_id.id,
                                # 'boe_ref': rs['lot_name'],
                                'qty': inv_line[inr].quantity,
                                'price': inv_line[inr].price_unit,
                                'amount': inv_line[inr].quantity * inv_line[inr].price_unit,
                                # 'do_no': lot.picking_id.name,
                                # 'po_no': lot.purchase_id.name,
                                # 'boe_no': lot.boe_id.name
                            })
                            domain_list.append(record.id)
                    inr += 1
            view_id = self.env.ref('invoice_listing.sales_detailed_wizard_tree_view_id').id

        return {
            'name': _('Invoice Listing'),
            'view_mode': 'tree',
            'res_model': 'sales.report.wizard',
            'domain': [('id', 'in', domain_list)],
            'view_id': view_id,
            'type': 'ir.actions.act_window',
            'target': 'main'
        }
