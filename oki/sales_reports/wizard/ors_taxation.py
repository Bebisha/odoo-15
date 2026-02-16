from odoo import models, fields, _
from odoo import tools
from datetime import date


class ORSTaxationWizard(models.TransientModel):
    _name = "ors.taxation.wizard"

    date_from = fields.Date()
    date_to = fields.Date(default=lambda self: date.today())

    def get_ors_report(self):
        result_data = []
        count = []
        uae_id = self.env.ref('base.ae').id
        sales = self.env['sale.order'].search([('partner_id.country_id', '!=', uae_id),('date_order', '<=', self.date_to), ('date_order', '>=', self.date_from)])
        sale_names = sales.mapped('name')
        lots = self.env['stock.production.lot'].search([
            ('sale_order_ids.name', 'in', sale_names),
            ('vendor_id.is_ors', '=', True)
        ])
        product = list(set(lots.mapped('product_id')))
        for prod in product:
            qty = 0
            sale_count = 0
            product_lot = lots.filtered(lambda x: x.product_id == prod)
            lot_count = len(product_lot)
            lot_cost = sum(product_lot.mapped('landed_cost'))
            avg_cost = lot_cost / lot_count if lot_count != 0 else 0
            sale_rate = 0
            for lot in product_lot:
                stock_lines = self.env['stock.move.line'].search(
                    [('state', '=', 'done'), ('picking_id.picking_type_code', '=', 'outgoing'),
                     ('lot_id', '=', lot.id)])
                for line in stock_lines:
                    if line.picking_id.sale_id and  line.picking_id.invoice_id.state=='posted':
                        sale_count += 1
                        sale_line = line.picking_id.sale_id.order_line.filtered(lambda x: x.product_id == prod)
                        if len(sale_line) > 0:
                            sale_rate += sale_line[0].currency_id._convert(sale_line[0].price_unit,
                                                                           self.env.company.currency_id,
                                                                           self.env.company, fields.Date.today())
                            qty += line.qty_done
            avg_sale = sale_rate / sale_count if sale_count != 0 else 0
            data = {
                'part_no': prod.default_code,
                'product_id': prod.id,
                'description': prod.name,
                'qty': qty,
                'cost_amount': avg_cost * qty,
                'sales_amount': avg_sale * qty,
                'count': 1
            }
            record = self.env['ors.taxation.report'].create(data)
            result_data.append(record.id)
        return {
                'name': _('ORS Taxation Report'),
                'view_mode': 'tree',
                'domain': [('id', 'in', result_data),('qty','>',0)],
                'res_model': 'ors.taxation.report',
                'type': 'ir.actions.act_window',
                'target': 'main',
            }


class ORSTaxation(models.TransientModel):
    _name = "ors.taxation.report"

    part_no = fields.Char(string="Part Number")
    product_id = fields.Many2one('product.product', string="Product")
    description = fields.Text(string="Description")
    qty = fields.Float(string="Quantity")
    cost_amount = fields.Float(string="Cost Amount")
    sales_amount = fields.Float(string="Sales Amount")
    count = fields.Integer('count', readonly=1)

    def load_ors_taxation_report(self):
        result_data = []
        count = []
        uae_id = self.env.ref('base.ae').id
        sales = self.env['sale.order'].search([('partner_id.country_id', '!=', uae_id)])
        sale_names = sales.mapped('name')

        lots = self.env['stock.production.lot'].search([
            ('sale_order_ids.name', 'in', sale_names),
            ('vendor_id.is_ors', '=', True)
        ])
        product = list(set(lots.mapped('product_id')))
        for prod in product:
            qty = 0
            sale_count = 0
            product_lot = lots.filtered(lambda x: x.product_id == prod)
            lot_count = len(product_lot)
            lot_cost = sum(product_lot.mapped('landed_cost'))
            avg_cost = lot_cost / lot_count if lot_count != 0 else 0
            sale_rate = 0
            for lot in product_lot:
                stock_lines = self.env['stock.move.line'].search([('state','=','done'),('picking_id.picking_type_code', '=', 'outgoing'),('lot_id','=',lot.id)])
                for line in  stock_lines:
                    print("state-->",line.picking_id.invoice_id.state)
                    if line.picking_id.sale_id and  line.picking_id.invoice_id.state=='posted':
                        sale_count += 1
                        sale_line = line.picking_id.sale_id.order_line.filtered(lambda x: x.product_id == prod)
                        if len(sale_line) > 0:
                            sale_rate += sale_line[0].currency_id._convert(sale_line[0].price_unit, self.env.company.currency_id,
                                        self.env.company, fields.Date.today())
                            qty += line.qty_done
            avg_sale = sale_rate / sale_count if sale_count != 0 else 0
            data = {
                'part_no': prod.default_code,
                'product_id': prod.id,
                'description': prod.name,
                'qty': qty,
                'cost_amount': avg_cost * qty,
                'sales_amount': avg_sale * qty,
                'count': 1
            }
            record = self.env['ors.taxation.report'].create(data)
            result_data.append(record.id)




        # product_accumulation = {}
        # processed_sale_ids = set()
        # for lot in lots:
        #     if lot.delivery_ids:
        #         for picking in lot.delivery_ids:
        #             if picking.sale_id and picking.sale_id.id not in processed_sale_ids:
        #                 processed_sale_ids.add(picking.sale_id.id)
        #                 for order_line in picking.sale_id.order_line:
        #                     qty = order_line.qty_delivered
        #                     sales_amount = order_line.price_unit
        #                     cost_amount = lot.landed_cost
        #                     print("lot-------->>",lot.name)
        #                     if order_line.product_id.id in product_accumulation:
        #                         product_accumulation[order_line.product_id.id]['qty'] += qty
        #                         product_accumulation[order_line.product_id.id]['cost_amount'] += cost_amount
        #                         product_accumulation[order_line.product_id.id]['sales_amount'] += sales_amount
        #                         product_accumulation[order_line.product_id.id]['count'] += 1
        #                     else:
        #                         product_accumulation[order_line.product_id.id] = {
        #                             'part_no': order_line.product_id.default_code,
        #                             'product_id': order_line.product_id.id,
        #                             'description': order_line.product_id.name,
        #                             'qty': qty,
        #                             'cost_amount': cost_amount,
        #                             'sales_amount': sales_amount,
        #                             'count': 1
        #                         }
        # print("acc--->",product_accumulation)
        # for product_id, data in product_accumulation.items():
        #     avg_cost = data['cost_amount'] / data['count'] if data['count'] > 0 else 0
        #     qty_av = avg_cost * data['qty']
        #     data['cost_amount'] = qty_av
        #     avg_sale = data['sales_amount'] / data['count'] if data['count'] > 0 else 0
        #     qty_av = avg_sale * data['qty']
        #     data['sales_amount'] = qty_av
        #     record = self.env['ors.taxation.report'].create(data)
        #     result_data.append(record.id)

        return {
            'name': _('ORS Taxation Report'),
            'view_mode': 'tree',
            'domain': [('id', 'in', result_data),('qty','>',0)],
            'res_model': 'ors.taxation.report',
            'type': 'ir.actions.act_window',
            'target': 'main',
        }
