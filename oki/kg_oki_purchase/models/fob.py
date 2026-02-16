from odoo import models, fields, api, _
from odoo.exceptions import UserError


class FreeonBoard(models.Model):
    _name = 'freeon.board'
    _description = 'Free On Board'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
