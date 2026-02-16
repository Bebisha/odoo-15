#############################################################################

from odoo import fields, models


class AccountInvoiceReport(models.Model):
    _inherit = 'account.invoice.report'

    brand_id = fields.Many2one('product.manufacturer')
    country_of_origin = fields.Many2one('res.country')
    dg_non_dg = fields.Selection([('DG', 'DG'), ('NON_DG', 'NON DG')])
    margin_perc = fields.Float('Margin%')
    unit_price = fields.Float("Unit price")
    state_id = fields.Many2one('res.country.state')
    city = fields.Char()

    

    def _select(self):
        res = super(AccountInvoiceReport,self)._select()
        select_str = res + """, template.brand_id as brand_id, template.country_of_origin AS country_of_origin,template.dg_non_dg AS dg_non_dg,line.margin_percentage_st as margin_perc,line.price_unit as unit_price,partner.state_id as state_id,partner.city as city"""
        return select_str