# -*- coding: utf-8 -*-
from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def update_product_details_in_so(self):
        for rec in self.env['sale.order'].search([]):
            if len(rec.order_line) > 0:
                rec.order_line[0].get_order_line_data()

    is_arrival_warning = fields.Boolean(default=False)

    product_name = fields.Char(string='Product', readonly=True, store=True)
    onhand_qty = fields.Char(string='On Hand Quantity', readonly=True, store=True)
    reserved_qty = fields.Char(string='Reserved Quantity', readonly=True, store=True)
    last_selling_price = fields.Monetary(currency_field='currency_id', string='Last Selling Price', readonly=True,
                                         store=True)
    estimated_time_arrival = fields.Date(store=True)
    ordered_qty = fields.Float(store=True)
    product_id = fields.Many2one('product.product', store=True)
    cost = fields.Float(store=True, string='Cost')
    fze_onhand_qty = fields.Float(string='OKI ME On hand', readonly=True, store=True)
    llc_onhand_qty = fields.Float(string='LLC On Hand Qty', readonly=True, store=True)
    third_party = fields.Float(string='RHS On Hand Qty', readonly=True, store=True)
    company_wise = fields.Selection([('llc', 'LLc'), ('fze', 'FZE')], string='Company Wise',
                                    related='company_id.company_wise')
    part_no = fields.Char(related='product_id.default_code')

    @api.onchange('sale_order_option_ids')
    def onchange_sale_order_option_ids(self):
        """ function onchange to show product details """
        ctx_lines = self.env.context.get('sale_order_option_ids')
        if ctx_lines:
            for ctx_line in ctx_lines:
                if ctx_line[2]:
                    if ctx_line[2].get("product_id"):
                        product = ctx_line[2].get("product_id")
                        product_id = self.env['product.product'].browse(product)
                        shipment_lines_product = self.env['shipment.advice.line'].search(
                            [('product_id', '=', product), ('company_id', '=', self.company_id.id),
                             ('shipment_id.state', 'in', ['open', 'boe'])])
                        arrival_date = []
                        maximum_arrival_date = 0000 - 00 - 00
                        for i in shipment_lines_product:
                            arrival_date.append(i.arrival_date_shipment)
                        if len(arrival_date) != 0:
                            maximum_arrival_date = max(arrival_date)
                        self.product_name = product_id.name
                        self.onhand_qty = product_id.qty_available
                        self.estimated_time_arrival = maximum_arrival_date if len(arrival_date) != 0 else 0000 - 00 - 00
                        self.ordered_qty = ctx_line[2].get("product_uom_qty")
                        self.product_id = product_id.id
                        self.cost = ctx_line[2].get("purchase_price")
                        self.last_selling_price = 0
                        orders = self.env['sale.order.line'].search(
                            [('company_id', '=', self.env.company.id), ('order_id.partner_id', '=', self.partner_id.id),
                             ('product_id', '=', product_id.id),
                             ('order_id.state', 'in', ('sale', 'approved', 'done'))], order="create_date desc", limit=1)
                        if orders:
                            self.last_selling_price = orders.price_unit
                        all_confrm_orders = self.env['sale.order.line'].search(
                            [('order_id.state', 'in', ('sale', 'approved', 'done')),
                             ('product_id', '=', product_id.id), ('ignored_remaining', '=', False)])
                        llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id
                        # confrm_orders = all_confrm_orders.filtered(lambda x: x.order_id.partner_id != llc_partner)
                        confrm_orders = all_confrm_orders
                        # print("confrm_orders-->",confrm_orders)
                        ordered_qty = sum(confrm_orders.mapped('product_uom_qty'))
                        dlv_qty = sum(confrm_orders.mapped('qty_delivered'))
                        self.reserved_qty = ordered_qty - dlv_qty
                        confrm_orders = self.env['purchase.order.line'].search(
                            [('company_id', '=', self.env.company.id), ('order_id.state', 'in', ('purchase', 'done')),
                             ('product_id', '=', product_id.id), ('ignored_remaining', '=', False)])
                        ordered_qty = sum(confrm_orders.mapped('product_qty'))
                        rcv_qty = sum(confrm_orders.mapped('qty_received'))
                        self.ordered_qty = ordered_qty - rcv_qty
                        if len(arrival_date) > 1:
                            for rec in self.order_line:
                                if rec.product_id.id == product_id.id:
                                    self.is_arrival_warning = True
                        else:
                            self.is_arrival_warning = False

                        # llc onhand
                        llc_qty = 0
                        llc = self.env['res.company'].search([('company_wise', '=', 'llc')])
                        llc_warehouse = self.env['stock.warehouse'].sudo().search([('company_id', '=', llc.id)])
                        for ware in llc_warehouse:
                            llc_qty += product_id.sudo().with_context(
                                location=ware.lot_stock_id.id).qty_available
                        self.llc_onhand_qty = llc_qty

                        # fze onhand
                        fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
                        fze_warehouse = self.env['stock.warehouse'].sudo().search(
                            [('is_third_party', '=', False), ('company_id', '=', fze.id)])
                        fze_qty = 0
                        thrd_qty = 0
                        for ware in fze_warehouse:
                            fze_locations = self.env['stock.location'].sudo().search(
                                [('is_third_party', '=', False), ('usage', '=', 'internal'),
                                 ('warehouse_id', '=', ware.id)])
                            for loc in fze_locations:
                                fze_qty += self.product_id.sudo().with_context(
                                    location=loc.id).qty_available
                            third_locations = self.env['stock.location'].sudo().search(
                                [('is_third_party', '=', True), ('usage', '=', 'internal'),
                                 ('warehouse_id', '=', ware.id)])
                            for loc in third_locations:
                                thrd_qty += self.product_id.sudo().with_context(
                                    location=loc.id).qty_available
                        self.fze_onhand_qty = fze_qty

                        # 3rd party onhand
                        # fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
                        # third_warehouse = self.env['stock.warehouse'].sudo().search(
                        #     [('is_third_party', '=', True), ('company_id', '=', fze.id)])
                        # thrd_qty = 0
                        # for ware in third_warehouse:
                        #     thrd_qty += product_id.sudo().with_context(
                        #         location=ware.lot_stock_id.id).qty_available
                        self.third_party = thrd_qty
                        self.onhand_qty = fze_qty + thrd_qty + llc_qty

                    for order in self:
                        for line in order.order_line:
                            line.change_products()

    @api.onchange('order_line')
    def _onchange_order_line(self):
        # we need to get this from te context because object might not be the same as screen values.
        # self.is_arrival_warning = False
        ctx_lines = self.env.context.get('order_line')
        if ctx_lines:
            for ctx_line in ctx_lines:
                if ctx_line[2]:
                    if ctx_line[2].get("product_id"):
                        product = ctx_line[2].get("product_id")
                        product_id = self.env['product.product'].browse(product)
                        shipment_lines_product = self.env['shipment.advice.line'].search(
                            [('product_id', '=', product), ('company_id', '=', self.company_id.id),
                             ('shipment_id.state', 'in', ['open', 'boe'])])

                        arrival_date = []
                        maximum_arrival_date = 0000 - 00 - 00
                        for i in shipment_lines_product:
                            arrival_date.append(i.arrival_date_shipment)
                        if len(arrival_date) != 0:
                            maximum_arrival_date = max(arrival_date)
                        self.product_name = product_id.name
                        self.onhand_qty = product_id.qty_available
                        self.estimated_time_arrival = maximum_arrival_date if len(arrival_date) != 0 else 0000 - 00 - 00
                        # self.ordered_qty = ctx_line[2].get("product_uom_qty")
                        if len(arrival_date) > 1:
                            for rec in self.order_line:
                                if rec.product_id.id == product_id.id:
                                    self.is_arrival_warning = True
                        else:
                            self.is_arrival_warning = False
                        self.product_id = product_id.id
                        self.cost = ctx_line[2].get("purchase_price")
                        self.last_selling_price = 0
                        orders = self.env['sale.order.line'].search(
                            [('order_id.partner_id', '=', self.partner_id.id),
                             ('product_id', '=', product_id.id),
                             ('order_id.state', 'in', ('sale', 'approved', 'done'))], order="create_date desc", limit=1)
                        company_currency = self.env.company.currency_id
                        if orders:
                            self.last_selling_price = orders.currency_id._convert(orders.price_unit, company_currency,
                                                                                  self.env.company,
                                                                                  fields.Date.today())
                        all_confrm_orders = self.env['sale.order.line'].search(
                            [('ignored_remaining', '=', False), ('order_id.state', 'in', ('sale', 'done', 'approved')),
                             ('product_id', '=', product_id.id)])
                        llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id
                        # confrm_orders = all_confrm_orders.filtered(lambda x: x.order_id.partner_id != llc_partner)
                        confrm_orders = all_confrm_orders
                        ordered_qty = sum(confrm_orders.mapped('product_uom_qty'))
                        dlv_qty = sum(confrm_orders.mapped('qty_delivered'))
                        self.reserved_qty = ordered_qty - dlv_qty

                        confrm_orders = self.env['purchase.order.line'].search(
                            [('ignored_remaining', '=', False), ('order_id.state', 'in', ('purchase', 'done')),
                             ('product_id', '=', product_id.id)])
                        ordered_qty = sum(confrm_orders.mapped('product_qty'))
                        rcv_qty = sum(confrm_orders.mapped('qty_received'))
                        self.ordered_qty = ordered_qty - rcv_qty

                        # llc onhand
                        llc_qty = 0
                        llc = self.env['res.company'].search([('company_wise', '=', 'llc')])
                        llc_warehouse = self.env['stock.warehouse'].sudo().search([('company_id', '=', llc.id)])
                        for ware in llc_warehouse:
                            llc_qty += product_id.sudo().with_context(
                                location=ware.lot_stock_id.id).qty_available
                        self.llc_onhand_qty = llc_qty

                        # fze onhand
                        fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
                        fze_warehouse = self.env['stock.warehouse'].sudo().search(
                            [('is_third_party', '=', False), ('company_id', '=', fze.id)])
                        fze_qty = 0
                        thrd_qty = 0
                        for ware in fze_warehouse:
                            fze_locations = self.env['stock.location'].sudo().search(
                                [('is_third_party', '=', False), ('usage', '=', 'internal'),
                                 ('warehouse_id', '=', ware.id)])
                            for loc in fze_locations:
                                fze_qty += self.product_id.sudo().with_context(
                                    location=loc.id).qty_available
                            third_locations = self.env['stock.location'].sudo().search(
                                [('is_third_party', '=', True), ('usage', '=', 'internal'),
                                 ('warehouse_id', '=', ware.id)])
                            for loc in third_locations:
                                thrd_qty += self.product_id.sudo().with_context(
                                    location=loc.id).qty_available
                        self.fze_onhand_qty = fze_qty

                        # 3rd party onhand
                        # fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
                        # third_warehouse = self.env['stock.warehouse'].sudo().search(
                        #     [('is_third_party', '=', True), ('company_id', '=', fze.id)])
                        # thrd_qty = 0
                        # for ware in third_warehouse:
                        #     thrd_qty += product_id.sudo().with_context(
                        #         location=ware.lot_stock_id.id).qty_available
                        self.third_party = thrd_qty
                        self.onhand_qty = fze_qty + thrd_qty + llc_qty

            for order in self:
                for line in order.order_line:
                    line.change_products()

    def view_product_details(self):
        if len(self.product_id) == 1:
            prd = self.env['product.product'].search(
                [('company_id', '=', self.env.company.id), ('id', '=', self.product_id.id)])
            act = prd.action_product_forecast_report()
            return act
        else:
            raise ValidationError('There is no active product')

    def view_grn(self):
        lot = self.env['stock.production.lot'].search(
            [('product_id', '=', self.product_id.id)])
        lot_vals = []
        move_line = lot.mapped('picking_id')
        count = 0
        for line in move_line:
            picking_lots = lot.filtered(lambda p: p.picking_id.id == line.id)
            available = sum(picking_lots.mapped('product_qty'))

            stock_move_line = line.move_ids_without_package.mapped('move_line_nosuggest_ids')
            done_qty = sum(stock_move_line.mapped('qty_done'))

            if picking_lots:
                lot_vals.append((0, 0, {'avl_qty': available,
                                        'cost': picking_lots[0].landed_cost,
                                        'rate': picking_lots[0].rate,
                                        'rec_qty': done_qty,
                                        'grn_ref': line.name,
                                        'date': line.date_done
                                        }))
                count += 1
        for lt in lot:
                if lt.kitting_id:
                    lot_vals.append((0, 0, {'avl_qty': lt.product_qty,
                                        'cost': lt.landed_cost,
                                        'rate': lt.rate,
                                        'rec_qty': lt.kitting_id.product_qty,
                                        'grn_ref': lt.kitting_id.name,
                                        'date':lt.kitting_id.date_planned_start
                                        }))
                elif lt.unkitting_id:
                    ukline = lt.unkitting_id.unbuild_line_ids.filtered(lambda l: l.product_id == self.product_id)
                    lot_vals.append((0, 0, {'avl_qty': lt.product_qty,
                                        'cost': lt.landed_cost,
                                        'rate': lt.rate,
                                        'rec_qty': ukline[0].product_qty if len(ukline) > 0 else 0,
                                        'grn_ref': lt.unkitting_id.name,
                                        'date':lt.unkitting_id.create_date

                    }))
        grn_id = self.env['kg.sale.order'].create({
            'product_id': self.product_id.id,
            'grn_history': lot_vals
        })
            # else:
            #     raise ValidationError('No Values')

        if lot:
            return {
                'name': 'GRN',
                'res_model': 'kg.sale.order',
                'view_mode': 'form',
                'target': 'new',
                'res_id': grn_id.id,
                'type': 'ir.actions.act_window',
            }
        else:
            raise ValidationError('No Values')

    def view_reserved_qty(self):
        for order in self:
            if order.order_line:
                product_id = order.order_line[0].product_id.id
                all_confrm_orders = self.env['sale.order.line'].search(
                    [('order_id.state', 'in', ('sale', 'approved', 'done')),
                     ('product_id', '=', self.product_id.id), ('ignored_remaining', '=', False)])
                llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id
                # confrm_orders = all_confrm_orders.filtered(lambda x: x.order_id.partner_id != llc_partner)
                confrm_orders = all_confrm_orders
                vals = []
                if confrm_orders:
                    for sale_order in confrm_orders:
                        ordered_qty = sale_order.product_uom_qty
                        dlvd_qty = sale_order.qty_delivered
                        reserved_qnty = ordered_qty - dlvd_qty
                        if reserved_qnty > 0:
                            vals.append((0, 0, {'customer_id': sale_order.order_id.partner_id.id,
                                                'sale_ref': sale_order.order_id.name,
                                                'qty': reserved_qnty,
                                                'date': sale_order.order_id.date_order,
                                                'customer_po_number': sale_order.order_id.client_order_ref,
                                                'unit_price': sale_order.price_unit,
                                                'qty_ordered': ordered_qty,
                                                'qty_dlvr': dlvd_qty,
                                                'total': reserved_qnty * sale_order.price_unit,
                                                }))
                        rsvd_qty = self.env['kg.reserved.qty'].create({
                            'product_id': self.product_id.id,
                            'reserved_qty': vals
                        })

                else:
                    raise ValidationError('No Values')

        return {
            'name': 'Reserved Quantity',
            'res_model': 'kg.reserved.qty',
            'view_mode': 'form',
            'target': 'new',
            'res_id': rsvd_qty.id,
            'type': 'ir.actions.act_window',
        }

    def view_cost_qty(self):
        for order in self:
            return {
                'name': _('Cost Details'),
                'view_type': 'tree',
                'view_mode': 'list',
                'view_id': self.env.ref('orderline_product_info.boe_reference_tree').id,
                'res_model': 'stock.production.lot',
                'context': {'create': False},
                'domain': [('product_id', '=', self.product_id.id)],
                'type': 'ir.actions.act_window',
                'target': 'new',
            }

    def view_ordered_qty(self):
        for order in self:
            if order.order_line:
                git_orders = self.env['shipment.advice.line'].search(
                    [('shipment_id.state', 'in', ['open', 'boe']),
                     ('product_id', '=', self.product_id.id), ('company_id', '=', self.company_id.id)])
                git_vals = []
                if git_orders:
                    for git in git_orders:
                        open_qty = git.open_packaging_qty
                        rcv_qty = git.received_packaging_qty
                        orderd_qty = open_qty - rcv_qty
                        if orderd_qty > 0:
                            if not git.purchase_line_id.ignored_remaining:
                                git_vals.append((0, 0, {'po_ref': git.purchase_id.name,
                                                        'vendor_id': git.vendor_id.id,
                                                        'order_qty': orderd_qty,
                                                        'open_qty': git.open_packaging_qty,
                                                        'ship_qty': git.shipped_packaging_qty,
                                                        'recv_qty': git.received_packaging_qty,
                                                        'cost': git.purchase_line_id.price_unit,
                                                        'date': git.arrival_date_shipment if git.state != 'done' else False,
                                                        }))
                confrm_po_orders = self.env['purchase.order.line'].search(
                    [('order_id.state', 'in', ('purchase', 'done')),
                     ('product_id', '=', self.product_id.id), ('ignored_remaining', '=', False)])
                print("confrm_po_orders--->", confrm_po_orders)
                for line in confrm_po_orders:
                    git = self.env['shipment.advice.line'].search(
                        [('purchase_line_id', '=', line.id), ('shipment_id.state', '!=', 'cancel')])
                    print("git----->>", git)
                    if len(git) == 0:
                        if line.product_qty - line.qty_received > 0:
                            git_vals.append((0, 0, {'po_ref': line.order_id.name,
                                                    'vendor_id': line.partner_id.id,
                                                    'order_qty': line.product_qty,
                                                    'open_qty': line.product_qty - line.qty_received,
                                                    'ship_qty': 0,
                                                    'recv_qty': line.qty_received,
                                                    'cost': line.price_unit,
                                                    'date': False,
                                                    }))
                qty_ordered = self.env['kg.ordered.qty'].create({
                    'product_id': self.product_id.id,
                    'ordered_qty': git_vals
                })

        return {
            'name': 'Ordered Quantity',
            'res_model': 'kg.ordered.qty',
            'view_mode': 'form',
            'target': 'new',
            'res_id': qty_ordered.id,
            'type': 'ir.actions.act_window',
        }


