# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from dateutil.relativedelta import relativedelta
from odoo.tools import float_compare, float_is_zero, OrderedSet


class kg_oki_stock(models.Model):
    _inherit = 'stock.picking'
    ci_created = fields.Boolean(default=False)
    po_ref = fields.Many2one('purchase.order', related='sale_id.po_ref')
    lot_ids = fields.One2many('stock.picking.lines', 'picking_id')
    is_sequence = fields.Boolean('Is Sequence', copay=False, default=False)
    invoice_id = fields.Many2one('account.move', string='Invoice Reference', readonly=True)

    def action_delivery_po(self):
        if self.po_ref:
            return {
                'name': _('PO'),
                'view_mode': 'form',
                'res_model': 'purchase.order',
                'view_id': self.env.ref('purchase.purchase_order_form').id,
                'type': 'ir.actions.act_window',
                'res_id': self.po_ref.id,
            }


class Lotlines(models.Model):
    _name = 'stock.picking.lines'

    product_id = fields.Many2one('product.product')
    lot = fields.Many2one('stock.production.lot')
    price = fields.Float()
    onhand = fields.Float()
    done_qty = fields.Float()
    demand_qty = fields.Float()
    picking_id = fields.Many2one('stock.picking')
    move_id = fields.Many2one('stock.move')

    def action_add_lot(self):
        if self.done_qty == 0:
            raise UserError(_('Please update done quantity before adding.'))
        if self.done_qty > self.onhand:
            raise UserError(_('Done quantity should not exceed available.'))
        move_ids = self.move_id.move_line_ids.filtered(lambda m: len(m.lot_id) == 0)
        move_ids.unlink()
        for line in self.move_id.move_line_ids:
            print(line.lot_id)
        if (sum(self.move_id.move_line_ids.mapped('qty_done')) + self.done_qty) > self.move_id.product_uom_qty:
            raise UserError(_('Done quantity exceeded demanding quantity.'))
        vals = []
        vals.append((0, 0, {
            'product_id': self.product_id.id,
            'lot_id': self.lot.id,
            'qty_done': self.done_qty,
            'move_id': self.move_id.id,
            'product_uom_id': self.product_id.uom_id.id,
            'location_id': self.move_id.location_id.id,
            'location_dest_id': self.move_id.location_dest_id.id,
            'picking_id': self.picking_id.id,
        }))
        self.move_id.move_line_ids = vals
        self.move_id.lot_added = True
        self.unlink()


class kg_oki_stock_picking(models.Model):
    _inherit = 'stock.picking.type'

    delivery_type = fields.Selection([('local', 'Local'), ('export', 'Export')])


