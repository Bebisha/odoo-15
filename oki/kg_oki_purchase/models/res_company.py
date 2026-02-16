from odoo import models, fields, api, _


class ResCompany(models.Model):
    _inherit = 'res.company'

    company_wise = fields.Selection([('llc', 'LLC'), ('fze', 'FZE')], string="Company")


# class ResPartner(models.Model):
#     _inherit = 'res.partner'

    # company_wise = fields.Selection(related='company_id.company_wise')
