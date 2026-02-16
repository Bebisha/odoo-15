from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class SPurchase(models.TransientModel):
    _name = "outstanding.po.creation"
    _description = "PO from SO"

    @api.model
    def get_default_outstanding(self):
        # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)             
        return self.env['sales.outstanding.summary'].browse(self._context.get('active_ids', [])).ids

    so_ids = fields.Many2many('sales.outstanding.summary', default=get_default_outstanding)
    vendor_id = fields.Many2one('res.partner', required=True)
    line_ids = fields.One2many('outstanding.po.creation.line', 'so_po_id')

    def create_draft_po(self):
        po_lines = []
        for rec in self.line_ids:
            po_lines.append((0, 0, {'product_id': rec.product_id.id, 'product_qty': rec.quantity,
                                    'price_unit': rec.purchase_rate}))
        po_vals = {
            'partner_id': self.vendor_id.id,
            'order_line':po_lines,
        }
        po = self.env['purchase.order'].sudo().create(po_vals)
        # for so in sale_orders:
        #     so.po_created = True
        #     so.po_ref = po.id
        return {
            'name': _('PO'),
            'view_mode': 'form',
            'res_model': 'purchase.order',
            'view_id': self.sudo().env.ref('purchase.purchase_order_form').id,
            'type': 'ir.actions.act_window',
            'res_id': po.id,
        }

    # def _prepare_po_vals(self):
    #     # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
    #     # so_name = []
    #     # for so in sale_orders:
    #     #     so_name.append(so.name)
    #     # origin = ','.join(so_name)
    #     # po_lines = []
    #     for rec in self.line_ids:
    #         # po_lines.append((0, 0, {'product_id':rec.product_id.id,'product_qty':rec.quantity,'price_unit':rec.purchase_rate}))
    #         po_lines.append((0, 0, {'product_id': rec.product_id.id, 'product_qty': rec.quantity,
    #                                 'price_unit': rec.purchase_rate}))
    #     if len(po_lines) == 0:
    #         raise ValidationError(_("No product list found for purchase order creation"))
    #
    #     # company = self.env['res.company'].search([('company_wise', '=', 'fze')])
    #     po_vals = {
    #         'partner_id': self.vendor_id.id,
    #         # 'company_id': company.id if company else False,
    #         # 'sale_ids': [(6, 0, self.so_ids.ids)],
    #         # self.env['sale.order'].browse(self._context.get('active_ids', [])).ids,
    #         'origin': origin,
    #
    #     }
    #     print("PO vals", po_vals)
    #
    #     return po_vals

    @api.onchange('so_ids')
    def so_onchange(self):
        outstanding_orders = self.env['sales.outstanding.summary'].browse(self.so_ids.ids)
        append_list = []
        self.line_ids = False
        for order in outstanding_orders:
            append_list.append((0, 0, {'product_id':order.product_id.id,'quantity':1,
                                       'purchase_rate':order.product_id.standard_price}))
        self.line_ids = append_list



class SPurchaseLine(models.TransientModel):
    _name = "outstanding.po.creation.line"

    so_po_id = fields.Many2one('outstanding.po.creation')
    product_id = fields.Many2one('product.product')
    quantity = fields.Float()
    purchase_rate = fields.Float()


