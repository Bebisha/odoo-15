
from odoo import models, fields, api,_
from odoo.exceptions import UserError
from datetime import date, datetime


class SalemanTarget(models.Model):
    _name = "salesman.target"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'sales_person_id'

    @api.model
    def year_selection(self):
        year = 2020  # replace 2000 with your a start year
        year_list = []
        while year != 2051:  # replace 2030 with your end year
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    def get_year(self):
        return str(datetime.now().year)

    year = fields.Selection(
    year_selection,
    string="Year",
    default=get_year,
    )
    sales_person_id = fields.Many2one('res.users')
    grand_total = fields.Float()
    q1_target = fields.Float()
    q2_target = fields.Float()
    q3_target = fields.Float()
    q4_target = fields.Float()
    company_id = fields.Many2one('res.company', 'Company', required=True, index=True, default=lambda self: self.env.company)
    brand_id = fields.Many2many('product.manufacturer')

    @api.onchange('q1_target','q2_target','q3_target','q4_target')
    def get_grand_total(self):
        self.grand_total = self.q1_target + self.q2_target + self.q3_target + self.q4_target