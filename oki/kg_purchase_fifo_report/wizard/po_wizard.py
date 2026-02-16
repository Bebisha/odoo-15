from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class CreatePOWizard(models.TransientModel):
    _name = 'create.po.wizard'
    _description = 'Wizard to Create Purchase Order'

    vendor_id = fields.Many2one('res.partner', string='Vendor', domain="[('supplier_rank', '>', 0)]", required=True)
    fifo_ids = fields.Many2many('order.to.process.fifo', string='Orders')

    def action_create_po(self):
        po_lines = []
        for fifo in self.fifo_ids:
            if fifo.required_quantity == 0:
                raise ValidationError(_('Select Purchase required lines only'))
            lots = self.env['stock.production.lot'].search([('product_id', '=', fifo.product_name.id),('product_qty','>',0.0)], order="id asc")
            qty_dynamic = fifo.on_hand_quantity
            for lot in lots:
                if lot.product_qty > 0:
                    keep = self.env['po.lot.keep'].search([('lot_id', '=', lot.id)])
                    used_qty = sum(keep.mapped('qty'))
                    lot_remain = (lot.product_qty - used_qty) if (lot.product_qty - used_qty) > 0 else 0
                    keep =self.env['po.lot.keep'].create({'product_id':lot.product_id.id,'lot_id':lot.id,'sale_id':fifo.sale_order_id.id,'qty': qty_dynamic if qty_dynamic < lot_remain else lot_remain})
                    if qty_dynamic > lot_remain:
                        qty_dynamic = qty_dynamic -lot_remain
                    else:
                        qty_dynamic = 0
            po_lines.append((0, 0, {
                'product_id': fifo.product_name.id,
                'product_qty': fifo.required_quantity,
                'price_unit': fifo.product_name.standard_price,
            }))
        purchase_order = self.env['purchase.order'].create({
            'partner_id': self.vendor_id.id,
            'order_line': po_lines
        })
        sale_orders = self.fifo_ids.mapped('sale_order_id')
        sale_orders.write({'is_po_created': True})
        self.fifo_ids.unlink()
        return {
            'name': _('PO'),
            'view_mode': 'form',
            'res_model': 'purchase.order',
            'view_id': self.env.ref('purchase.purchase_order_form').id,
            'type': 'ir.actions.act_window',
            'res_id': purchase_order.id,
        }
