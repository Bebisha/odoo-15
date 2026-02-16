# -*- coding: utf-8 -*-
from odoo import fields, models


class ShipAddress(models.Model):
    """ creating a master for ship to address """
    _name = "ship.address"
    _rec_name = "name"
    _inherit = 'mail.thread'
    _description = "ship to address"

    name = fields.Char(string="Name")
