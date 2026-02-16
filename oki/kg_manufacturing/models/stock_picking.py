
from odoo import api, fields, models


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    code = fields.Selection(selection_add=[
        ('mrp_operation', 'Manufacturing')
    ], ondelete={'mrp_operation': 'cascade'})
    # count_mo_todo = fields.Integer(string="Number of Manufacturing Orders to Process",
    #     compute='_get_mo_count')
    # count_mo_waiting = fields.Integer(string="Number of Manufacturing Orders Waiting",
    #     compute='_get_mo_count')
    # count_mo_late = fields.Integer(string="Number of Manufacturing Orders Late",
    #     compute='_get_mo_count')
    use_create_components_lots = fields.Boolean(
        string="Create New Lots/Serial Numbers for Components",
        help="Allow to create new lot/serial numbers for the components",
        default=False,
    )

    class StockWarehouse(models.Model):
        _inherit = 'stock.warehouse'
        sam_type_id = fields.Many2one('stock.picking.type', 'Stock After Manufacturing Operation Type', check_company=True)