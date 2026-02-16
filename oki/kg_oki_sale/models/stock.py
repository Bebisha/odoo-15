from odoo import api, Command, fields, models, _


class StockMove(models.Model):
    _inherit = 'stock.move.line'

    @api.depends('qty_done','location_id','location_dest_id')
    def get_in_out_qty(self):
        for rec in self:
            print("rec.location_id.usage-->",rec.location_id.usage)
            print("rec.location_dest_id.usage-->", rec.location_dest_id.usage)
            if rec.location_id.usage == 'internal':
                rec.in_qty = 0
                rec.out_qty = rec.qty_done
            else:
                rec.in_qty = rec.qty_done
                rec.out_qty = 0
            # if rec.location_dest_id.usage == 'internal':
            #     rec.in_qty = rec.qty_done
            # else:
            #     rec.out_qty = 0


    part_num = fields.Char(string='Part No', related='product_id.default_code')
    des = fields.Char(string='Description', related='product_id.name')
    grn_no_id = fields.Many2one(string='GRN No', related='lot_id.picking_id', store=True)
    landed_cost = fields.Float(string='Landed Cost', related='lot_id.landed_cost')
    qty = fields.Float(string='Balance Qty', related='lot_id.product_qty')
    in_qty = fields.Float(compute='get_in_out_qty')
    out_qty = fields.Float(compute='get_in_out_qty')
    balance_qty = fields.Float(compute='get_in_out_qty')

    @api.depends('qty_done', 'location_id', 'location_dest_id')
    def get_in_out_qty(self):
        cumulative_balance = 0
        for rec in self:
            if rec.location_id.usage == 'internal' and rec.location_dest_id.usage != 'internal':
                rec.in_qty = 0
                rec.out_qty = rec.qty_done
            elif rec.location_id.usage != 'internal' and rec.location_dest_id.usage == 'internal':
                rec.in_qty = rec.qty_done
                rec.out_qty = 0
            else:
                rec.in_qty = 0
                rec.out_qty = 0
            cumulative_balance += rec.in_qty - rec.out_qty
            rec.balance_qty = cumulative_balance

    @api.model
    def create(self, vals):
        return super(StockMove, self).create(vals)

    @api.onchange('product_id', 'location_id')
    def get_loc_location(self):
        if self.product_id:
            lot = self.env['stock.quant'].search(
                [('product_id', '=', self.product_id.id), ('location_id', '=', self.location_id.id)]).lot_id.ids
            for rec in self:
                return {'domain': {'lot_id': [('id', 'in', lot)]}}


class StockWarehouseInh(models.Model):
    _inherit = 'stock.warehouse'
    is_third_party = fields.Boolean(default=False)

class StockLocationInh(models.Model):
    _inherit = 'stock.location'
    is_third_party = fields.Boolean(default=False)