from odoo import models, fields, api
from odoo.exceptions import ValidationError


class Manufacturer(models.Model):
    _name = 'product.manufacturer'
    _description = 'Brand'

    name = fields.Char(required=True)
    code = fields.Char(required=True)
