from odoo import models, fields, api

class SaleOrderWizard(models.TransientModel):
    _name = 'kg.sale.order.wizard'
    _order = 'date desc'

    avl_qty = fields.Float(store=True,string='Available Quantity')
    cost = fields.Float(store=True,string='Landed Cost')
    rate = fields.Float(string='Purchase Rate')
    grn_ref = fields.Char(string='GRN(ref)')
    rec_qty = fields.Float(store=True,string='Received Quantity')
    line_id = fields.Many2one('kg.sale.order')
    date = fields.Date()

class KGSaleOrderWizard(models.TransientModel):
    _name = 'kg.sale.order'

    grn_history = fields.One2many('kg.sale.order.wizard',
                                               'line_id',
                                               string='Grn History',
                                              )
    product_id = fields.Many2one('product.product', string="Product:")
