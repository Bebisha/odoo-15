# -*- coding: utf-8 -*-

from odoo import fields, models



class ResCompanyRes(models.Model):
    _inherit = 'res.company'

    customer_journal_id = fields.Many2one('account.journal', string='Customer Journal')
    vendor_journal_id = fields.Many2one('account.journal', string='Vendor Journal')

class Settings(models.TransientModel):
    _inherit = 'res.config.settings'
    customer_journal_id = fields.Many2one('account.journal', string='Customer Journal',related='company_id.customer_journal_id',readonly=False)
    vendor_journal_id = fields.Many2one('account.journal', string='Vendor Journal',related='company_id.vendor_journal_id',readonly=False)
