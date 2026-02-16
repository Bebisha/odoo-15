import time
from odoo.tools import float_is_zero
from datetime import date, datetime, timedelta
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


class SalesWizard(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'supplier.brand.wizard'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    stock_no = fields.Char(string='Stock No')
    brand_name = fields.Char(string='Brand Name')
    supplier = fields.Char(string='Supplier')
    amount = fields.Float(string='Amount')
    landed_amount = fields.Float(string='Landed Amount')
    value_a = fields.Float(string='Value A')
    value_b = fields.Float(string='Value B')
    inv_on_hand = fields.Float(string='Inventory On Hand')
    months = fields.Float(string='Months')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    as_on = fields.Date(default=date.today())
    duration = fields.Selection([('3_month', 'Last 3 Month'), ('6_month', 'Last 6 Month'), ('9_month', 'Last 9 Month'),
                                 ('12_month', 'Last 12 Month')], default='3_month')
    open_orders = fields.Float()
    months_of_inv = fields.Float()
    up_down = fields.Float()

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
        report_name = 'Supplier Brand Report'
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
        duration = ""
        div = 0
        if self.duration == '3_month':
            start_date = self.as_on - relativedelta(months=3)
            duration = "3 Month"
            div = 3
        elif self.duration == '6_month':
            start_date = self.as_on - relativedelta(months=6)
            duration = "6 Month"
            div = 6
        elif self.duration == '9_month':
            start_date = self.as_on - relativedelta(months=9)
            duration = "9 Month"
            div = 9
        else:
            start_date = self.as_on - relativedelta(months=12)
            duration = "12 Month"
            div = 12
         # = workbook.add_format({'bold': True})
        bold = workbook.add_format({
            'border': 1,  # Add border to all sides
            'bold': True,
            'valign': 'vcenter',
            'text_wrap': True
        })
        light = workbook.add_format({
            'border': 1,  # Add border to all sides
            'valign': 'vcenter',
            'text_wrap': True
        })
        bold1 = workbook.add_format({
            'border': 1,  # Add border to all sides
            'bold': True,
            'valign': 'vcenter',
            'text_wrap': True,
            'align':'center',
        })
        bg_color = workbook.add_format({
            'border': 1,  # Add border to all sides
            'bold': True,
            'valign': 'vcenter',
            'text_wrap': True,
            'align': 'center',
            'bg_color': '#fb7493',
        })
        bg_color_float_format = workbook.add_format({
            'num_format': '0.00',  # Format for two decimal places
            'align': 'right',
            'bg_color': '#fb7493',
            'border': 1,
        })
        float_format = workbook.add_format({
            'num_format': '0.00',  # Format for two decimal places
            'align': 'right',
            'border': 1,
        })


        cs_grp_gs = workbook.add_format({'border': 1, 'color': 'red', 'align': 'center', 'bold': True,'font_size': 16})
        date_format = workbook.add_format({
            'num_format': 'dd-mm-yyyy',  # Format the date as YYYY-MM-DD
            'bold':True,
        })
        text_bold = workbook.add_format({'border': 1, 'bg_color': '#ddd4f3', 'align': 'left', 'bold': True})
        reorder_sheet = workbook.add_worksheet("SUPPLIER BRAND PERFORMANCE")
        reorder_sheet.set_column('A:A', 10)
        reorder_sheet.set_column('B:B', 25)
        reorder_sheet.set_column('C:C', 25)
        reorder_sheet.set_column('D:D', 15)
        reorder_sheet.set_column('E:E', 15)
        reorder_sheet.set_column('F:F', 15)
        reorder_sheet.set_column('G:G', 15)
        reorder_sheet.set_column('H:H', 15)
        reorder_sheet.set_column('I:I', 15)
        # reorder_sheet.set_column('J:J', 15)
        row = 0
        # reorder_sheet.write()
        reorder_sheet.merge_range('B1:F1', 'SUPPLIER BRAND PERFORMANCE', cs_grp_gs)
        # reorder_sheet.write(row, 2, 'SUPPLIER BRAND PERFORMANCE', cs_grp_gs)
        row += 1
        reorder_sheet.merge_range('A2:C2',  self.company_id.name, bold)
        reorder_sheet.write(row, 1, '', bold)
        reorder_sheet.write(row, 2, '', bold)
        reorder_sheet.merge_range('D2:E2', 'INVENTORY AS OF ' + str(self.as_on), date_format)
        reorder_sheet.write(row, 4, '', bold)
        reorder_sheet.write(row, 5, '', bold)
        reorder_sheet.write(row, 6, '', bold)
        # reorder_sheet.merge_range('H2:H3', 'Greater than 3 months', bg_color)
        # reorder_sheet.write(row, 8, 'OPEN ORDERS VALUE(AED)', bold)
        # reorder_sheet.write(row, 9, 'MONTHS OF INTRY', bold)
        # reorder_sheet.write(row, 10, '1-20 REPORT', bold)
        # reorder_sheet.write(row, 11, 'UP / DOWN', bold)
        # reorder_sheet.write(row, 12, 'Sale Order Value', bold)
        # row += 1
        # reorder_sheet.write(row, 0, '', bold)
        # reorder_sheet.write(row, 1, '', bold)
        # reorder_sheet.write(row, 2, '', bold)
        #
        # reorder_sheet.write(row, 5, '', bold)
        # reorder_sheet.write(row, 6, '', bold)
        # reorder_sheet.write(row, 7, '', bold)

        row += 1
        reorder_sheet.merge_range('A3:C3',  'Stock List as on:' + str(self.as_on), date_format)
        reorder_sheet.write(row, 1, '', bold)
        reorder_sheet.write(row, 2, '', bold)
        reorder_sheet.write(row, 5, '', bold)
        # reorder_sheet.write(row, 6, 'MONTLY SALES', bold)
        # reorder_sheet.write(row, 7, 'months', bold)
        # reorder_sheet.write(row, 8, '', bold)
        # reorder_sheet.write(row, 9, '', bold)
        # reorder_sheet.write(row, 10, '0', bold)
        # reorder_sheet.write(row, 11, '0', bold)
        # reorder_sheet.write(row, 12, '', bold)

        row += 1
        reorder_sheet.write(row, 0, 'Stock No', bold)
        reorder_sheet.write(row, 1, 'Brand Name', bold)
        reorder_sheet.write(row, 2, 'Supplier Name', bold)
        reorder_sheet.write(row, 3, 'Amount', bold)
        reorder_sheet.write(row, 4, 'Landed Amount', bold)
        # reorder_sheet.write(row, 5, 'Sales Value', bold)
        reorder_sheet.merge_range('F2:F4', "Last " + duration + ' Sales', bold1)
        reorder_sheet.merge_range('G2:G4', 'Monthly Sales', bold)
        # reorder_sheet.write(row, 7, 'Inventory on hand', bg_color)
        reorder_sheet.merge_range('H2:H4', 'Open Orders Values(AED)', bold)
        reorder_sheet.merge_range('I2:I4', 'Months Of Inventory', bold)
        # reorder_sheet.write(row, 8, '', bold)
        # reorder_sheet.write(row, 9, '', bold)
        # reorder_sheet.write(row, 10, '', bold)
        # reorder_sheet.write(row, 11, '', bold)
        # reorder_sheet.write(row, 12, '', bold)
        # reorder_sheet.write(row, 13, '', bold)

        # GETTING DATA
        brand = self.env['product.manufacturer'].search([])
        company_currency = self.env.company.currency_id

        amount_tot = 0
        landed_tot = 0
        land_tot = 0
        row +=1
        for br in brand:
            po_line = self.env['purchase.order.line'].search(
                [('product_id.brand_id', '=', br.id), ('order_id.state', 'not in', ['draft', 'cancel']),

                 ],
                order='partner_id asc')
            if len(po_line) > 0:

                partner = po_line[0].order_id.partner_id.id
                inr = 0
                amount = 0
                landed_cost = 0
                open_orders = 0
                open_orders1 = 0
                while (inr < len(po_line)):
                    # if po_line[inr].order_id.partner_id.id == partner:
                    #     amount += po_line[inr].qty_received * po_line[inr].price_unit
                    print("po_line--->", po_line[inr].name)
                    if po_line[inr].order_id.partner_id.id == partner:
                        open_order = po_line[inr].search(
                            [('id','=',po_line[inr].id),('partner_id', '=', partner), ('product_id.brand_id', '=', br.id),
                             ('order_id.state', 'not in', ['draft', 'cancel']),
                             ('order_id.date_order', '>=', start_date), ('order_id.date_order', '<=', self.as_on)], )
                        open_po = open_order.filtered(
                            lambda x: x.product_qty > x.qty_received and x.ignored_remaining == False)
                        for po in open_po:
                            open_orders += (po.product_qty - po.qty_received) * po.currency_id._convert(po.price_unit,
                                                                                                        company_currency,
                                                                                                        self.env.company,
                                                                                                        fields.Date.today())
                        amount += po_line[inr].qty_received * po_line[inr].currency_id._convert(po_line[inr].price_unit,
                                                                                                company_currency,
                                                                                                self.env.company,
                                                                                                fields.Date.today())
                        picking = po_line[inr].order_id.picking_ids.ids
                        valuations = self.env['stock.valuation.adjustment.lines'].search(
                            [('product_id', '=', po_line[inr].product_id.id),
                             ('cost_id.picking_ids', 'in', picking),
                             ('cost_id.state', '=', 'done')])
                        for valuation in valuations:
                            landed_cost += sum(valuation.mapped('additional_landed_cost'))
                            land_tot += sum(valuation.mapped('additional_landed_cost'))
                        land_tot += amount
                    else:
                        so_line = self.env['sale.order.line'].search(
                            [('product_id.brand_id', '=', br.id), ('order_id.date_order', '<=', self.as_on),
                             ('order_id.date_order', '>', start_date), ('order_id.state', 'not in', ['draft','cancel'])])
                        s_value = 0
                        for so in so_line:
                            s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency,
                                                                                  self.env.company,
                                                                                  fields.Date.today())
                        prd = self.env['product.product'].search([('brand_id', '=', br.id)])
                        qty_available = sum(prd.mapped('qty_available'))
                        montly_sale = s_value / div
                        amt = amount + landed_cost
                        months = 0
                        if montly_sale != 0:
                            months = amt / montly_sale
                        partner = po_line[inr].order_id.partner_id.id
                        inv_onhand = s_value / (amount + landed_cost) if (amount + landed_cost) > 0 else 0
                        reorder_sheet.write(row, 0, '', light)
                        reorder_sheet.write(row, 1, br.name, light)
                        reorder_sheet.write(row, 2, po_line[inr - 1].order_id.partner_id.name, light)
                        reorder_sheet.write(row, 3, amount, float_format)
                        amount_tot += amount
                        landed_tot += (amount+landed_cost)
                        reorder_sheet.write(row, 4, amount+landed_cost, float_format)
                        reorder_sheet.write(row, 5, s_value, float_format)
                        reorder_sheet.write(row, 6, float(s_value / div), float_format)
                        # reorder_sheet.write(row, 7, inv_onhand, bg_color_float_format)
                        reorder_sheet.write(row, 7, open_orders, float_format)
                        reorder_sheet.write(row, 8, (amount+landed_cost)/float(s_value / div) if float(s_value / div) > 0 else 0, float_format)
                        # reorder_sheet.write(row, 10, float(months), bold)
                        row += 1
                        # record = self.env['supplier.brand.wizard'].create(
                        #     {'brand_name': br.name, 'supplier': po_line[inr - 1].order_id.partner_id.name,
                        #      'amount': amount, 'landed_amount': amount + landed_cost,
                        #      'value_a': s_value, 'value_b': " %.2f" % float(s_value / div),
                        #      'inv_on_hand': inv_onhand, 'open_orders': open_orders,
                        #      'months_of_inv': float(s_value / div) if float(s_value / div) > 0 else 0,
                        #      'months': " %.2f" % float(months),
                        #      })
                        amount = 0
                        open_orders = 0
                        open_orders1 = 0
                        landed_cost = 0
                        # domian_list.append(record.id)
                    inr += 1

                so_line = self.env['sale.order.line'].search(
                    [('product_id.brand_id', '=', br.id), ('order_id.date_order', '<=', self.as_on),
                     ('order_id.date_order', '>', start_date), ('order_id.state',  'not in', ['draft','cancel'])])
                s_value = 0
                for so in so_line:
                    s_value += so.qty_delivered * so.price_unit

                prd = self.env['product.product'].search([('brand_id', '=', br.id)])
                qty_available = 0
                qty_available = sum(prd.mapped('qty_available'))
                montly_sale = s_value / div
                amt = amount + landed_cost
                months = 0

                if montly_sale != 0:
                    months = amt / montly_sale
                inv_onhand = s_value / (amount + landed_cost) if amount + landed_cost > 0 else 0
                reorder_sheet.write(row, 0, '', light)
                reorder_sheet.write(row, 1, br.name, light)
                reorder_sheet.write(row, 2, po_line[inr - 1].order_id.partner_id.name, light)
                reorder_sheet.write(row, 3, amount, float_format)
                reorder_sheet.write(row, 4, amount+landed_cost, float_format)
                amount_tot += amount
                landed_tot += (amount+landed_cost)
                reorder_sheet.write(row, 5, s_value, float_format)
                reorder_sheet.write(row, 6, float(s_value / div), float_format)
                # reorder_sheet.write(row, 7, inv_onhand, bg_color_float_format)
                reorder_sheet.write(row, 7, open_orders, float_format)
                reorder_sheet.write(row, 8, (amount+landed_cost) / float(s_value / div) if float(s_value / div) > 0 else 0, float_format)
                # reorder_sheet.write(row, 10, float(months), bold)
                row += 1

                reorder_sheet.write(2, 3, amount_tot, float_format)
                reorder_sheet.write(2, 4, landed_tot, float_format)
                # record = self.env['supplier.brand.wizard'].create(
                #     {'brand_name': br.name, 'supplier': po_line[inr - 1].order_id.partner_id.name,
                #      'amount': amount, 'landed_amount': amount + landed_cost,
                #      'value_a': s_value, 'value_b': " %.2f" % float(s_value / div),
                #      'inv_on_hand': inv_onhand, 'open_orders': open_orders,
                #      'months_of_inv': open_orders / float(s_value / div) if float(s_value / div) > 0 else 0,
                #      'months': " %.2f" % float(months),
                #      })

    def print_view_report(self):
        duration = ""
        div = 0
        if self.duration == '3_month':
            start_date = self.as_on - relativedelta(months=3)
            duration = "3 Month"
            div = 3
        elif self.duration == '6_month':
            start_date = self.as_on - relativedelta(months=6)
            duration = "6 Month"
            div = 6
        elif self.duration == '9_month':
            start_date = self.as_on - relativedelta(months=9)
            duration = "9 Month"
            div = 9
        else:
            start_date = self.as_on - relativedelta(months=12)
            duration = "12 Month"
            div = 12
            # GETTING DATA
        brand = self.env['product.manufacturer'].search([])
        company_currency = self.env.company.currency_id
        amount_tot = 0
        land_tot = 0
        domian_list = []
        for br in brand:
            po_line = self.env['purchase.order.line'].search(
                [('product_id.brand_id', '=', br.id),('order_id.state', 'not in', ['draft', 'cancel'])
                 ],
                order='partner_id asc')
            if len(po_line) > 0:

                partner = po_line[0].order_id.partner_id.id
                inr = 0
                amount = 0
                landed_cost = 0
                open_orders = 0
                while (inr < len(po_line)):
                    # if po_line[inr].order_id.partner_id.id == partner:
                    #     amount += po_line[inr].qty_received * po_line[inr].price_unit
                    if po_line[inr].order_id.partner_id.id == partner:
                        open_order = po_line[inr].search(
                            [('id', '=', po_line[inr].id), ('partner_id', '=', partner),
                             ('product_id.brand_id', '=', br.id),
                             ('order_id.state', 'not in', ['draft', 'cancel']),
                             ('order_id.date_order', '>=', start_date), ('order_id.date_order', '<=', self.as_on)], )
                        open_po = open_order.filtered(lambda x: x.product_qty > x.qty_received and x.ignored_remaining == False)
                        for po in open_po:
                            open_orders +=  (po.product_qty- po.qty_received )* po.currency_id._convert(po.price_unit, company_currency, self.env.company,
                                                                        fields.Date.today())
                        amount += po_line[inr].qty_received * po_line[inr].currency_id._convert(po_line[inr].price_unit, company_currency, self.env.company,
                                                                        fields.Date.today())
                        picking = po_line[inr].order_id.picking_ids.ids
                        valuations = self.env['stock.valuation.adjustment.lines'].search(
                            [('product_id', '=', po_line[inr].product_id.id),
                             ('cost_id.picking_ids', 'in', picking),
                             ('cost_id.state', '=', 'done')])
                        for valuation in valuations:
                            landed_cost += sum(valuation.mapped('additional_landed_cost'))
                            land_tot += sum(valuation.mapped('additional_landed_cost'))
                    else:
                        so_line = self.env['sale.order.line'].search(
                            [('product_id.brand_id', '=', br.id), ('order_id.date_order', '<=', self.as_on),
                             ('order_id.date_order', '>', start_date), ('order_id.state','not in', ['draft','cancel'])])
                        s_value = 0
                        for so in so_line:
                            s_value += so.qty_delivered * so.currency_id._convert(so.price_unit, company_currency, self.env.company,
                                                                        fields.Date.today())
                        prd = self.env['product.product'].search([('brand_id', '=', br.id)])
                        qty_available = sum(prd.mapped('qty_available'))
                        montly_sale = s_value / div
                        amt = amount + landed_cost
                        months = 0
                        if montly_sale != 0:
                            months = amt / montly_sale
                        partner = po_line[inr].order_id.partner_id.id
                        inv_onhand = s_value / (amount + landed_cost) if (amount + landed_cost) > 0 else 0
                        record = self.env['supplier.brand.wizard'].create(
                            {'brand_name': br.name, 'supplier': po_line[inr - 1].order_id.partner_id.name,
                             'amount': amount, 'landed_amount': amount+landed_cost,
                             'value_a': s_value, 'value_b': " %.2f" % float(s_value/div),
                     'inv_on_hand': inv_onhand,'open_orders':open_orders,'months_of_inv':  " %.2f" % float((amount+landed_cost)/(s_value/div)) if (s_value/div) else 0,'months': " %.2f" % float(months),
                             })
                        amount = 0
                        open_orders = 0
                        landed_cost = 0
                        domian_list.append(record.id)
                    inr += 1

                so_line = self.env['sale.order.line'].search(
                    [('product_id.brand_id', '=', br.id), ('order_id.date_order', '<=', self.as_on),
                     ('order_id.date_order', '>', start_date), ('order_id.state', 'not in', ['draft','cancel'])])
                s_value = 0
                for so in so_line:
                    s_value += so.qty_delivered * so.price_unit

                prd = self.env['product.product'].search([('brand_id', '=', br.id)])
                qty_available = 0
                qty_available = sum(prd.mapped('qty_available'))
                montly_sale = s_value / div
                amt = amount + landed_cost
                months = 0
                if montly_sale != 0:
                    months = amt / montly_sale
                inv_onhand = s_value / (amount + landed_cost) if amount + landed_cost > 0 else 0
                record = self.env['supplier.brand.wizard'].create(
                    {'brand_name': br.name, 'supplier': po_line[inr - 1].order_id.partner_id.name,
                     'amount': amount, 'landed_amount':  amount+landed_cost,
                     'value_a': s_value, 'value_b': " %.2f" % float(s_value/div),
                     'inv_on_hand': inv_onhand, 'open_orders': open_orders,
                     'months_of_inv':  " %.2f" % float((amount+landed_cost)/(s_value/div)) if (s_value/div) else 0,
                     'months': " %.2f" % float(months)
                     })
                domian_list.append(record.id)
        return {
            'name': _('Supplier Brand Performance Report'),
            'view_type': 'form',
            'view_mode': 'tree',
            'domain': [('id', 'in', domian_list)],
            'res_model': 'supplier.brand.wizard',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }
