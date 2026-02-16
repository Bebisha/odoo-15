# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class SaleOrderOptionDetails(models.Model):
    _inherit = 'sale.order.option'

    product_changed = fields.Boolean(default=False)

    @api.onchange('product_id')
    def _onchange_sale_order_option_ids_product_id(self):
        """ function onchange to true boolean field """
        for line in self:
            line.product_changed = True

    def change_sale_order_option_ids_products(self):
        """ function change_products to false a boolean field """
        for line in self:
            line.product_changed = False
        return

    def get_optional_product_data(self):
        """ function get_optional_product_data to fetch product details """
        for rec in self:
            order_line = self.env['sale.order.option'].browse(self.id)
            product_id = order_line.product_id
            shipment_lines_product = self.env['shipment.advice.line'].search(
                [('product_id', '=', product_id.id), ('shipment_id.state', 'in', ['open', 'boe']),
                 ('company_id', '=', rec.order_id.company_id.id)])
            arrival_date = []
            maximum_arrival_date = 0000 - 00 - 00
            for i in shipment_lines_product:
                arrival_date.append(i.arrival_date_shipment)
            if len(arrival_date) != 0:
                maximum_arrival_date = max(arrival_date)
            rec.order_id.product_name = product_id.name
            rec.order_id.estimated_time_arrival = maximum_arrival_date if len(arrival_date) != 0 else 0000 - 00 - 00
            for sale_order_line in order_line.order_id.order_line:
                rec.order_id.ordered_qty = sale_order_line.product_uom_qty
                rec.order_id.cost = sale_order_line.purchase_price
            rec.order_id.product_id = product_id.id
            self.order_id.last_selling_price = 0
            orders = self.env['sale.order.line'].search(
                [('company_id', '=', self.env.company.id), ('order_id.partner_id', '=', self.order_id.partner_id.id),
                 ('product_id', '=', product_id.id),
                 ('order_id.state', 'in', ('sale','approved', 'done'))], order="create_date desc", limit=1)
            if orders:
                self.order_id.last_selling_price = orders.price_unit
            all_confrm_orders = self.env['sale.order.line'].sudo().search(
                [('order_id.state', 'in', ('sale','approved', 'done')),
                 ('product_id', '=', product_id.id)])
            llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id
            confirm_orders = all_confrm_orders.filtered(lambda x: x.order_id.partner_id != llc_partner)
            ordered_qty = sum(confirm_orders.mapped('product_uom_qty'))
            dlv_qty = sum(confirm_orders.mapped('qty_delivered'))
            rec.order_id.reserved_qty = ordered_qty - dlv_qty
            git_orders = self.env['shipment.advice.line'].sudo().search(
                [('shipment_id.state', 'not in', ('done', 'cancel')),
                 ('product_id', '=', product_id.id), ('company_id', '=', rec.order_id.company_id.id)])
            ship_name = git_orders.mapped('shipment_id.name')
            git_qty = sum(git_orders.mapped('open_packaging_qty'))
            rcv_qty = sum(git_orders.mapped('received_packaging_qty'))
            confrm_po_orders = self.env['purchase.order.line'].search(
                [('order_id.state', 'in', ('purchase', 'done')),
                 ('product_id', '=', product_id.id)])
            ordered_qty = sum(confrm_po_orders.mapped('product_qty'))
            rcv_qty = sum(confrm_po_orders.mapped('qty_received'))
            rec.order_id.ordered_qty = ordered_qty - rcv_qty

            # llc onhand
            llc = self.env['res.company'].search([('company_wise', '=', 'llc')])
            llc_warehouse = self.env['stock.warehouse'].sudo().search([('company_id', '=', llc.id)])
            llc_qty = 0
            for ware in llc_warehouse:
                llc_qty += product_id.sudo().with_context(
                    location=ware.lot_stock_id.id).qty_available
            self.order_id.llc_onhand_qty = llc_qty

            # fze onhand
            fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
            fze_warehouse = self.env['stock.warehouse'].sudo().search(
                [('is_third_party', '=', False), ('company_id', '=', fze.id)])
            fze_qty = 0
            for ware in fze_warehouse:
                locations = self.env['stock.location'].sudo().search(
                    [('usage', '=', 'internal'), ('warehouse_id', '=', ware.id)])
                for loc in locations:
                    fze_qty += self.product_id.sudo().with_context(
                        location=loc.id).qty_available
            self.order_id.fze_onhand_qty = fze_qty

            # 3rd party onhand
            fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
            third_warehouse = self.env['stock.warehouse'].sudo().search(
                [('is_third_party', '=', True), ('company_id', '=', fze.id)])
            thrd_qty = 0
            for ware in third_warehouse:
                thrd_qty += product_id.sudo().with_context(
                    location=ware.lot_stock_id.id).qty_available
            self.order_id.third_party = thrd_qty
            rec.order_id.onhand_qty = fze_qty + thrd_qty + llc_qty
            rec.change_sale_order_option_ids_products()

        # Last selling price and grv
        for orderline in self:
            self.order_id.product_id = orderline.product_id
            self.order_id.grv_option_ids = False
            self.order_id.lsp_option_ids = False
        lot = self.env['stock.production.lot'].search(
            [('company_id', '=', self.env.company.id), ('product_id', '=', self.order_id.product_id.id)])
        lot_vals = []
        move_line = lot.mapped('picking_id')
        # count = 0
        for line in move_line:
            picking_lot = lot.filtered(lambda p: p.picking_id.id == line.id)
            if picking_lot:
                for picking_lots in picking_lot:
                    if picking_lots.product_qty > 0:
                        lot_vals.append((0, 0, {
                            'date': picking_lots.picking_id.scheduled_date,
                            'grv': picking_lots.picking_id.name,
                            'landed_cost': picking_lots.landed_cost,
                            'balance_qty': picking_lots.product_qty,
                        }))
                # count += 1
        if lot_vals:
            self.order_id.grv_option_ids = lot_vals
        cr = self._cr
        if self.product_id:
            query = """
                       SELECT
                          am.name AS invoice_no,
                          aml.quantity AS invoice_qty,
                          am.invoice_date AS invoice_date,
                          aml.price_unit AS invoice_amount
                       FROM
                          account_move am
                          JOIN account_move_line aml ON am.id = aml.move_id
                       WHERE
                          aml.product_id = %s
                          AND am.move_type = 'out_invoice'
                          AND aml.exclude_from_invoice_tab = False
                   """
            params = (tuple(self.product_id.ids),)
            if self.order_id.partner_id:
                query += "AND am.partner_id = %s"
                params += (self.order_id.partner_id.id,)
            query += " ORDER BY am.invoice_date DESC"
            cr.execute(query, params)
            details = cr.dictfetchall()
            details_lis = []
            if details:
                for i in details:
                    details_lis.append((0, 0, {'invoice_no': i['invoice_no'],
                                               'date': i['invoice_date'],
                                               'unit_price': i['invoice_amount'],
                                               'qty': i['invoice_qty'],
                                               }))
            if details:
                self.order_id.lsp_option_ids = details_lis
