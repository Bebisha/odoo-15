# -*- coding: utf-8 -*-

from odoo import models, fields, api


class Inventory_inh(models.Model):
    _inherit = 'stock.quant'

    @api.depends('lot_id')
    def _get_default_picking(self):
        for rec in self:
            if rec.lot_id:
                move_line = self.env['stock.move.line'].search(
                    [('lot_id', '=', rec.lot_id.id), ('product_id', '=', rec.product_id.id),
                     ('picking_id.picking_type_code', '=', 'incoming')])
                if len(move_line) > 0:
                    rec.picking_id = move_line[0].picking_id.id
                    rec.picking_id_store = move_line[0].picking_id.id
                else:
                    rec.picking_id = False
                    rec.picking_id_store = False
            else:
                rec.picking_id_store = False
                rec.picking_id = False

    picking_id = fields.Many2one('stock.picking')
    picking_id_store = fields.Many2one('stock.picking', compute="_get_default_picking")
    x_lot = fields.Char('Lot')
    x_prdct = fields.Char('Prdt')
    x_ref = fields.Char('reference')

    @api.model
    def _get_inventory_fields_create(self):
        """ Returns a list of fields user can edit when he want to create a quant in `inventory_mode`.
        """
        """"This method is overrided to include the picking id field to write list"""
        return ['product_id', 'location_id', 'lot_id', 'package_id', 'owner_id',
                'picking_id','update_cost','x_lot','x_prdct','x_ref'] + self._get_inventory_fields_write()
