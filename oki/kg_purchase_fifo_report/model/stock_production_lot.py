from collections import defaultdict
from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    is_po_created = fields.Boolean(string="Purchase Order Created", default=False,copy=False)

class LotKeep(models.Model):
    _name = 'po.lot.keep'

    product_id = fields.Many2one('product.product')
    sale_id = fields.Many2one('sale.order')
    lot_id = fields.Many2one('stock.production.lot')
    qty = fields.Integer()

class StockProductionLot(models.Model):
    _inherit = "stock.production.lot"

    remaining_qty = fields.Float(string="Remaining Qty")

    # def compute_remaining_qty(self):
    #     for rec in self:
    #         mol_ids = self.env['stock.move.line'].search([('lot_id','=',rec.id)])
    #         if mol_ids:
    #             reserved_qty = sum(mol_ids.mapped('product_uom_qty'))
    #             rec.remaining_qty = rec.product_qty - reserved_qty
    #         else:
    #             rec.remaining_qty = rec.product_qty

        # print(self,'kkkkkkkkkkkkkk')
        #
        # moves = self.env['stock.move'].sudo().search([])
        # sale_order_id =  self.env['stock.move.line'].search(
        #     [('lot_id', 'in', self.ids), ('state', '=', 'ready')])
        #
        # print(sale_order_id,'sale_order_id')
        # qty = 0
        # for move in moves:
        #     if self.id in move.lot_ids.ids  :
        #         print("move",move)
        #         print(move.product_uom_qty,'qty')
        #         print(move.product_id.name,'name')
        #         print(move.quantity_done,'done')
        #         qty = move.product_uom_qty - move.quantity_done
        #         print(qty,"hhhhhhhhhhhhh")
        #
        # self.remaining_lot = qty



        # Sum the forecasted availability for the current lot


        # sale_order = fields.Many2many('sale.order', string="Sales Orders", compute='_compute_sale_order')
        # sale_order_count = fields.Integer('Sale order count', compute='_compute_sale_order_ids')
        #
        # @api.depends('name')
        # def _compute_sale_order(self):
        #     sale_orders = defaultdict(lambda: self.env['sale.order'])
        #     for move_line in self.env['stock.move.line'].search(
        #             [('lot_id', 'in', self.ids), ('state', '=', 'done')]):
        #         move = move_line.move_id
        #         if move.picking_id.location_dest_id.usage == 'customer' and move.sale_line_id.order_id:
        #             sale_orders[move_line.lot_id.id] |= move.sale_line_id.order_id
        #     for lot in self:
        #         lot.sale_order_ids = sale_orders[lot.id]
        #         lot.sale_order_count = len(lot.sale_order_ids)





