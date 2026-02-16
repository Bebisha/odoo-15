# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.tools import float_is_zero, float_repr


class ProductGroup(models.Model):
    _name = 'product.group'

    name = fields.Char('Group Name')
    code = fields.Char('Code')
    brand_id = fields.Many2one('product.manufacturer')
    parent_id = fields.Many2one('product.group')
    is_parent = fields.Boolean(default=False,copy=False)


class kg_oki_product(models.Model):
    _inherit = 'product.template'

    def get_eccn(self):
        eccn_val = self.env['product.eccn'].search([('name', '=', 'EAR99')])
        print(eccn_val.name)
        eccn = eccn_val.name
        return eccn

    cost_add_percent = fields.Float()
    saleperson_cost = fields.Float(compute='compute_saleperson_cost')
    brand_id = fields.Many2one('product.manufacturer')
    group_id = fields.Many2one('product.group', required=True,domain=[('is_parent','=',True)])
    sub_group_id = fields.Many2one('product.group')
    country_of_origin = fields.Many2one('res.country')
    dg_non_dg = fields.Selection([('DG', 'DG'), ('NON_DG', 'NON DG')])
    tracking = fields.Selection([
        ('serial', 'By Unique Serial Number'),
        ('lot', 'By Lots'),
        ('none', 'No Tracking')], string="Tracking",
        help="Ensure the traceability of a storable product in your warehouse.", default='lot', required=True)
    eccn = fields.Char(string='ECCN', default=get_eccn)
    detailed_type = fields.Selection([
        ('consu', 'Consumable'),
        ('service', 'Service'),
        ('product', 'Storable Product')], string='Product Type', default='product', required=True,
        help='A storable product is a product for which you manage stock. The Inventory app has to be installed.\n'
             'A consumable product is a product for which stock is not managed.\n'
             'A service is a non-material product you provide.')
    production_date = fields.Date()

    @api.onchange('group_id')
    def _onchange_group_id(self):
        if self.group_id:
            return {
                'domain': {
                    'sub_group_id': [('parent_id', '=', self.group_id.id)]
                }
            }
        else:
            return {
                'domain': {
                    'sub_group_id': []
                }
            }

    @api.onchange('detailed_type')
    def set_tracking(self):
        if self.detailed_type == 'product':
            self.tracking = 'lot'
        else:
            self.tracking = 'none'

    @api.onchange('type')
    def _onchange_type(self):
        res = super(kg_oki_product, self)._onchange_type()
        if self.type == 'product':
            self.expense_policy = 'cost'
        return res

    @api.depends('cost_add_percent', 'standard_price')
    def compute_saleperson_cost(self):
        for rec in self:
            rec.saleperson_cost = (rec.standard_price) + ((rec.standard_price) * (rec.cost_add_percent / 100))