class StockRule(models.Model):
    _inherit = 'stock.rule'

    def _get_stock_move_values(self, product_id, product_qty, product_uom, location_id, name, origin, company_id,
                               values):
        ''' Returns a dictionary of values that will be used to create a stock move from a procurement.
        This function assumes that the given procurement has a rule (action == 'pull' or 'pull_push') set on it.

        :param procurement: browse record
        :rtype: dictionary
        '''
        group_id = False
        if self.group_propagation_option == 'propagate':
            group_id = values.get('group_id', False) and values['group_id'].id
        elif self.group_propagation_option == 'fixed':
            group_id = self.group_id.id

        date_scheduled = fields.Datetime.to_string(
            fields.Datetime.from_string(values['date_planned']) - relativedelta(days=self.delay or 0)
        )
        date_deadline = values.get('date_deadline') and (
                fields.Datetime.to_datetime(values['date_deadline']) - relativedelta(days=self.delay or 0)) or False
        partner = self.partner_address_id or (values.get('group_id', False) and values['group_id'].partner_id)
        if partner:
            product_id = product_id.with_context(lang=partner.lang or self.env.user.lang)
        picking_description = product_id._get_description(self.picking_type_id)
        if values.get('product_description_variants'):
            picking_description += values['product_description_variants']
        # it is possible that we've already got some move done, so check for the done qty and create
        # a new move with the correct qty
        qty_left = product_qty

        move_dest_ids = []
        if not self.location_id.should_bypass_reservation():
            move_dest_ids = values.get('move_dest_ids', False) and [(4, x.id) for x in values['move_dest_ids']] or []

        # when create chained moves for inter-warehouse transfers, set the warehouses as partners
        if not partner and move_dest_ids:
            move_dest = values['move_dest_ids']
            if location_id == company_id.internal_transit_location_id:
                partners = move_dest.location_dest_id.warehouse_id.partner_id
                if len(partners) == 1:
                    partner = partners
                move_dest.partner_id = self.location_src_id.warehouse_id.partner_id or self.company_id.partner_id

        move_values = {
            'name': name[:2000],
            'company_id': self.company_id.id or self.location_src_id.company_id.id or self.location_id.company_id.id or company_id.id,
            'product_id': product_id.id,
            'product_uom': product_uom.id,
            'product_uom_qty': qty_left,
            'partner_id': partner.id if partner else False,
            'location_id': self.location_src_id.id,
            'location_dest_id': location_id.id,
            'move_dest_ids': move_dest_ids,
            'rule_id': self.id,
            'procure_method': self.procure_method,
            'origin': origin,
            'picking_type_id': self.picking_type_id.id,
            'group_id': group_id,
            'route_ids': [(4, route.id) for route in values.get('route_ids', [])],
            'warehouse_id': self.propagate_warehouse_id.id or self.warehouse_id.id,
            'date': date_scheduled,
            'date_deadline': False if self.group_propagation_option == 'fixed' else date_deadline,
            'propagate_cancel': self.propagate_cancel,
            'description_picking': picking_description,
            'priority': values.get('priority', "0"),
            'orderpoint_id': values.get('orderpoint_id') and values['orderpoint_id'].id,
            'product_packaging_id': values.get('product_packaging_id') and values['product_packaging_id'].id,
            # 'picking_type_id': values.get('picking_type_id'),
        }
        for field in self._get_custom_move_fields():
            if field in values:
                move_values[field] = values.get(field)
        return move_values


class StockMove(models.Model):
    _inherit = 'stock.move'

    lot_added = fields.Boolean(default=False, copy=False)

    def action_show_lot_info(self):
        lot = self.env['stock.production.lot'].search(
            [('product_id', '=', self.product_id.id), ('product_qty', '>', 0.00)])
        self.picking_id.lot_ids = False
        vals = []
        for lt in lot:
            if lt.product_qty > 0:
                vals.append((0, 0, {
                    'product_id': self.product_id.id,
                    'lot': lt.id,
                    'price': lt.landed_cost,
                    'onhand': lt.product_qty,
                    'move_id': self.id,
                    'demand_qty': self.product_uom_qty,
                    'done_qty': 0,
                }))
        self.picking_id.lot_ids = vals

    def _create_out_svl(self, forced_quantity=None):
        """Create a `stock.valuation.layer` from `self`.

        :param forced_quantity: under some circunstances, the quantity to value is different than
            the initial demand of the move (Default value = None)
        """
        svl_vals_list = []
        lot = []
        for move in self:
            for line in move.move_line_nosuggest_ids:
                lot = line.lot_id

            move = move.with_company(move.company_id)
            valued_move_lines = move._get_out_move_lines()
            valued_quantity = 0
            for valued_move_line in valued_move_lines:
                valued_quantity += valued_move_line.product_uom_id._compute_quantity(valued_move_line.qty_done,
                                                                                     move.product_id.uom_id)
            if float_is_zero(forced_quantity or valued_quantity,
                             precision_rounding=move.product_id.uom_id.rounding):
                continue
            svl_vals = move.product_id._prepare_out_svl_vals(forced_quantity or valued_quantity, move.company_id)
            svl_vals.update(move._prepare_common_svl_vals())

            """ added code"""
            quantity = -1 * move.quantity_done
            company_id = self.env.context.get('force_company', self.env.company.id)
            company = self.env['res.company'].browse(company_id)
            currency = company.currency_id
            if move.lot_ids:
                svl_vals['unit_cost'] = move.lot_ids[0].landed_cost
                svl_vals['value'] = currency.round(quantity * move.lot_ids[0].landed_cost)

            #########


            if forced_quantity:
                svl_vals[
                    'description'] = 'Correction of %s (modification of past move)' % move.picking_id.name or move.name
            svl_vals['description'] += svl_vals.pop('rounding_adjustment', '')
            svl_vals_list.append(svl_vals)
        return self.env['stock.valuation.layer'].sudo().create(svl_vals_list)
