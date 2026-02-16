# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class CustomerAttachments(models.Model):
    _name = 'customer.attachment'
    _description = 'Customer attachment options'

    name = fields.Char()

    customer_attachment_id = fields.Many2many('ir.attachment', 'customer_attach_rel', 'doc_id1', 'attach_id1',
                                             string="Customer Attachment",
                                             help='You can attach the document', copy=False, required=True)

    customer_template_id = fields.Many2one('res.partner')
    exp_date = fields.Date()


class CustomerAttachmentInherit(models.Model):
    _inherit = 'ir.attachment'

    customer_attach_rel = fields.Many2many('res.partner', 'customer_attachment_id', 'attach_id1', 'doc_id1',
                                  string="Attachment", invisible=1)


class CustomerInh(models.Model):
    _inherit = 'res.partner'

    customer_attachment = fields.One2many('customer.attachment', 'customer_template_id')

