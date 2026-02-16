from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class GoodsinTransit(models.Model):
    _name = 'goodsin.transit'
    _description = 'Goods In Transit'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', default='New', readonly=True, copy=False)
    supplier = fields.Many2one('res.partner', string='Supplier')
    invoice_date = fields.Date(string='Invoice Date')
    est_shipment_date = fields.Date(string='Estimated Shipment Date')
    est_date_delivery = fields.Date(string='Estimated Delivery Date')
    est_date_arrival = fields.Date(string='Estimated Arrival Date')
    actual_ship_date = fields.Date(string='Actual Shipment date')
    transit_ids = fields.One2many('goodsin.transit.line', 'goods_id', string="Goods In Transit Line")
    state = fields.Selection(
        [('draft', 'Draft'), ('confirmed', 'Confirmed')],
        default='draft', readonly=True, track_visibility='onchange')
    company_id = fields.Many2one('res.company', string="Company", index=True, default=lambda self: self.env.company,
                                 readonly=True)
    purchase_id = fields.Many2one('purchase.order', string="Purchase")
    total = fields.Float(string='Total')
    boe_id = fields.Many2one('bill.of.entry', string="Bill of Entry")

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'goodsin.sequence') or 'New'
        result = super(GoodsinTransit, self).create(vals)
        return result

    def button_confirm(self):
        if self.purchase_id:
            self.state = 'confirmed'
            self.purchase_id.goods_in_transit = self.id
            vals_new = []
            for line in self.transit_ids:
                vals_new.append((0, 0, {
                    'product_id': line.product_id.id,
                    'name': line.name,
                    'qty_received': line.qty,
                    'uom_id': line.uom_id.id,
                    'price_unit': line.price_unit,
                    'tax_ids': [(6, 0, line.tax_ids.ids)],
                    'subtotal': line.subtotal,
                }))
            transit = self.env['bill.of.entry'].create({
                'partner_id': self.supplier.id,
                'boe_date': self.invoice_date,
                'git_id': self.id,
                'purchase_id': self.purchase_id.id,
                'total': self.total,
                'boe_line_ids': vals_new
            })
        else:
            raise UserError("You have no Purchase ID")

    def action_view_boe(self):
        if self.company_id.company_wise == 'fze':
            ctx = {'default_purchase_id': self.purchase_id.id,
                   'default_git_id': self.id}
            return {
                'name': 'Bill of Entry',
                'view_mode': 'tree,form',
                'res_model': 'bill.of.entry',
                'view_id': False,
                'type': 'ir.actions.act_window',
                'domain': [],
                'context': ctx,
            }
        else:
            raise ValidationError(_("You are not allowed to get Goods In Transit"))


class GoodsinTransitLine(models.Model):
    _name = 'goodsin.transit.line'

    goods_id = fields.Many2one('goodsin.transit')
    product_id = fields.Many2one('product.product', string="Product")
    name = fields.Char(string="Description")
    qty = fields.Float(string="Quantity")
    uom_id = fields.Many2one('uom.uom', string="Uom")
    price_unit = fields.Float(string="Unit Price")
    tax_ids = fields.Many2many('account.tax', 'account_tax_id', string="Tax")
    subtotal = fields.Float(string="Sub Total")

    @api.onchange('product_id', 'qty', 'uom_id', 'price_unit', 'tax_ids')
    def onchange_product_id(self):
        for i in self:
            if i.product_id:
                i.price_unit = i.product_id.standard_price
                i.uom_id = i.product_id.uom_po_id.id,
                # i.tax_ids = i.product_id.taxes_id.ids,
                a = i.price_unit * i.qty
                if i.tax_ids:
                    m = 0
                    for line in i.tax_ids:
                        m += line.amount
                    half = a / m
                    i.subtotal = half * 100
                else:
                    i.subtotal = a