class kg_oki_pricelist(models.Model):
    _inherit = 'product.pricelist'

    date_start = fields.Date('Start Date', help="Start date for this vendor price")
    date_end = fields.Date('End Date', help="End date for this vendor price")


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def name_get(self):
        result = []
        # res = super(ProductProduct, self).name_get()
        for record in self:
            try:
                if self.env.context.get('only_show_code', False):
                    if record.default_code:
                        result.append((record.id, record.default_code))
                    else:
                        result.append((record.id, ''))
                elif self.env.context.get('only_show_name', False):
                    if record.default_code:
                        result.append((record.id, record.name))
                    else:
                        result.append((record.id, ''))
                elif self.env.context.get('quotation_only', False):
                    if record.default_code:
                        result.append((record.id, record.default_code))
                    else:
                        result.append((record.id, ''))
                else:
                    return super().name_get()
                    # res = super(ProductProduct, self).name_get()
                    # return res
            except:
                pass
        return result

    @api.onchange('type')
    def _onchange_type(self):
        res = super(ProductProduct, self)._onchange_type()
        if self.type == 'product':
            self.expense_policy = 'cost'
        return res

    @api.onchange('brand_id')
    def get_product_group(self):
        if self.brand_id:
            for rec in self:
                return {'domain': {'group_id': [('brand_id', '=', rec.brand_id.id)]}}

    # def _prepare_out_svl_vals(self, quantity, company, lot):
    #     """Prepare the values for a stock valuation layer created by a delivery.
    #
    #     :param quantity: the quantity to value, expressed in `self.uom_id`
    #     :return: values to use in a call to create
    #     :rtype: dict
    #     """
    #     self.ensure_one()
    #     company_id = self.env.context.get('force_company', self.env.company.id)
    #     company = self.env['res.company'].browse(company_id)
    #     currency = company.currency_id
    #     # Quantity is negative for out valuation layers.
    #     quantity = -1 * quantity
    #     vals = {
    #         'product_id': self.id,
    #         'value': currency.round(quantity * self.standard_price),
    #         'unit_cost': self.standard_price,
    #         'quantity': quantity,
    #     }
    #     if self.product_tmpl_id.cost_method in ('average', 'fifo'):
    #         fifo_vals = self._run_fifo(abs(quantity), company, lot)
    #         vals['remaining_qty'] = fifo_vals.get('remaining_qty')
    #         # In case of AVCO, fix rounding issue of standard price when needed.
    #         if self.product_tmpl_id.cost_method == 'average' and not float_is_zero(self.quantity_svl,
    #                                                                                precision_rounding=self.uom_id.rounding):
    #             rounding_error = currency.round(
    #                 (self.standard_price * self.quantity_svl - self.value_svl) * abs(quantity / self.quantity_svl)
    #             )
    #             if rounding_error:
    #                 # If it is bigger than the (smallest number of the currency * quantity) / 2,
    #                 # then it isn't a rounding error but a stock valuation error, we shouldn't fix it under the hood ...
    #                 if abs(rounding_error) <= max((abs(quantity) * currency.rounding) / 2, currency.rounding):
    #                     vals['value'] += rounding_error
    #                     vals['rounding_adjustment'] = '\nRounding Adjustment: %s%s %s' % (
    #                         '+' if rounding_error > 0 else '',
    #                         float_repr(rounding_error, precision_digits=currency.decimal_places),
    #                         currency.symbol
    #                     )
    #         if self.product_tmpl_id.cost_method == 'fifo':
    #             vals.update(fifo_vals)
    #     return vals

    # def _run_fifo(self, quantity, company, lot):
    #     self.ensure_one()
    #
    #     # Find back incoming stock valuation layers (called candidates here) to value `quantity`.
    #     qty_to_take_on_candidates = quantity
    #     candidates = self.env['stock.valuation.layer'].sudo().search([
    #         ('product_id', '=', self.id),
    #         ('remaining_qty', '>', 0),
    #         ('company_id', '=', company.id), ('lot_ids', 'in', lot.id),
    #     ])
    #     new_standard_price = 0
    #     tmp_value = 0  # to accumulate the value taken on the candidates
    #     for candidate in candidates:
    #         print(candidate, 'aaaaaaaaaaaaaaa')
    #         qty_taken_on_candidate = min(qty_to_take_on_candidates, candidate.remaining_qty)
    #
    #         candidate_unit_cost = candidate.remaining_value / candidate.remaining_qty
    #         new_standard_price = candidate_unit_cost
    #         value_taken_on_candidate = qty_taken_on_candidate * candidate_unit_cost
    #         value_taken_on_candidate = candidate.currency_id.round(value_taken_on_candidate)
    #         new_remaining_value = candidate.remaining_value - value_taken_on_candidate
    #
    #         candidate_vals = {
    #             'remaining_qty': candidate.remaining_qty - qty_taken_on_candidate,
    #             'remaining_value': new_remaining_value,
    #         }
    #
    #         candidate.write(candidate_vals)
    #
    #         qty_to_take_on_candidates -= qty_taken_on_candidate
    #         tmp_value += value_taken_on_candidate
    #
    #         if float_is_zero(qty_to_take_on_candidates, precision_rounding=self.uom_id.rounding):
    #             if float_is_zero(candidate.remaining_qty, precision_rounding=self.uom_id.rounding):
    #                 next_candidates = candidates.filtered(lambda svl: svl.remaining_qty > 0)
    #                 new_standard_price = next_candidates and next_candidates[0].unit_cost or new_standard_price
    #             break
    #
    #     # Update the standard price with the price of the last used candidate, if any.
    #     if new_standard_price and self.cost_method == 'fifo':
    #         self.sudo().with_company(company.id).with_context(disable_auto_svl=True).standard_price = new_standard_price
    #
    #     # If there's still quantity to value but we're out of candidates, we fall in the
    #     # negative stock use case. We chose to value the out move at the price of the
    #     # last out and a correction entry will be made once `_fifo_vacuum` is called.
    #     vals = {}
    #     if float_is_zero(qty_to_take_on_candidates, precision_rounding=self.uom_id.rounding):
    #         vals = {
    #             'value': -tmp_value,
    #             'unit_cost': tmp_value / quantity,
    #         }
    #     else:
    #         assert qty_to_take_on_candidates > 0
    #         last_fifo_price = new_standard_price or self.standard_price
    #         negative_stock_value = last_fifo_price * -qty_to_take_on_candidates
    #         tmp_value += abs(negative_stock_value)
    #         vals = {
    #             'remaining_qty': -qty_to_take_on_candidates,
    #             'value': -tmp_value,
    #             'unit_cost': last_fifo_price,
    #         }
    #     return vals
