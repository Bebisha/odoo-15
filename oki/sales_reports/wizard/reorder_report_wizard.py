import time

from xlwt.ExcelMagic import ptgInt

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


class SalesWizard(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'reorder.report.wizard'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date(default=fields.Date.to_string(date.today()))
    # product_category = fields.Many2one('product.category')
    supplier_id = fields.Many2one('res.partner')
    brand_id = fields.Many2many('product.manufacturer')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)

    # @api.onchange('supplier_id')
    # def get_brand(self):
    #     """ onchange, brand field domain """
    #     domain = []
    #     res = {}
    #     if self.supplier_id or self.product_category:
    #         if self.product_category:
    #             domain.append(('product_id.categ_id', '=', self.product_category.id))
    #         if self.supplier_id:
    #             domain.append(('partner_id', '=', self.supplier_id.id))
    #         p_line = self.env['purchase.order.line'].search(domain)
    #         brand_lt = []
    #         for line in p_line:
    #             if line.product_id.brand_id not in brand_lt:
    #                 brand_lt.append(line.product_id.brand_id.id)
    #         res['domain'] = {'brand_id': [('id', 'in', brand_lt)]}
    #     return (res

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
            res['domain'] = {'brand_id': [('id', 'in', brand_lt)]}
        return res

    def print_xlsx(self):
        """ action to print reorder xl report """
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
        report_name = 'Re-order Report'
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
        """ XL reorder report """
        bold = workbook.add_format({'bold': True})
        cs_grp_gs = workbook.add_format({'border': 1, 'color': 'red', 'align': 'center'})
        text_bold = workbook.add_format({'border': 1, 'bg_color': '#ddd4f3', 'align': 'left', 'bold': True})
        reorder_sheet = workbook.add_worksheet("RE-ORDER REPORT")
        row = 0
        reorder_sheet.write(row, 0, self.company_id.name, bold)
        row += 1
        reorder_sheet.write(row, 0, 'Re ordering Status as on:' + str(self.date_to), bold)
        row += 1
        reorder_sheet.write(row, 4, 'RE-ORDER REPORT', cs_grp_gs)
        row += 1
        reorder_sheet.write(row, 0, 'Part No ', text_bold)
        reorder_sheet.write(row, 1, 'Item Description', text_bold)
        reorder_sheet.write(row, 2, 'Lot', text_bold)
        reorder_sheet.write(row, 3, 'Sales Qty ', text_bold)
        reorder_sheet.write(row, 4, 'TT Sales Amount ', text_bold)
        reorder_sheet.write(row, 5, 'TT Cost ', text_bold)
        reorder_sheet.write(row, 6, 'Profit', text_bold)
        reorder_sheet.write(row, 7, 'Pft %', text_bold)
        reorder_sheet.write(row, 8, 'Current Stock', text_bold)
        reorder_sheet.write(row, 9, 'Reserved Stock', text_bold)
        reorder_sheet.write(row, 10, 'On Order Stock ', text_bold)
        # reorder_sheet.write(row, 11, 'Eta or GIT', text_bold)
        reorder_sheet.write(row, 11, 'Actual Stock', text_bold)
        reorder_sheet.write(row, 12, 'Monthly Sales', text_bold)
        reorder_sheet.write(row, 13, 'Months of Inventory', text_bold)
        reorder_sheet.write(row, 14, 'Reserved(VALUE IN AED)', text_bold)
        reorder_sheet.write(row, 15, 'On Order(VALUE IN AED)', text_bold)
        reorder_sheet.write(row, 17, 'ETA', text_bold)
        # reorder_sheet.write(row, 17, 'Current Inventory(VALUE IN AED)', text_bold)
        company_currency = self.env.company.currency_id
        sup_domain = []
        if self.supplier_id:
            sup_domain = [self.supplier_id.id]
        else:
            sup_domain = self.env['res.partner'].search([]).ids
        purchase_order_line = self.env['purchase.order.line'].search(
            [('order_id.state', 'in', ['purchase', 'done']), ('order_id.date_order', '<=', self.date_to),
             ('order_id.date_order', '>=', self.date_from),
             # ('product_id.categ_id', '=', self.product_category.id),
             ('product_id.brand_id', 'in', self.brand_id.ids), ('order_id.partner_id', 'in', sup_domain),
             ('ignored_remaining', '=', False)])
        total_cost = 0
        on_ordered_value = 0
        date_value = ""
        product_ids = purchase_order_line.mapped('product_id')
        row += 1
        for product in product_ids:
            sorted_purchase = purchase_order_line.filtered(lambda rec: rec.product_id.id == product.id)
            for purchase in sorted_purchase:
                gits = self.env['shipment.advice.line'].search(
                    [('product_id', '=', purchase.product_id.id), ('purchase_id', '=', purchase.order_id.id),
                     ('shipment_id.state', 'in', ['open', 'done'])])
                for git in gits:
                    expected_date = git.shipment_id.expected_date
                    if expected_date:
                        date_value = expected_date.strftime("%d-%m-%y")
                    else:
                        reorder_sheet.write(row, 17, "", bold)
                on_ordered_value += (
                                            purchase.product_qty - purchase.qty_received) * purchase.order_id.currency_id._convert(
                    purchase.price_unit, company_currency,
                    self.env.company,
                    fields.Date.today())
                if purchase.order_id.currency_id != company_currency:
                    purchase_cost = purchase.qty_received * purchase.price_unit
                    total_cost += purchase.order_id.currency_id._convert(purchase_cost, company_currency,
                                                                         self.env.company,
                                                                         fields.Date.today())
                else:
                    total_cost += purchase.qty_received * purchase.price_unit
            purchase_ordered_qty = sum(sorted_purchase.mapped('product_qty'))
            purchase_rcv_qty = sum(sorted_purchase.mapped('qty_received'))
            purchase_reserverd_qty = purchase_ordered_qty - purchase_rcv_qty
            new_from = self.date_from - relativedelta(months=12)
            sale_order_line = self.env['sale.order.line'].search(
                [('order_id.state', 'in', ['sale', 'done', 'approved']), ('order_id.date_order', '<=', self.date_to),
                 ('order_id.date_order', '>=', new_from), ('product_id', '=', product.id),
                 ('company_id', '=', self.company_id.id)])
            sale_reserverd = 0
            sale_reserverd_value = 0
            sale_qty = 0
            sale_amt = 0
            prv_amt = 0
            total_cost = 0
            for sale in sale_order_line:
                move = self.env['stock.move'].search([('sale_line_id','=',sale.id)])
                print(move)
                # print(err)
                if sale.order_id.date_order <= self.date_to and (
                        sale.order_id.date_order) >= self.date_from:
                    sale_reserverd += sale.product_uom_qty - sale.qty_delivered
                    sale_reserverd_value += (
                                                    sale.product_uom_qty - sale.qty_delivered) * sale.order_id.currency_id._convert(
                        sale.price_unit, company_currency, self.env.company,
                        fields.Date.today())
                    sale_qty += sale.qty_delivered
                    if sale.order_id.currency_id != company_currency:
                        sale_amount = sale.qty_delivered * sale.price_unit
                        sale_amt += sale.order_id.currency_id._convert(sale_amount, company_currency, self.env.company,
                                                                       fields.Date.today())
                    else:
                        sale_amt += sale.qty_delivered * sale.price_unit
                elif sale.order_id.date_order <= self.date_from and (
                        sale.order_id.date_order) >= new_from:
                    if sale.order_id.currency_id != company_currency:
                        amount = sale.qty_delivered * sale.price_unit
                        prv_amt += sale.order_id.currency_id._convert(amount, company_currency, self.env.company,
                                                                      fields.Date.today())
                    else:
                        prv_amt += sale.qty_delivered * sale.price_unit
            reorder_sheet.write(row, 0, product.default_code, bold)
            reorder_sheet.write(row, 1, product.name, bold)
            # reorder_sheet.write(row, 2, lt.name, bold)
            reorder_sheet.write(row, 3, sale_qty, bold)
            reorder_sheet.write(row, 4, sale_amt, bold)
            reorder_sheet.write(row, 5, total_cost, bold)
            reorder_sheet.write(row, 6, sale_amt - total_cost, bold)
            reorder_sheet.write(row, 7, ((sale_amt - (
                total_cost)) / sale_amt) * 100 if sale_amt > 0 else 0)
            reorder_sheet.write(row, 8, product.qty_available, bold)
            reorder_sheet.write(row, 9, sale_reserverd, bold)
            reorder_sheet.write(row, 10, purchase_reserverd_qty, bold)
            # reorder_sheet.write(row, 11, 0, bold)
            reorder_sheet.write(row, 11,
                                (
                                        product.qty_available + purchase_reserverd_qty - sale_reserverd))
            reorder_sheet.write(row, 12, prv_amt, bold)
            reorder_sheet.write(row, 13, (
                                                 product.qty_available + purchase_reserverd_qty - sale_reserverd) / prv_amt if prv_amt != 0 else 0)
            reorder_sheet.write(row, 14, sale_reserverd_value, bold)
            reorder_sheet.write(row, 15, on_ordered_value, bold)
            reorder_sheet.write(row, 17, date_value, bold)
            row += 1

    def calculate_months(self,start_date, end_date):
        # Ensure the dates are in datetime format
        start_date = datetime.strptime(str(start_date), "%Y-%m-%d")
        end_date = datetime.strptime(str(end_date), "%Y-%m-%d")

        # Calculate the difference in years and months
        year_diff = end_date.year - start_date.year
        month_diff = end_date.month - start_date.month

        # If the month difference is negative, adjust the year difference
        if month_diff < 0:
            year_diff -= 1
            month_diff += 12

        # Total months = (year difference in months) + the month difference
        total_months = year_diff * 12 + month_diff

        return total_months

    def create_view(self):
        """ view button to show the reorder report """
        data_list = []
        company_currency = self.env.company.currency_id
        sup_domain = []
        if self.supplier_id:
            sup_domain = [self.supplier_id.id]
        else:
            sup_domain = self.env['res.partner'].search([]).ids
        if not self.brand_id:
            domain = []
            if self.supplier_id:
                domain.append(('partner_id', '=', self.supplier_id.id))
                p_line = self.env['purchase.order.line'].search(domain)
                brand_lt = []
                for line in p_line:
                    if line.product_id.brand_id not in brand_lt:
                        brand_lt.append(line.product_id.brand_id.id)
                self.brand_id = brand_lt
            else:
                self.brand_id = self.env['product.manufacturer'].search([]).ids
        purchase_order_line = self.env['purchase.order.line'].search(
            [('order_id.state', 'in', ['purchase', 'done']), ('order_id.date_order', '<=', self.date_to),
             ('order_id.date_order', '>=', self.date_from),
             # ('product_id.categ_id', '=', self.product_category.id),
             ('product_id.brand_id', 'in', self.brand_id.ids), ('order_id.partner_id', 'in', sup_domain),
             ('ignored_remaining', '=', False)])
        total_cost = 0

        on_ordered_value = 0
        # product_ids = purchase_order_line.mapped('product_id')
        product_ids = self.env['product.product'].search([('brand_id', 'in', self.brand_id.ids)])
        for product in product_ids:
            expected_date = False
            on_ordered_value = 0
            total_cost = 0
            sorted_purchase = purchase_order_line.filtered(lambda rec: rec.product_id.id == product.id)
            gits = self.env['shipment.advice.line'].search(
                [('product_id', '=', product.id),
                 ('shipment_id.state', 'in', ['open'])])
            git_qty = sum(gits.mapped('shipped_packaging_qty'))
            for git in gits:
                expected_date = git.shipment_id.arrival_date
            for purchase in sorted_purchase:
                on_ordered_value += (
                                            purchase.product_qty - purchase.qty_received) * purchase.order_id.currency_id._convert(
                    purchase.price_unit, company_currency,
                    self.env.company,
                    fields.Date.today())
                # if purchase.order_id.currency_id != company_currency:
                #     purchase_cost = purchase.qty_received * purchase.price_unit
                #     total_cost += purchase.order_id.currency_id._convert(purchase_cost, company_currency,
                #                                                          self.env.company,
                #                                                          fields.Date.today())
                # else:
                #     total_cost += purchase.qty_received * purchase.price_unit
            purchase_ordered_qty = sum(sorted_purchase.mapped('product_qty'))
            purchase_rcv_qty = sum(sorted_purchase.mapped('qty_received'))
            purchase_reserverd_qty = purchase_ordered_qty - purchase_rcv_qty
            new_from = self.date_from - relativedelta(months=12)
            sale_order_line = self.env['sale.order.line'].search(
                [('order_id.state', 'in', ['sale', 'done', 'approved']), ('order_id.date_order', '<=', self.date_to),
                 ('order_id.date_order', '>=', self.date_from), ('product_id', '=', product.id),
                 ('company_id', '=', self.company_id.id),('ignored_remaining', '=', False)])
            sale_reserverd = 0
            sale_reserverd_value = 0
            sale_qty = 0
            sale_amt = 0
            prv_amt = 0
            total_cost = 0
            for sale in sale_order_line:
                move = self.env['stock.move'].search([('sale_line_id', '=', sale.id),('state','=','done')])
                for line in move.move_line_ids:
                    total_cost += line.qty_done * line.lot_id.landed_cost
                if sale.order_id.date_order <= self.date_to and (
                        sale.order_id.date_order) >= self.date_from:

                    sale_reserverd += sale.product_uom_qty - sale.qty_delivered
                    sale_reserverd_value += (
                                                    sale.product_uom_qty - sale.qty_delivered) * sale.order_id.currency_id._convert(
                        sale.price_unit, company_currency, self.env.company,
                        fields.Date.today())
                    sale_qty += sale.qty_delivered
                    if sale.order_id.currency_id != company_currency:
                        sale_amount = sale.qty_delivered * sale.price_unit
                        sale_amt += sale.order_id.currency_id._convert(sale_amount, company_currency, self.env.company,
                                                                       fields.Date.today())
                    else:
                        sale_amt += sale.qty_delivered * sale.price_unit
                # elif sale.order_id.date_order <= self.date_from and (
                #         sale.order_id.date_order) >= new_from:
                #     if sale.order_id.currency_id != company_currency:
                #         amount = sale.qty_delivered * sale.price_unit
                #         prv_amt += sale.order_id.currency_id._convert(amount, company_currency, self.env.company,
                #                                                       fields.Date.today())
                #     else:
                #         prv_amt += sale.qty_delivered * sale.price_unit
            months = self.calculate_months(self.date_from,self.date_to)
            months = months + 1
            if months > 12:
                months = months - 1
            # print("months--->",months)
            monthly_sale = sale_qty/(months) if months != 0 else 0
            unit_sale_amt = sale_amt/sale_qty if sale_qty else 0
            unit_cost = total_cost/sale_qty if sale_qty else 0
            data_list.append((0, 0, {
                'default_code': product.default_code,
                'product_id': product.id,
                'sale_qty': sale_qty,
                'tot_sale_amount':sale_amt ,
                'git':git_qty,
                'total_cost': total_cost,
                'profit': sale_amt - total_cost,
                'profit_per': ((unit_sale_amt/unit_cost-1) *100) if unit_cost != 0 else 0,
                'cur_stock': product.qty_available,
                'reverse_stock': sale_reserverd,
                'on_ordered': purchase_reserverd_qty,
                'actual_stk': (
                        product.qty_available + purchase_reserverd_qty - sale_reserverd),
                'monthly_sale':monthly_sale,
                'month_inv': (
                        product.qty_available + purchase_reserverd_qty - sale_reserverd)/monthly_sale if monthly_sale != 0 else 0,
                'current_invntory_value':product.qty_available * unit_cost,
                'reserved_prdct_value': sale_reserverd_value,
                'onordered_prdct_value': on_ordered_value,
                'expected_time_arrival': expected_date,
            }))
        reorder = self.env['reorder.data'].create({
            'supplier_id': self.supplier_id.id if self.supplier_id else False,
            'data_line_ids': data_list,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'reorder.data',
            'views': [[self.env.ref('sales_reports.reorder_form').id, 'form']],
            'res_id': reorder.id,
            'target': 'main',
        }
