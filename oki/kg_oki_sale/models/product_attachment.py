# -*- coding: utf-8 -*-

from odoo import models, fields, api,_


class ProductAttachments(models.Model):
	_name = 'product.template.attachment'
	_description = 'Product attachment options'


	name = fields.Char()
	
	product_attachment_id = fields.Many2many('ir.attachment', 'attach_rel', 'doc_id1', 'attach_id1', string="Product Attachment",
										 help='You can attach the document', copy=False,required=True)

	product_template_id = fields.Many2one('product.template')
	exp_date = fields.Date()




class HrEmployeeAttachment(models.Model):
	_inherit = 'ir.attachment'

	attach_rel = fields.Many2many('product.template', 'product_attachment_id', 'attach_id1', 'doc_id1',
									  string="Attachment", invisible=1)


class ProductTemplateInh(models.Model):
	_inherit = 'product.template'

	attachment = fields.One2many('product.template.attachment','product_template_id')

