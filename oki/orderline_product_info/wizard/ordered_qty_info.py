from odoo import models, fields, api

class OrderedQtyWizard(models.TransientModel):
    _name = 'ordered.qty.wizard'

    po_ref = fields.Char(store=True,string='PO Reference')
    vendor_id = fields.Many2one('res.partner',store=True,string='Vendor')
    open_qty = fields.Float(string='Open Qty')
    ship_qty = fields.Float(string='Shipped Qty')
    recv_qty = fields.Float(string='Received Qty')
    order_qty = fields.Float(string='Ordered Qty')
    cost = fields.Float(string='Cost')
    date = fields.Date(string='Arrival Date')
    line_id = fields.Many2one('kg.ordered.qty')

class KGOrderedQtyWizard(models.TransientModel):
    _name = 'kg.ordered.qty'

    ordered_qty = fields.One2many('ordered.qty.wizard',
                                               'line_id',
                                               string='Ordered Qty',
                                              )
    product_id = fields.Many2one('product.product', string="Product")