from odoo import fields, models, tools,api


class StockValuationLayerInh(models.Model):
    _inherit = 'stock.valuation.layer'

    picking_id = fields.Many2one('stock.picking', compute='_get_picking')
    store_picking = fields.Many2one('stock.picking',string="Picking")
    lot_ids = fields.Many2many('stock.production.lot')
    boe_id = fields.Many2one('bill.of.entry')
    purchase_id = fields.Many2one('purchase.order')
    rate = fields.Float()

    @api.depends('stock_move_id')
    def _get_picking(self):
        self.picking_id = self.stock_move_id.picking_id
        self.store_picking = self.picking_id.id
        self.lot_ids = self.stock_move_id.lot_ids
        self.boe_id = self.picking_id.boe_id.id
        if len (self.lot_ids) > 0:
            self.purchase_id = self.lot_ids[0].purchase_id
            self.rate = self.lot_ids[0].landed_cost