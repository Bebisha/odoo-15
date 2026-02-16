import ast

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError


class kg_lot_sale(models.Model):
    _inherit = 'sale.order'

    def action_confirm(self):
        res = super(kg_lot_sale, self).action_confirm()
        details_list = []
        picking = self.picking_ids.filtered(lambda x: x.state not in ('done', 'cancel'))
        for pic in picking:
            picking = pic
        move_line = self.env['stock.move.line'].search([('picking_id', '=', picking.id)])
        for mline in move_line:
            print('>>>>>>', mline.state)
            print('>>>>>>', mline.move_id.state)
            mline.unlink()
        for line in self.order_line:
            if not line.display_type and line.product_id.detailed_type == 'product':
                details_list.append((0, 0, {'lot_id': line.lot_id.id, 'picking_id':picking.id,
                                            'product_id': line.product_id.id, 'qty_done': line.product_uom_qty,
                                            'product_uom_id': line.product_uom.id,
                                            'location_id': picking.location_id.id,
                                            'location_dest_id': line.order_id.partner_id.property_stock_customer.id,
                                            # 'boe_id':line.lot_id.boe_id.id,
                                            }))
        self.picking_ids.update({'move_line_nosuggest_ids':details_list})
        return res


class kg_lot_sale_line(models.Model):
    _inherit = 'sale.order.line'

    lot_id = fields.Many2one('stock.production.lot')

    @api.onchange('lot_id')
    def get_cost_from_lot(self):
        if len(self.lot_id) != 0:
            if self.lot_id.product_qty <=0:
                raise ValidationError(_('Selected lot have no quantity available.'))
            self.purchase_price = self.lot_id.rate

    @api.onchange('product_uom_qty')
    def get_product_qty(self):
        if self.product_uom_qty:
            # if len(self.lot_id) == 0 and len(self.product_id) != 0:
            #     raise ValidationError(_('Please select lot.'))
            if len(self.lot_id) != 0:
                if self.lot_id.product_qty < self.product_uom_qty:
                    raise ValidationError(_('Selected lot have only. %s Quantity',self.lot_id.product_qty))
