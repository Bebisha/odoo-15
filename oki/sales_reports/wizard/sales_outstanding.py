from odoo import models, fields, _
from odoo import tools
from datetime import date


class SupplierRebate(models.TransientModel):
    _name = "sales.outstanding"
    so_date = fields.Date()
    so_order_no = fields.Many2one('sale.order')
    po_order_no = fields.Many2one('purchase.order')
    po_date = fields.Datetime(related='po_order_no.date_order', string="Po Date")
    client_order_ref = fields.Char(string='Customer Reference')
    partner_id = fields.Many2one('res.partner')
    part_no = fields.Char()
    product_id = fields.Char()
    qty_ordered = fields.Float()
    qty_delved = fields.Float()
    balance = fields.Float()
    price = fields.Float()
    amount = fields.Float()
    stock_bal = fields.Float()
    on_orderd = fields.Float()
    reserved_qty = fields.Float()
    to_orderd = fields.Float()
    shp_date = fields.Date()
    # sub_customer = fields.Many2many('res.partner')
    customer_id = fields.Char(string="Sub Customer")
    brand_id = fields.Char(string='Brand')
    country_origin = fields.Many2one('res.country')
    company_id = fields.Many2one('res.company', string='Company', related='so_order_no.company_id')

    def load_sales_outstanding(self):
        sale_line = self.env['sale.order.line'].search(
            [('order_id.state', 'in', ['sale', 'done', 'approved']), ('company_id', '=', self.env.company.id)])
        domian_list = []
        for line in sale_line:
            sale_id = self.env['sale.order.line'].search(
                [('order_id.state', 'in', ['sale', 'done', 'approved']), ('product_id', '=', line.product_id.id),
                 ('company_id', '=', self.env.company.id)])
            ordrd_qty = sum(sale_id.mapped('product_uom_qty'))
            del_qty = sum(sale_id.mapped('qty_delivered'))
            reserved_qnty = ordrd_qty - del_qty

            purchase_id = self.env['purchase.order.line'].search(
                [('product_id', '=', line.product_id.id), ('order_id.state', 'in', ['purchase', 'done']),
                 ('company_id', '=', self.env.company.id)])
            qty = sum(purchase_id.mapped('product_qty'))
            rec_qty = sum(purchase_id.mapped('qty_received'))
            on_ordrd = qty - rec_qty
            to_ordrd = line.product_id.qty_available + on_ordrd - reserved_qnty

            balance_qty = line.product_uom_qty - line.qty_delivered
            if balance_qty > 0:
                record = self.env['sales.outstanding'].create(
                    {'so_date': line.order_id.date_order, 'so_order_no': line.order_id.id,
                     'po_order_no': line.order_id.po_ref.id, 'client_order_ref': line.order_id.client_order_ref,
                     'partner_id': line.order_id.partner_id.id, 'part_no': line.product_id.default_code,
                     'product_id': line.product_id.product_tmpl_id.name, 'qty_ordered': line.product_uom_qty,
                     'qty_delved': line.qty_delivered,
                     'balance': line.product_uom_qty - line.qty_delivered, 'price': line.price_unit,
                     'amount': line.price_unit * line.product_uom_qty, 'stock_bal': line.product_id.qty_available,
                     'on_orderd': on_ordrd, 'reserved_qty': reserved_qnty, 'to_orderd': to_ordrd,
                     'shp_date': line.est_ship_date, 'customer_id': line.llc_cust_id.name,
                     'brand_id': line.product_id.brand_id.name, 'country_origin': line.product_id.country_of_origin.id,
                     })
                domian_list.append(record.id)
        return {
            'name': _('Outstanding Report'),
            'view_type': 'form',
            'view_mode': 'tree',
            'domain': [('id', 'in', domian_list)],
            'context': {'search_default_so_order': 1},
            # 'pivot_view_id': [self.env.ref('sales_reports.view_rebate_pivot').id],
            # 'view_id': self.env.ref('sales_reports.view_rebate_tree').id,
            'res_model': 'sales.outstanding',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }


class SupplierRebate(models.TransientModel):
    _name = "sales.outstanding.summary"

    part_no = fields.Char()
    product_id = fields.Many2one('product.product')
    reserved = fields.Char()
    on_orderd = fields.Float()
    to_orderd = fields.Float()
    on_hand = fields.Float()
    brand_id = fields.Char(string='Brand')
    country_origin = fields.Many2one('res.country')
    po_ids = fields.Many2many('purchase.order')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company.id)

    def load_sales_outstanding_summary(self):
        sale_line = self.env['sale.order.line'].search(
            [('order_id.state', 'in', ['sale', 'done', 'approved']), ('company_id', '=', self.env.company.id)])
        product_id = list(set(sale_line.mapped('product_id')))
        domian_list = []
        for prd in product_id:
            po_line = self.env['purchase.order.line'].search(
                [('order_id.state', '=', 'draft'), ('product_id', '=', prd.id)])
            po = po_line.mapped('order_id')
            sale_id = self.env['sale.order.line'].search(
                [('order_id.state', 'in', ['sale', 'done', 'approved']), ('product_id', '=', prd.id),
                 ('company_id', '=', self.env.company.id)])
            ordrd_qty = sum(sale_id.mapped('product_uom_qty'))
            del_qty = sum(sale_id.mapped('qty_delivered'))
            reserved_qnty = ordrd_qty - del_qty

            purchase_id = self.env['purchase.order.line'].search(
                [('product_id', '=', prd.id), ('order_id.state', 'in', ['purchase', 'done']),
                 ('company_id', '=', self.env.company.id)])
            qty = sum(purchase_id.mapped('product_qty'))
            rec_qty = sum(purchase_id.mapped('qty_received'))
            on_ordrd = qty - rec_qty
            to_ordrd = prd.qty_available + on_ordrd - reserved_qnty
            record = self.env['sales.outstanding.summary'].create(
                {
                    'part_no': prd.default_code,
                    'product_id': prd.id,
                    'reserved': reserved_qnty,
                    'on_orderd': on_ordrd,
                    'to_orderd': to_ordrd,
                    'on_hand': prd.qty_available,
                    'brand_id': prd.brand_id.name,
                    'country_origin': prd.country_of_origin.id,
                    'po_ids': [(6, 0, po.ids)],
                })
            domian_list.append(record.id)
        return {
            'name': _('Outstanding Report Summary'),
            'view_type': 'form',
            'view_mode': 'tree',
            'domain': [('id', 'in', domian_list)],
            # 'context': {'search_default_so_order': 1},
            # 'pivot_view_id': [self.env.ref('sales_reports.view_rebate_pivot').id],
            # 'view_id': self.env.ref('sales_reports.view_rebate_tree').id,
            'res_model': 'sales.outstanding.summary',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }
