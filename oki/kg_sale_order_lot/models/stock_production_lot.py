from collections import Counter, defaultdict

from odoo import _, api, fields, tools, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero, float_round
from odoo.addons.base.models.ir_model import MODULE_UNINSTALL_FLAG

class LotInh(models.Model):
    _inherit = 'stock.production.lot'

    available_to_choose = fields.Boolean('Available', store=True, compute='_available')

    @api.depends('quant_ids', 'quant_ids.reserved_quantity', 'quant_ids.quantity', 'product_qty')
    def _available(self):
        for lot in self:
            if lot.product_qty <= 0:
                lot.available_to_choose = False
            elif lot.product_qty > 0:
                quants = lot.quant_ids.filtered(lambda q: q.location_id.usage in ['internal', 'transit'])
                for q in quants:
                    if q.quantity - q.reserved_quantity > 0:
                        lot.available_to_choose = True
                    elif q.quantity - q.reserved_quantity < 0:
                        lot.available_to_choose = False