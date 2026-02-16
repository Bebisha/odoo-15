from collections import Counter, defaultdict

from odoo import _, api, fields, tools, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import OrderedSet, groupby
from odoo.tools.float_utils import float_compare, float_is_zero, float_round
from odoo.addons.base.models.ir_model import MODULE_UNINSTALL_FLAG
from odoo.osv import expression


class LotInh(models.Model):
    _inherit = 'stock.production.lot'

    purchase_id = fields.Many2one('purchase.order')
    boe_id = fields.Char()
    picking_id = fields.Many2one('stock.picking')
    shipment_advice = fields.Many2one('shipment.advice')
    rate = fields.Float(compute='get_purchase_rate')
    other_cost = fields.Float(compute='get_other_cost')
    landed_cost = fields.Float(compute='get_landed_cost')
    rate_st = fields.Float()
    other_cost_st = fields.Float()
    landed_cost_st = fields.Float()
    qty_st = fields.Float()
    vendor_id = fields.Many2one('res.partner', related='purchase_id.partner_id', store=True,readonly=False)
    brand_id = fields.Many2one('product.manufacturer', related='product_id.brand_id', store=True)
    categ_id = fields.Many2one('product.category', related='product_id.categ_id', store=True)
    date = fields.Date(related='shipment_advice.arrival_date', store=True)
    is_manufacturing = fields.Boolean(default=False,copy=False)
    manufacturing_cost = fields.Float()
    internal_reference = fields.Char(related='product_id.default_code',store=True)
    product = fields.Char(related='product_id.name',store=True)
    is_import = fields.Boolean(default=False,copy=False)
    import_lc = fields.Float()
    import_rate = fields.Float()
    boe_no = fields.Char()

    # @api.onchange('product_qty')
    # def _onchange_usage(self):
    #     if self.product_qty > 0:
    #         self.available_to_choose = True
    #     else:
    #         self.available_to_choose = False

    @api.depends('purchase_id','is_import')
    def get_purchase_rate(self):
        company_currency = self.env.company.currency_id
        for record in self:
            if len(record.purchase_id) == 1:
                rate = self.env['purchase.order.line'].search(
                    [('order_id', '=', record.purchase_id.id), ('product_id', '=', record.product_id.id)])[0].price_unit
                record.rate = record.purchase_id.currency_id._convert(rate, company_currency, self.env.company,
                                                                     fields.Date.today())
            elif record.is_import:
                record.rate = record.import_rate
            else:
                record.rate = 0
            record.rate_st = record.rate
            record.qty_st = record.product_qty

    @api.depends('rate', 'other_cost','manufacturing_cost','is_import')
    def get_landed_cost(self):
        for rec in self:
            if rec.is_import:
                rec.landed_cost = rec.import_lc
            elif not rec.is_manufacturing:
                rec.landed_cost = rec.rate + rec.other_cost
            else:
                rec.landed_cost= rec.manufacturing_cost
            rec.landed_cost_st = rec.landed_cost

    # @api.depends('picking_id','is_import','import_lc')
    # def get_other_cost(self):
    #     for record in self:
    #         record.other_cost = 0
    #         if len(record.picking_id) == 1:
    #             landed = self.env['stock.landed.cost'].search([('picking_ids', '=', record.picking_id.id)])
    #             for land in landed:
    #                 adj_line = self.env['stock.valuation.adjustment.lines'].search(
    #                     [('cost_id', '=', land.id), ('product_id', '=', record.product_id.id)])
    #                 if len(adj_line) > 0:
    #                     record.other_cost = adj_line[0].additional_landed_cost / adj_line[0].quantity
    #         elif record.is_import:
    #             record.other_cost = record.landed_cost - record.rate
    #         record.other_cost_st = record.other_cost

    @api.depends('picking_id', 'is_import', 'import_lc')
    def get_other_cost(self):
        for record in self:
            record.other_cost = 0
            other_cost = 0
            if len(record.picking_id) == 1:
                landed = self.env['stock.landed.cost'].search([('picking_ids', '=', record.picking_id.id)])
                for land in landed:
                    adj_line = self.env['stock.valuation.adjustment.lines'].search(
                        [('cost_id', '=', land.id), ('product_id', '=', record.product_id.id)])
                    for adj_l in adj_line:
                        other_cost += adj_l.additional_landed_cost / adj_l.quantity
                record.other_cost = other_cost
            elif record.is_import:
                record.other_cost = record.landed_cost - record.rate
            record.other_cost_st = record.other_cost

    def name_get(self):
        # Prefetch the fields used by the `name_get`, so `browse` doesn't fetch other fields\
        result = []
        for record in self:
            # if self._context.get('tree_view_ref') == 'stock.view_stock_move_line_operation_tree':
            #     result.append((record.id, record.name + "(Rate:" + str(record.landed_cost) + ', ' + "Quantity:" + str(
            #         record.product_qty) + ')'))
            # else:
            #     result.append((record.id, record.name))
            result.append((record.id, record.name + "(Rate:" + str(record.landed_cost) + ', ' + "Quantity:" + str(
                    record.product_qty) + ')'))
        return result

    # @api.model
    # def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
    #     args = args or []
    #     domain = []
    #     if (name or '').strip():
    #         domain = ['|', ('name', operator, name), ('boe_id.name', operator, name)]
    #     return self._search(expression.AND([domain, args]), limit=limit, access_rights_uid=name_get_uid)


class StockMoveLineInh(models.Model):
    _inherit = 'stock.move.line'

    lot_id = fields.Many2one(
        'stock.production.lot', 'BOE Reference',
        domain="[('product_id', '=', product_id), ('company_id', '=', company_id)]", check_company=True)
    lot_name = fields.Char('BOE Reference Name')

    def _get_similar_move_lines(self):
        self.ensure_one()
        lines = self.env['stock.move.line']
        picking_id = self.move_id.picking_id if self.move_id else self.picking_id
        if picking_id:
            lines |= picking_id.move_line_ids.filtered(
                lambda ml: ml.product_id == self.product_id and (ml.lot_id or ml.lot_name))
        return lines

    def _create_and_assign_production_lot(self):
        """overrided to pass additional details to lot"""
        """ Creates and assign new production lots for move lines."""
        lot_vals = []
        # It is possible to have multiple time the same lot to create & assign,
        # so we handle the case with 2 dictionaries.
        key_to_index = {}  # key to index of the lot
        key_to_mls = defaultdict(lambda: self.env['stock.move.line'])  # key to all mls
        for ml in self:
            print("inside--------------->>>>")
            key = (ml.company_id.id, ml.product_id.id, ml.lot_name)
            key_to_mls[key] |= ml
            print(ml.tracking)
            print(key_to_index)
            if ml.tracking != 'lot' or key not in key_to_index:
                key_to_index[key] = len(lot_vals)
                po = self.env['purchase.order'].search([('name', '=', ml.picking_id.origin)])
                lot_vals.append({
                    'company_id': ml.company_id.id,
                    'name': ml.lot_name,
                    'product_id': ml.product_id.id,
                    'purchase_id': po.id if po.id else False,
                    'boe_id': ml.picking_id.po_boe_no,
                    'picking_id': ml.picking_id.id,
                    'shipment_advice': ml.picking_id.shipment_id.id,
                })

        lots = self.env['stock.production.lot'].create(lot_vals)
        for key, mls in key_to_mls.items():
            mls._assign_production_lot(lots[key_to_index[key]].with_prefetch(
                lots._ids))  # With prefetch to reconstruct the ones broke by accessing by index
