from odoo import models, fields


class KGResPartner(models.Model):
    _inherit = 'res.partner'

    is_ors = fields.Boolean(string='Is ORS')

class KGSalesCompareView(models.Model):
    _name = 'sales.comparison.view'
    _description = "Sales Comparison View"

    name = fields.Char(string="Reference")
    date = fields.Date(string="Date")
    sales_price = fields.Float(string="Sales")
    cost = fields.Float(string="Cost")
    profit = fields.Float(string="Profit")
    profit_percentage = fields.Float(string="Profit %")
    is_total = fields.Boolean(default=False)

    cur_year = fields.datetime.now().year

    sales_cur = fields.Float(string='Sales ' + str(cur_year))
    cost_cur = fields.Float(string='Cost ' + str(cur_year))
    profit_cur = fields.Float(string='Profit ' + str(cur_year))
    profit_percentage_cur = fields.Float(string='Profit % ' + str(cur_year))

    sales_prev = fields.Float(string='Sales ' + str(cur_year - 1))
    cost_prev = fields.Float(string='Cost ' + str(cur_year - 1))
    profit_prev = fields.Float(string='Profit ' + str(cur_year - 1))
    profit_percentage_prev = fields.Float(string='Profit % ' + str(cur_year - 1))

    sales_two_yrs_prior = fields.Float(string='Sales ' + str(cur_year - 2))
    cost_two_yrs_prior = fields.Float(string='Cost ' + str(cur_year - 2))
    profit_two_yrs_prior = fields.Float(string='Profit ' + str(cur_year - 2))
    profit_percentage_two_yrs_prior = fields.Float(string='Profit % ' + str(cur_year - 2))
