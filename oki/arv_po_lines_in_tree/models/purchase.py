# -*- coding: utf-8 -*-
from odoo import models, api


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order'

    @api.model
    def get_po_lines(self, po_id):
        purchase_id = self.env['purchase.order'].browse(int(po_id))
        datas = []
        if purchase_id and purchase_id.order_line:
            for rec in purchase_id.order_line:
                datas.append(
                    {'product_id': rec.product_id.name, 'description': rec.name,
                     'quantity': rec.product_qty, 'price_unit': rec.price_unit,
                     'tax': rec.price_tax, 'subtotal': rec.price_subtotal,
                     'price_total': rec.price_total})
        return datas
