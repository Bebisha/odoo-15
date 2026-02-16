
from odoo import models, fields, api,_
from odoo.exceptions import UserError


class ResCompany(models.Model):
    _inherit = "res.company"

    exclude_tax = fields.Boolean(default=False)
    fax = fields.Char()

    doc_attachment_id = fields.Many2many('ir.attachment', 'attach_rel1', 'doc_id2', 'attach_id2', string="Document Attachment",
                                         help='You can attach the document', copy=False,required=True)
    lic_no = fields.Char()



class DocAttachment(models.Model):
    _inherit = 'ir.attachment'

    attach_rel1 = fields.Many2many('res.company', 'doc_attachment_id', 'attach_id2', 'doc_id2',
                                      string="Attachment", invisible=1)