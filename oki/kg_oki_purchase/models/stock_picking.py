from odoo import models, fields, api, _


class StockTransfer(models.Model):
    _inherit = 'stock.picking'

    boe_id = fields.Many2one('bill.of.entry', string="Bill of Entry")
    so_boe_type = fields.Selection(
        [('internal', 'Internal Transfer'),
         ('import', 'Import'),
         ], string="OUT BOE Type")
    date_done = fields.Datetime('Date of Transfer', copy=False, readonly=True,
                                help="Date at which the transfer has been processed or cancelled.",
                                default=lambda self: fields.Datetime.now())

    so_boe_no = fields.Char('OUT BOE No')
    so_ship_no = fields.Char('OUT Ship Doc NO ')

    po_boe_type = fields.Selection(
        [('internal', 'Internal Transfer'),
         ('import', 'Import'),
         ], string="IN BOE Type")

    po_boe_no = fields.Char('IN BOE No')
    po_ship_no = fields.Char('IN Ship DOC No')

    def open_boe_stock(self):
        return {
            'name': 'BOE',
            'type': 'ir.actions.act_window',
            'res_model': 'boe.wizard',
            'view_mode': 'form',
            'context': {'default_stock_ids': self.ids, 'default_picking_type_code':self.browse(self.ids[0]).picking_type_code },
            'target': 'new',
        }
class StockMove(models.Model):
    _inherit = 'stock.move'
    po_id = fields.Many2one('purchase.order', related='purchase_line_id.order_id',store=True)
    is_used = fields.Boolean(default=False,copy=False)
    kg_partner_id = fields.Many2one('res.partner', string='Partner', compute='_get_so_partner_id')
    so_number = fields.Char(string="So Number")

    def _get_so_partner_id(self):
        for rec in self:
            rec.kg_partner_id = False
            if rec.sale_line_id and rec.sale_line_id.so_partner_id:
                rec.kg_partner_id = rec.sale_line_id.so_partner_id and rec.sale_line_id.so_partner_id.id
                rec.so_number = rec.sale_line_id.order_id.name

