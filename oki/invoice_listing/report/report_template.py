import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, float_repr, image_data_uri
from datetime import datetime, date
from dateutil.relativedelta import relativedelta


class ReportSales(models.AbstractModel):
    _name = 'report.invoice_listing.sales_statement_documents'
    _description = 'Sales statement Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        print(docids)
        print("data----------->>>>", data)
        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))
        total = []
        model = self.env.context.get('active_model')
        company_id = data['form'].get('company_id')
        report_type = data['form'].get('report_type')
        date_from = data['form'].get('date_from', time.strftime('%Y-%m-%d'))
        date_end = data['form'].get('date_to', time.strftime('%Y-%m-%d'))
        browsed_currency_id = data['form'].get('currency_id')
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
            [('invoice_date', '<=', date_end), ('invoice_date', '>=', date_from), ('move_type', '=', 'out_refund'),
             ('state', '=', 'posted')])
        less_return = sum(sale_return.mapped('amount_total'))
        if report_type == 'summary':
            invoice = self.env['account.move'].search(
                [('invoice_date', '<=', date_end), ('invoice_date', '>=', date_from), ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')])
            data = []
            g_total = sum(invoice.mapped('amount_untaxed'))
            amount_total = sum(invoice.mapped('amount_total'))
            less_discount = g_total - sum(invoice.mapped('amount_discount'))
            total_sale = amount_total + add_freight
            net_sale = total_sale - less_return
            for inv in invoice:
                cost = 0
                line_data = {}
                for line in inv.invoice_line_ids:
                    cost += line.cost * line.quantity
                margin = inv.amount_untaxed - cost - inv.amount_discount
                margin_per = (margin / inv.amount_untaxed) * 100 if inv.amount_untaxed != 0 else 0
                line_data = {'date': inv.invoice_date, 'inv_no': inv.name, 'code': inv.partner_id.cust_sequence,
                             'customer': inv.partner_id.name, 'discount': inv.amount_discount,
                             'amount': inv.amount_untaxed, 'cost': cost, 'profit': margin, 'profit_per': margin_per}
                data.append(line_data)
        else:
            invoice = self.env['account.move'].search(
                [('invoice_date', '<=', date_end), ('invoice_date', '>=', date_from), ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')], order='partner_id asc')
            data = []
            inv_line = []
            amount_total = sum(invoice.mapped('amount_total'))
            discount = sum(invoice.mapped('amount_discount'))
            less_discount = amount_total - discount
            credit_sale = 0
            add_freight = 0
            total_sale = amount_total + credit_sale + add_freight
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
                                lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                                qty_float = float(rs['quantity'].replace(',', '')) if 'quantity' in rs and rs[
                                    'quantity'] else 0.0
                                line_data = {
                                    'type': 'line',
                                    'date': inv_line[inr].move_id.invoice_date,
                                    'inv_no': inv_line[inr].move_id.name if inv_line[inr].move_id else False,
                                    'product': inv_line[inr].product_id.name,
                                    'cust': inv_line[inr].move_id.partner_id.name,
                                    'part_no': inv_line[inr].product_id.default_code,
                                    'name': inv_line[inr].product_id.name,
                                    'lot_name': rs.get('lot_name', ''),  # Using .get() to handle potential missing key
                                    'location': '',
                                    'qty': qty_float,
                                    'price': inv_line[inr].price_unit,
                                    'amount': qty_float * float(inv_line[inr].price_unit),
                                    'do': lot.picking_id.name,
                                    'po': lot.purchase_id.name,
                                    'boe': lot.picking_id.po_boe_no
                                }
                                data.append(line_data)

                                total += qty_float * float(inv_line[inr].price_unit)
                                g_total += qty_float * float(inv_line[inr].price_unit)
                        else:
                            line_data = {'type': 'line', 'date': inv_line[inr].move_id.invoice_date,
                                         'inv_no': inv_line[inr].move_id.name if inv_line[inr].move_id else False,
                                         'product': inv_line[inr].product_id.name,
                                         'cust': inv_line[inr].move_id.partner_id.name,
                                         'part_no': inv_line[inr].product_id.default_code,
                                         'name': inv_line[inr].product_id.name, 'lot_name': '',
                                         'location': '', 'qty': inv_line[inr].quantity,
                                         'price': inv_line[inr].price_unit,
                                         'amount': inv_line[inr].quantity * inv_line[inr].price_unit, 'do': '',
                                         'po': '', 'boe': ''}
                            data.append(line_data)
                            total += inv_line[inr].quantity * inv_line[inr].price_unit
                            g_total += inv_line[inr].quantity * inv_line[inr].price_unit
                    else:
                        print("else------------------>>>")
                        line_data = {'type': 'total', 'name': 'Customer Total', 'total': total}
                        data.append(line_data)
                        total = 0
                        partner = inv_line[inr].partner_id.id
                        inv_line[inr].move_id._get_invoiced_lot_values_by_product(inv_line[inr].product_id.id)
                        if len(res) > 0:
                            for rs in res:
                                lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                                qty_float = float(rs['quantity'].replace(',', '')) if 'quantity' in rs and rs[
                                    'quantity'] else 0.0
                                line_data = {'type': 'line', 'date': inv_line[inr].move_id.invoice_date,
                                             'inv_no': inv_line[inr].move_id.name if inv_line[inr].move_id else False,
                                             'product': inv_line[inr].product_id.name,
                                             'cust': inv_line[inr].move_id.partner_id.name,
                                             'part_no': inv_line[inr].product_id.default_code,
                                             'name': inv_line[inr].product_id.name, 'lot_name': rs['lot_name'],
                                             'location': '', 'qty': qty_float, 'price': inv_line[inr].price_unit,
                                             'amount': qty_float * float(inv_line[inr].price_unit),
                                             'do': lot.picking_id.name, 'po': lot.purchase_id.name,
                                             'boe': lot.picking_id.po_boe_no}
                                data.append(line_data)
                                total += qty_float * float(inv_line[inr].price_unit)
                                g_total += qty_float * float(inv_line[inr].price_unit)
                        else:
                            line_data = {'type': 'line', 'date': inv_line[inr].move_id.invoice_date,
                                         'inv_no': inv_line[inr].move_id.name if inv_line[inr].move_id else False,
                                         'product': inv_line[inr].product_id.name,
                                         'cust': inv_line[inr].move_id.partner_id.name,
                                         'part_no': inv_line[inr].product_id.default_code,
                                         'name': inv_line[inr].product_id.name, 'lot_name': '',
                                         'location': '', 'qty': inv_line[inr].quantity,
                                         'price': inv_line[inr].price_unit,
                                         'amount': inv_line[inr].quantity * inv_line[inr].price_unit, 'do': '',
                                         'po': '', 'boe': ''}
                            data.append(line_data)
                            total += inv_line[inr].quantity * inv_line[inr].price_unit
                            g_total += inv_line[inr].quantity * inv_line[inr].price_unit
                    inr += 1
                net_sale = total_sale - less_return
                line_data = {'type': 'total', 'name': 'Customer Total', 'total': total}
                data.append(line_data)
        currency_id = self.env['res.currency'].browse(browsed_currency_id[0])
        browsed_company = self.env['res.company'].browse(company_id[0])

        return {
            'doc_ids': self.ids,
            'data': data,
            'doc_model': model,
            'currency_id': currency_id,
            'company_id': browsed_company.name,
            'logo': image_data_uri(browsed_company.logo),
            'company_details': browsed_company.company_details,
            'from_date': date_from,
            'to_date': date_end,
            'r_type': report_type,
            'g_total': g_total,
            'amount_total': amount_total,
            'less_discount': float(less_discount),
            'credit_sale': credit_sale,
            'add_freight': add_freight,
            'total_sale': total_sale,
            'less_return': less_return,
            'net_sale': net_sale,
        }
