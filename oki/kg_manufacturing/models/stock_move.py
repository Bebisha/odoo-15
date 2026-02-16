from odoo import api, Command, fields, models, _
from odoo.osv import expression
from odoo.tools import float_compare, float_round, float_is_zero, OrderedSet

class StockMove(models.Model):
    _inherit = 'stock.move'

    created_production_id = fields.Many2one('sale.mrp.production', 'Created Production Order', check_company=True)
    production_id = fields.Many2one(
        'sale.mrp.production', 'Production Order for finished products', check_company=True, index=True)
    raw_material_production_id = fields.Many2one(
        'sale.mrp.production', 'Production Order for components', check_company=True, index=True)
    byproduct_id = fields.Many2one(
        'sale.mrp.bom.byproduct', 'By-products', check_company=True,
        help="By-product line that generated the move in a manufacturing order")
    is_done = fields.Boolean(
        'Done', compute='_compute_is_done',
        store=True,
        help='Technical Field to order moves')
    bom_line_id = fields.Many2one('sale.mrp.bom.line', 'BoM Line', check_company=True)
    should_consume_qty = fields.Float('Quantity To Consume', compute='_compute_should_consume_qty', digits='Product Unit of Measure')
    unit_factor = fields.Float('Unit Factor', compute='_compute_unit_factor', store=True)
    cost_share = fields.Float(
        "Cost Share (%)", digits=(5, 2),  # decimal = 2 is important for rounding calculations!!
        help="The percentage of the final production cost for this by-product. The total of all by-products' cost share must be smaller or equal to 100.")
    unbuild_id = fields.Many2one(
        'sale.mrp.unbuild', 'Disassembly Order', check_company=True)
    consume_unbuild_id = fields.Many2one(
        'sale.mrp.unbuild', 'Consumed Disassembly Order', check_company=True)
    rate = fields.Float("Price",compute='get_price_amount')
    boe_no = fields.Char(string='BOE No')

    def action_copy_boe(self):
        self.raw_material_production_id.boe_no = self.boe_no

    def get_boe(self):
        for rec in self:
            if len(rec.lot_ids) > 1:
                copy_list = []
                for lot_id in rec.lot_ids:
                    cp = self.env['copy.boe'].create({'lot_id':lot_id.id,'boe_no':lot_id.boe_no if lot_id.boe_no else lot_id.picking_id.po_boe_no})
                    copy_list.append(cp.id)
                return {
                    'name': 'Boe List',
                    'view_mode': 'tree',
                    'res_model': 'copy.boe',
                    'view_id': False,
                    'target':'new',
                    'type': 'ir.actions.act_window',
                    'domain': [('id', 'in', copy_list)],
                }
            else:
                self.raw_material_production_id.boe_no = self.boe_no

    @api.depends('move_line_ids.lot_id','move_line_ids.qty_done')
    def get_price_amount(self):
        for move in self:
            move.rate = 0
            boe_no = ''
            amount = 0
            for line in move.move_line_ids:
                amount += line.lot_id.landed_cost * line.qty_done
                boe_no = line.lot_id.boe_no if line.lot_id.boe_no else line.lot_id.picking_id.po_boe_no
            move.rate = amount
            move.boe_no = boe_no
            if len(move.move_line_ids) > 1:
                move.boe_no = ''

    @api.depends('raw_material_production_id.qty_producing', 'product_uom_qty', 'product_uom')
    def _compute_should_consume_qty(self):
        for move in self:
            mo = move.raw_material_production_id
            if not mo or not move.product_uom:
                move.should_consume_qty = 0
                continue
            move.should_consume_qty = float_round((mo.qty_producing - mo.qty_produced) * move.unit_factor, precision_rounding=move.product_uom.rounding)

    @api.depends('product_uom_qty',
        'raw_material_production_id', 'raw_material_production_id.product_qty', 'raw_material_production_id.qty_produced',
        'production_id', 'production_id.product_qty', 'production_id.qty_produced')
    def _compute_unit_factor(self):
        for move in self:
            mo = move.raw_material_production_id or move.production_id
            if mo:
                move.unit_factor = move.product_uom_qty / ((mo.product_qty - mo.qty_produced) or 1)
            else:
                move.unit_factor = 1.0


    @api.depends('state')
    def _compute_is_done(self):
        for move in self:
            move.is_done = (move.state in ('done', 'cancel'))

    def _should_bypass_set_qty_producing(self):
        if self.state in ('done', 'cancel'):
            return True
        # Do not update extra product quantities
        if float_is_zero(self.product_uom_qty, precision_rounding=self.product_uom.rounding):
            return True
        if self.has_tracking != 'none' or self.state == 'done':
            return True
        return False


class LotInh(models.Model):
    _inherit = 'stock.production.lot'

    kitting_id = fields.Many2one('sale.mrp.production')
    unkitting_id = fields.Many2one('sale.mrp.unbuild')