# -*- coding: utf-8 -*-

from odoo import models, fields


class SaleAttachments(models.Model):
    _name = 'sale.order.attachment'
    _description = 'Sale attachment options'

    name = fields.Char()

    sale_attachment_id = fields.Many2many('ir.attachment', 'attach_sale', 'doc_id1', 'attach_id1',
                                             string="Sale Attachment",
                                             help='You can attach the document', copy=False, required=True)

    sale_order_id_attachment = fields.Many2one('sale.order')
    exp_date = fields.Date()


class SaleOrderAttachment(models.Model):
    _inherit = 'ir.attachment'

    attach_sale = fields.Many2many('sale.order', 'sale_attachment_id', 'attach_id1', 'doc_id1',
                                  string="Attachment", invisible=1)


class SaleOrderInh(models.Model):
    _inherit = 'sale.order'

    sale_attachment = fields.One2many('sale.order.attachment', 'sale_order_id_attachment')

