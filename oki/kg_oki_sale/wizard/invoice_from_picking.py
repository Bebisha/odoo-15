

from odoo import api, fields, models, _
from odoo.exceptions import UserError,ValidationError


class SaleInvoiceCreation(models.TransientModel):
    _name = "sale.invoice.creation"
    _description = "Sale invoice Creation"


    @api.model
    def get_default_picking(self):
        # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        return self.env['stock.picking'].browse(self._context.get('active_ids', [])).ids

    picking_ids = fields.Many2many('stock.picking',default=get_default_picking)
    journal_id = fields.Many2one('account.journal', string='Commercial Journal',required="1")

    def create_invoice_from_picking(self):
        picking_orders = self.env['stock.picking'].browse(self.picking_ids.ids)
        partner=[]
        name_list = []
        for picking in picking_orders:
            partner.append(picking.partner_id.id)
            name_list.append(picking.name)
            if picking.ci_created == True:
                raise ValidationError(_('Invoice already created for the delivery %s',picking.name))
            elif picking.picking_type_id.delivery_type == 'local':
                raise ValidationError('Can not create commercial invoice for local Delivery')
            elif picking.state != 'done':
                raise ValidationError('Invoice can be created only after validating')
        result = all(element == partner[0] for element in partner)
        if not result:
            raise ValidationError('Can not create invoice of different customer')
        invoice_line_list = []
        ref_name = ','.join(name_list)
        for picking_id in picking_orders:
            picking_id.ci_created = True
            current_user = self.env.uid
            if picking_id.picking_type_id.code == 'outgoing':
                # customer_journal_id = picking_id.env['ir.config_parameter'].sudo().get_param(
                #     'kg_oki_sale.commercial_journal_id') or False
                # if not customer_journal_id:
                #     raise UserError(_("Please configure the journal for commercial from settings"))
                for move_ids_without_package in picking_id.move_ids_without_package:
                    if move_ids_without_package.quantity_done > 0:
                        vals = (0, 0, {
                            'name': move_ids_without_package.description_picking,
                            'product_id': move_ids_without_package.product_id.id,
                            'price_unit': move_ids_without_package.sale_line_id.price_unit,
                            'account_id': move_ids_without_package.product_id.property_account_income_id.id if move_ids_without_package.product_id.property_account_income_id
                            else move_ids_without_package.product_id.categ_id.property_account_income_categ_id.id,
                            'tax_ids': [(6, 0, [picking_id.company_id.account_sale_tax_id.id])],
                            'quantity': move_ids_without_package.quantity_done,
                            # 'cost': move_ids_without_package.sale_line_id.purchase_price,
                            'sale_discount': move_ids_without_package.sale_line_id.discount,
                            'discount': move_ids_without_package.sale_line_id.discount,
                            'sale_line_ids': [(6, 0, [move_ids_without_package.sale_line_id.id])],
                        })
                        invoice_line_list.append(vals)
        if len(invoice_line_list)>0:
            invoice = picking_id.env['account.move'].create({
                'move_type': 'out_invoice',
                'invoice_origin':ref_name,
                'invoice_user_id': current_user,
                'narration': ref_name,
                'partner_id': picking_orders[0].partner_id.id,
                'currency_id': picking_orders[0].env.user.company_id.currency_id.id,
                'journal_id': self.journal_id.id,
                'payment_reference': ref_name,
                'is_commercial': True,
                'invoice_line_ids': invoice_line_list
            })
            invoice.check_warning()
            invoice.check_limit()
            invoice.check_pdc()
            invoice.invoice_due()
            # invoice.action_post()
            return {
            'name': _('Invoice'),
            'view_mode': 'form',
            'res_model': 'account.move',
            'view_id': self.env.ref('account.view_move_form').id,
            'type': 'ir.actions.act_window',
            'res_id':invoice.id,
            }









