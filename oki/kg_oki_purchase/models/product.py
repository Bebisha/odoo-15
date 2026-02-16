from odoo import models, fields, api, _

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # detailed_type = fields.Selection([
    #     ('consu', 'Consumable'),
    #     ('service', 'Service')], string='Product Type', default='product', required=True,
    #     help='A storable product is a product for which you manage stock. The Inventory app has to be installed.\n'
    #          'A consumable product is a product for which stock is not managed.\n'
    #          'A service is a non-material product you provide.')
    # expense_policy = fields.Selection(
    #     [('no', 'No'), ('cost', 'At cost'), ('sales_price', 'Sales price')],
    #     string='Re-Invoice Expenses',
    #     default='cost',
    #     help="Expenses and vendor bills can be re-invoiced to a customer."
    #          "With this option, a validated expense can be re-invoice to a customer at its cost or sales price.")


    @api.onchange('brand_id')
    def get_product_group(self):
        if self.brand_id:
            for rec in self:
                return {'domain': {'group_id': [('brand_id', '=', rec.brand_id.id)]}}

class ECCN(models.Model):
    _name = 'product.eccn'

    name = fields.Char(string='Name')

class ProductProduct(models.Model):
    _inherit = 'product.product'

    def name_get(self):
        if self._context.get('code_only'):
            return [(rec.id, "%s" % ( rec.default_code)) for rec in self]
        elif self._context.get('name_only'):
            return [(rec.id, "%s" % ( rec.name)) for rec in self]
        else:
            return [(rec.id, " [%s]%s" % (rec.default_code, rec.name)) for rec in self]

# class ProductProduct(models.Model):
#     _inherit = 'product.product'
#
#     detailed_type = fields.Selection([
#         ('consu', 'Consumable'),
#         ('service', 'Service')], string='Product Type', default='product', required=True,
#         help='A storable product is a product for which you manage stock. The Inventory app has to be installed.\n'
#              'A consumable product is a product for which stock is not managed.\n'
#              'A service is a non-material product you provide.')
