# -*- coding: utf-8 -*-

from odoo import fields, models


class Settings(models.TransientModel):
    _inherit = 'res.config.settings'
    commercial_journal_id = fields.Many2one('account.journal', string='Commercial Journal',
                                          config_parameter='kg_oki_sale.commercial_journal_id')