class SaleOrderLineDetails(models.Model):
    _inherit = 'sale.order.line'

    product_changed = fields.Boolean(default=False)

    # def write(self, vals):
    #     active_id = self.env['sale.order.line'].browse(self.id)
    #     if active_id.order_id.state == 'sale':
    #         if not vals.get('est_ship_date'):
    #             raise ValidationError("You do not have the option to edit/create a confirmed Sales Order")
    #     return super(SaleOrderLineDetails, self).write(vals)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for line in self:
            line.product_changed = True

    def change_products(self):
        for line in self:
            line.product_changed = False
            # do necessary update actions within this line
        return

    def get_order_line_data(self):
        for rec in self:
            order_line = self.env['sale.order.line'].browse(self.id)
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
            # rec.order_id.onhand_qty = product_id.qty_available
            rec.order_id.estimated_time_arrival = maximum_arrival_date if len(arrival_date) != 0 else 0000 - 00 - 00
            rec.order_id.ordered_qty = order_line.product_uom_qty
            rec.order_id.product_id = product_id.id
            rec.order_id.cost = order_line.purchase_price

            # orders = self.env['sale.order'].search(
            #     [('partner_id', '=', rec.order_id.partner_id.id), ('state', 'in', ('sale','approved', 'done')),
            #     ])
            # order_id = orders.order_line
            # prev_product_line = order_id.filtered(lambda line: line.product_id.id == product_id.id)
            # if prev_product_line:
            #     rec.order_id.last_selling_price = prev_product_line[0].price_unit
            self.order_id.last_selling_price = 0
            orders = self.env['sale.order.line'].search(
                [('ignored_remaining', '=', False), ('order_id.partner_id', '=', self.order_id.partner_id.id),
                 ('product_id', '=', product_id.id),
                 ('order_id.state', 'in', ('sale', 'done', 'approved')), ('ignored_remaining', '=', False)],
                order="create_date desc", limit=1)
            company_currency = self.env.company.currency_id
            if orders:
                self.order_id.last_selling_price = orders.currency_id._convert(orders.price_unit, company_currency,
                                                                               self.env.company,
                                                                               fields.Date.today())
            all_confrm_orders = self.env['sale.order.line'].search(
                [('order_id.state', 'in', ('sale', 'done', 'approved')),
                 ('product_id', '=', product_id.id), ('ignored_remaining', '=', False)])
            llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id
            # confirm_orders = all_confrm_orders.filtered(lambda x: x.order_id.partner_id != llc_partner)
            confirm_orders = all_confrm_orders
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
                 ('product_id', '=', product_id.id), ('ignored_remaining', '=', False)])
            ordered_qty = sum(confrm_po_orders.mapped('product_qty'))
            rcv_qty = sum(confrm_po_orders.mapped('qty_received'))
            rec.order_id.ordered_qty = ordered_qty - rcv_qty
            # rec.order_id.ordered_qty = git_qty - rcv_qty

            # llc onhand
            llc = self.env['res.company'].search([('company_wise', '=', 'llc')])
            llc_warehouse = self.env['stock.warehouse'].sudo().search([('company_id', '=', llc.id)])
            llc_qty = 0
            for ware in llc_warehouse:
                llc_qty += product_id.sudo().with_context(
                    location=ware.lot_stock_id.id).qty_available
            self.order_id.llc_onhand_qty = llc_qty
            # self.order_id.llc_onhand_qty = product_id.sudo().with_context(location=llc_warehouse.lot_stock_id.id).qty_available

            # fze onhand
            fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
            fze_warehouse = self.env['stock.warehouse'].sudo().search(
                [('is_third_party', '=', False), ('company_id', '=', fze.id)])
            fze_qty = 0
            thrd_qty = 0
            for ware in fze_warehouse:
                fze_locations = self.env['stock.location'].sudo().search(
                    [('is_third_party', '=', False), ('usage', '=', 'internal'), ('warehouse_id', '=', ware.id)])
                for loc in fze_locations:
                    fze_qty += self.product_id.sudo().with_context(
                        location=loc.id).qty_available
                third_locations = self.env['stock.location'].sudo().search(
                    [('is_third_party', '=', True), ('usage', '=', 'internal'), ('warehouse_id', '=', ware.id)])
                for loc in third_locations:
                    thrd_qty += self.product_id.sudo().with_context(
                        location=loc.id).qty_available
                # raise ValidationError(
                #     _('ware: %s , warehouse : %s, product:%s', ware.lot_stock_id.id,ware.name,product_id))
            self.order_id.fze_onhand_qty = fze_qty
            # raise ValidationError(
            #     _('fze_qty: %s', fze_qty))
            # 3rd party onhand
            # fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
            # third_warehouse = self.env['stock.warehouse'].sudo().search(
            #     [('is_third_party', '=', True), ('company_id', '=', fze.id)])
            # thrd_qty = 0
            # for ware in third_warehouse:
            #     thrd_qty += product_id.sudo().with_context(
            #         location=ware.lot_stock_id.id).qty_available
            self.order_id.third_party = thrd_qty
            if len(arrival_date) > 1:
                for rec in self:
                    if rec.product_id.id == product_id.id:
                        rec.order_id.is_arrival_warning = True
            else:
                rec.order_id.is_arrival_warning = False

            rec.order_id.onhand_qty = fze_qty + thrd_qty + llc_qty
            # if product_id.company_id.company_wise == 'llc':
            #     rec.order_id.llc_onhand_qty = product_id.qty_available
            # if product_id.company_id.company_wise == 'fze':
            #     rec.order_id.fze_onhand_qty = product_id.qty_available
            #
            # stock_quant_id = self.env['stock.quant'].search([('product_id', '=', product_id.id)])
            # for qty in stock_quant_id:
            #     if qty.location_id:
            #         if qty.location_id.warehouse_id:
            #             if qty.location_id.warehouse_id.name == 'Third Party Warehouse(RHS)':
            #                 rec.order_id.third_party = qty.quantity
            #             else:
            #                 rec.order_id.third_party = False
            rec.change_products()

        # Last selling price and grv

        for orderline in self:
            self.order_id.product_id = orderline.product_id
            self.order_id.grv_line_ids = False
            self.order_id.lsp_line_ids = False
        lot = self.env['stock.production.lot'].search(
            [('company_id', '=', self.env.company.id), ('product_id', '=', self.order_id.product_id.id),('product_qty','>',0)])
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
        for lt in lot:
            if lt.kitting_id:
                lot_vals.append((0, 0, {
                    'date': lt.kitting_id.date_planned_start,
                    'grv': lt.kitting_id.name,
                    'landed_cost': lt.landed_cost,
                    'balance_qty': lt.product_qty,
                }))
            elif lt.unkitting_id:
                lot_vals.append((0, 0, {
                    'date': lt.unkitting_id.create_date,
                    'grv': lt.unkitting_id.name,
                    'landed_cost': lt.landed_cost,
                    'balance_qty': lt.product_qty,
                }))
        if lot_vals:
            self.order_id.grv_line_ids = lot_vals
        cr = self._cr
        # if self.product_id:
        #     cr.execute("""
        #               SELECT
        #                   am.name AS invoice_no,
        #                   aml.quantity AS invoice_qty,
        #                   am.invoice_date AS invoice_date,
        #                   aml.price_unit AS invoice_amount
        #               FROM
        #                   account_move am
        #                   JOIN account_move_line aml ON am.id = aml.move_id
        #               WHERE
        #                   aml.product_id = %s
        #                   AND am.move_type = 'out_invoice'
        #                   AND aml.exclude_from_invoice_tab = False
        #               ORDER BY
        #                   am.invoice_date DESC
        #                       """, (self.product_id.id,))
        #     details = cr.dictfetchall()
        #     details_lis = []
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
                self.order_id.lsp_line_ids = details_lis

    # def get_order_line_data(self):
    #     if str(self.id).isdecimal():
    #         order_line = self.env['sale.order.line'].browse(self.id)
    #         sale_order = order_line.order_id
    #         product = order_line.product_id
    #
    #         shipment_lines_product = self.env['shipment.advice.line'].search(
    #             [('product_id', '=', product.id), ('shipment_id.state', '=', 'open'),
    #              ('is_goods_in_transit_open', '=', True)])
    #         if shipment_lines_product:
    #             arrival_date = []
    #             for i in shipment_lines_product:
    #                 arrival_date.append(i.arrival_date_shipment)
    #             maximum_arrival_date = max(arrival_date)
    #
    #             sale_order.write({
    #                 'product_name': order_line.name,
    #                 'onhand_qty': product.qty_available,
    #                 'reserved_qty': product.qty_available - product.virtual_available,
    #                 'estimated_time_arrival': maximum_arrival_date,
    #                 'ordered_qty': order_line.product_uom_qty,
    #             })
    #             orders = self.env['sale.order'].search(
    #                 [('partner_id', '=', sale_order.partner_id.id), ('state', 'in', ('sale','approved', 'done')),
    #                  ('date_order', '<', sale_order.date_order)])
    #             order_lines = orders.order_line
    #             prev_product_line = order_lines.filtered(lambda line: line.product_id.id == product.id)
    #             if prev_product_line:
    #                 sale_order.last_selling_price = prev_product_line[0].price_unit
    #             return True
    #         else:
    #             sale_order.write({
    #                 'product_name': order_line.name,
    #                 'onhand_qty': product.qty_available,
    #                 'reserved_qty': product.qty_available - product.virtual_available,
    #                 'estimated_time_arrival': 0000 - 00 - 00,
    #                 'ordered_qty': order_line.product_uom_qty,
    #             })
    #             orders = self.env['sale.order'].search(
    #                 [('partner_id', '=', sale_order.partner_id.id), ('state', 'in', ('sale','approved', 'done')),
    #                  ('date_order', '<', sale_order.date_order)])
    #             order_lines = orders.order_line
    #             prev_product_line = order_lines.filtered(lambda line: line.product_id.id == product.id)
    #             if prev_product_line:
    #                 sale_order.last_selling_price = prev_product_line[0].price_unit
    #     else:
    #         return False


class kg_oki_product_product(models.Model):
    _inherit = 'product.product'

    def action_product_forecast_report(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("stock.stock_replenishment_product_product_action")
        action['target'] = 'new'
        return action


class ReplenishmentReportInh(models.AbstractModel):
    _inherit = 'report.stock.report_product_product_replenishment'
    _description = "Stock Replenishment Report"

    @api.model
    def _get_report_values(self, docids, data=None):
        if self.env.context.get('active_model') == 'sale.order':
            active_id = data.get('active_id')
            sale_id = self.env['sale.order'].browse(self.env.context.get('active_id'))
            if len(sale_id) > 0:
                return {
                    'data': data,
                    'doc_ids': [sale_id.product_id.id],
                    'doc_model': 'product.product',
                    'docs': self._get_report_data(product_variant_ids=[sale_id.product_id.id]),
                    'precision': self.env['decimal.precision'].precision_get('Product Unit of Measure'),
                }
        else:
            return {
                'data': data,
                'doc_ids': docids,
                'doc_model': 'product.product',
                'docs': self._get_report_data(product_variant_ids=docids),
                'precision': self.env['decimal.precision'].precision_get('Product Unit of Measure'),
            }
