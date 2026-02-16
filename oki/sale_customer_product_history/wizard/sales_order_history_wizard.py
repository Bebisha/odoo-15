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

from odoo import models, fields, api


class ProductSaleHistoryWizard(models.TransientModel):
    _name = 'product.sale.order.history'
    _rec_name = 'product_id'

    product_sale_history = fields.One2many('product.sale.history.line',
                                           'order_line_id',
                                           string='Product Sale Price History',
                                           help="shows the product sale history of the customer")
    product_id = fields.Many2one('product.product', string="Product:")
    partner_id = fields.Many2one('res.partner','Customer')


class SalesPriceHistory(models.TransientModel):
    _name = 'product.sale.history.line'
    _rec_name = 'sale_order_id'

    @api.depends('sale_order_id')
    def _compute_purchase_line(self):
        for data in self:
            print('sale', data.sale_order_id)
            rec =  self.env['purchase.order.line'].search([('order_id.origin','=', data.sale_order_id.name),('product_id','=', data.order_line_id.product_id.id)],limit=1)
            print('rec',rec)
            data.purchase_id = rec.order_id.id

    order_line_id = fields.Many2one('product.sale.order.history')
    partner_id = fields.Many2one('res.partner','Customer')
    customer_po_number_history = fields.Char(string='Customer PO No')
    invoice_date_history = fields.Date(string='Invoice Date')
    sale_order_id = fields.Many2one('sale.order', string="Sale order")
    # purchase_line_id = fields.Many2one('purchase.order',compute=_compute_purchase_line, string='Purchase Order')
    purchase_id = fields.Many2one('purchase.order',compute=_compute_purchase_line, string='Purchase Order')
    history_qty = fields.Float(string='Quantity')
    history_price = fields.Float(string='Unit Price')
    history_total = fields.Float(string='Total')
    invoice_no = fields.Char()

