# Copyright (C) Softhealer Technologies.
from odoo import fields, models



class ResCompany(models.Model):
    _inherit = 'res.company'

    service_charge_account_id = fields.Many2one(
        'account.account', string="Service Charges account")

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    service_charge_account_id = fields.Many2one('account.account', string="Service Charges account",
                                   related='company_id.service_charge_account_id', readonly=False)