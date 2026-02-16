# -*- coding: utf-8 -*-
from odoo import fields, models, api


class AccountMoveUpdateSequence(models.Model):
    _name = 'update.sequence.wizard'
    _description = 'update.sequence.wizard'

    sequence = fields.Char(string='Sequence')
    picking_id = fields.Many2one('stock.picking', 'Picking')

    def action_proceed(self):
        """ button proceed """
        for rec in self:
            rec.picking_id.is_sequence = True
