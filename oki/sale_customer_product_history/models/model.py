# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2021-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################

from odoo import api, models, fields


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'



    date = fields.Date(string='Invoice Date')

    def get_product_history_data(self):
        values = []
        customer_id = self.order_id.partner_id
        customer_order = self.env['sale.order'].search(
            [('partner_id', '=', customer_id.id), ('state', 'in', ('sale','approved', 'done'))])
        for order in customer_order:
            for line in order.order_line:
                if line.qty_invoiced > 0:
                    inv = self.env['account.move.line'].search([('sale_line_ids','=',line.id)])
                    if line.product_id == self.product_id:
                        values.append((0, 0, {'sale_order_id': order.id,
                                              'partner_id': order.partner_id.id,
                                              'history_price': line.price_unit,
                                              'invoice_no':inv.move_id.name,
                                              'history_qty': line.qty_invoiced,
                                              'history_total': (line.price_unit*line.qty_invoiced),
                                              'customer_po_number_history' : order.client_order_ref,
                                              'invoice_date_history' : inv.move_id.invoice_date,
                                              }))
        history_id = self.env['product.sale.order.history'].create({
            'product_id': self.product_id.id,
            'partner_id':self.order_id.partner_id.id,
            'product_sale_history': values
        })

        return {
            'name': 'Customer Product Sales History',
            'view_mode': 'form',
            'res_model': 'product.sale.order.history',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': history_id.id
        }

class AccountMoveInherit(models.Model):
    _inherit = 'account.move'


    def _create(self, data_list):
        res = super(AccountMoveInherit, self)._create(data_list)
        sale_id = self.env['sale.order'].search([('name', '=',res.picking_id.origin)])
        if sale_id:
            for rec in sale_id.order_line:
                rec.date = res.invoice_date
                rec.update({
                    'date':res.invoice_date
                })
        return res
