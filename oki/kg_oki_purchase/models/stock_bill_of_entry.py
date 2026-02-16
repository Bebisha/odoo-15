from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StockBillOfMaterial(models.Model):
    _name = 'stock.bill.of.entry'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'complete_name'

    boe_id = fields.Many2one('bill.of.entry', 'BOE', tracking=True, domain="[('company_id', '=', company_id)]")
    name = fields.Char(related='boe_id.name', tracking=True)
    complete_name = fields.Char('Complete Name', compute='comp_name', store=True)
    product_id = fields.Many2one('product.product', 'Product', tracking=True)
    quantity = fields.Float('Quantity', tracking=True)
    uom_id = fields.Many2one('uom.uom', 'Unit', tracking=True)
    boe_type = fields.Selection([('local', 'Local'), ('import', 'Import'), ('b2b', 'Back to Back')],
                                'Bill of Entry Type', related='boe_id.boe_type', tracking=True)
    all_stock = fields.One2many('stock.move.line', 'stock_boe_id', 'All Stock', tracking=True)
    company_id = fields.Many2one('res.company', 'Company', required=True, index=True,
                                 default=lambda self: self.env.company, tracking=True)
    cost = fields.Float('Cost', index=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', domain="[('company_id', '=', company_id)]",
                                   tracking=True)

    @api.depends('boe_id', 'name')
    def comp_name(self):
        for rec in self:
            if rec.boe_id:
                rec.complete_name = rec.name + '-' + str(rec.boe_id.be_date)
            else:
                rec.complete_name = rec.name

    def find_reserved_stock(self):
        related_recordset = self.all_stock.filtered(lambda x: x.state == 'assigned')
        if related_recordset:
            self.reserved_stock = related_recordset.ids
        else:
            self.reserved_stock = False

    reserved_stock = fields.One2many('stock.move.line', 'stock_boe_id', 'Reserved Stock', compute='find_reserved_stock')

    # def name_get(self):
    #     result = []
    #     for boe in self:
    #         name = boe.name
    #         if boe.boe_id and boe.quantity:
    #           name = boe.name + " : " + str(boe.quantity)
    #         result.append((boe.id, name))
    #     return result

    def name_get(self):
        result = []
        for boe in self:
            related_recordset = self.all_stock.filtered(
                lambda
                    x: x.state == 'assigned' and x.product_id.id == boe.product_id.id and x.stock_boe_id.id == boe.id)
            reserved_quantity = sum(related_recordset.mapped('product_uom_qty'))
            print("reserved_quantity", reserved_quantity)
            sale_order_line = self.env['sale.order.line'].search(
                [('order_id.state', 'in', ['draft', 'sent', 'waiting']), ('product_id', '=', boe.product_id.id)])
            sale_order_quantity = sum(sale_order_line.mapped('product_uom_qty'))
            print("sale_order_quantity", sale_order_quantity)
            total_reserved = reserved_quantity + sale_order_quantity
            name = boe.name
            if boe.boe_id and boe.quantity > 0:
                boe_quantity = int(boe.quantity) - int(total_reserved)
                if boe.complete_name != False:
                    name = boe.complete_name + " : " + str(boe_quantity)
            else:
                if boe.complete_name != False:
                    name = boe.complete_name + " : " + str(0)
            result.append((boe.id, name))
        return result
