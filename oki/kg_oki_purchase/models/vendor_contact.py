from odoo import models, fields, api
from odoo.exceptions import ValidationError


class VenderContact(models.Model):
    _name = 'vendor.contact'
    _description = 'Contact'

    name = fields.Char(required=True)
    parent_id = fields.Many2one("res.partner", string="Vendor")