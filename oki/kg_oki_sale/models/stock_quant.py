# -*- coding: utf-8 -*-

from odoo import models, fields, api,_
import time


class StockMove(models.Model):
    _inherit = 'stock.move'
    default_code = fields.Char(related='product_id.default_code')
    partner_ref = fields.Many2one(related='picking_id.partner_id')


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'
    default_code = fields.Char(related='product_id.default_code')


class Inventory_inh(models.Model):
    _inherit = 'stock.quant'

    @api.depends('inventory_quantity_auto_apply','total_cost','total_unit_cost')
    def get_total_cost(self):
        for rec in self:
            rec.total_cost = rec.landed_cost * rec.inventory_quantity_auto_apply
            rec.total_unit_cost = rec.cost * rec.inventory_quantity_auto_apply

    default_code = fields.Char(related='product_id.default_code')
    brand_id = fields.Many2one('product.manufacturer', related='product_id.brand_id', store=True)
    product_categ_id = fields.Many2one('product.category', related='product_id.categ_id', store=True)
    cost = fields.Float(related='lot_id.rate',store=True)
    update_cost = fields.Float()
    landed_cost = fields.Float(related='lot_id.landed_cost')
    total_cost = fields.Float(compute="get_total_cost",store=True,string="Total Landed cost")
    total_unit_cost = fields.Float(store=True,string="Total Unit cost")
    country_of_origin = fields.Many2one('res.country',related='product_id.country_of_origin')
    vendor_id = fields.Many2one(related='lot_id.vendor_id',store=True)

    def action_apply_inventory(self):
        products_tracked_without_lot = []
        for quant in self:
            times = str(round(time.time() * 1000))[-5:]
            if not quant.product_id.default_code:
                sq_start = quant.product_id.name[0:2] + "-" + times
            else:
                aa = len(quant.product_id.default_code) > 5
                if aa:
                    sq_start = quant.product_id.default_code[0:5] + "-" + times
                else:
                    sq_start = quant.product_id.default_code + "-" + times
            sq_start = sq_start.upper()
            if not quant.lot_id and quant.product_id.tracking in ['lot']:
                lot = self.env['stock.production.lot'].create({
                    'company_id': self.env.company.id,
                    'name': sq_start,
                    'product_id': quant.product_id.id,
                    'is_manufacturing':True,
                    'manufacturing_cost':quant.update_cost,
                })
                quant.lot_id = lot
            rounding = quant.product_uom_id.rounding
            if fields.Float.is_zero(quant.inventory_diff_quantity, precision_rounding=rounding)\
                    and fields.Float.is_zero(quant.inventory_quantity, precision_rounding=rounding)\
                    and fields.Float.is_zero(quant.quantity, precision_rounding=rounding):
                continue
            if quant.product_id.tracking in ['lot', 'serial'] and\
                    not quant.lot_id and quant.inventory_quantity != quant.quantity:
                products_tracked_without_lot.append(quant.product_id.id)
        # for some reason if multi-record, env.context doesn't pass to wizards...
        #     custom

        ctx = dict(self.env.context or {})
        ctx['default_quant_ids'] = self.ids
        quants_outdated = self.filtered(lambda quant: quant.is_outdated)
        if quants_outdated:
            ctx['default_quant_to_fix_ids'] = quants_outdated.ids
            return {
                'name': _('Conflict in Inventory Adjustment'),
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'views': [(False, 'form')],
                'res_model': 'stock.inventory.conflict',
                'target': 'new',
                'context': ctx,
            }
        if products_tracked_without_lot:
            ctx['default_product_ids'] = products_tracked_without_lot
            return {
                'name': _('Tracked Products in Inventory Adjustment'),
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'views': [(False, 'form')],
                'res_model': 'stock.track.confirmation',
                'target': 'new',
                'context': ctx,
            }
        self._apply_inventory()
        self.inventory_quantity_set = False


class Valuation_inh(models.Model):
    _inherit = 'stock.valuation.layer'
    default_code = fields.Char(related='product_id.default_code')
