from odoo import api, fields, models, _



class SalesmanWiseSummaryView(models.TransientModel):
    """Salesman Wise Summary View."""

    _name = 'salesmanwise.summary.view'
    _description = 'Salesman Summary View'


    user_id = fields.Many2one('res.users', string="Salesman")
    brand_id = fields.Many2one('product.manufacturer', "Brand")
    january_amt = fields.Float("January")
    february_amt = fields.Float("February")
    march_amt = fields.Float("March")
    april_amt = fields.Float("April")
    may_amt = fields.Float("May")
    june_amt = fields.Float("June")
    july_amt = fields.Float("July")
    august_amt = fields.Float("August")
    september_amt = fields.Float("September")
    october_amt = fields.Float("October")
    november_amt = fields.Float("November")
    december_amt = fields.Float("December")
    is_q_one = fields.Boolean("Q1")
    is_q_two = fields.Boolean("Q2")
    is_q_three = fields.Boolean("Q3")
    is_q_four = fields.Boolean("Q4")
    q1_target = fields.Float("Q1 Target")
    q2_target = fields.Float("Q2 Target")
    q3_target = fields.Float("Q3 Target")
    q4_target = fields.Float("Q4 Target")
    q1_actual = fields.Float("Q1 Actual")
    q2_actual = fields.Float("Q2 Actual")
    q3_actual = fields.Float("Q3 Actual")
    q4_actual = fields.Float("Q4 Actual")
    q1_difference = fields.Float("Q1 Difference")
    q2_difference = fields.Float("Q2 Difference")
    q3_difference = fields.Float("Q3 Difference")
    q4_difference = fields.Float("Q4 Difference")
    q1_difference_perc = fields.Float("Q1 Difference %")
    q2_difference_perc = fields.Float("Q2 Difference %")
    q3_difference_perc = fields.Float("Q3 Difference %")
    q4_difference_perc = fields.Float("Q4 Difference %")
    total_diff = fields.Float("Total Difference")
    total_diff_perc = fields.Float("Total Difference %")
    partner_id = fields.Many2one('res.partner', "Partner")
    sales_total = fields.Float("Sales Total")
    sales_return_total = fields.Float("Sales Return Total")
    net_sale = fields.Float("Net Sales")
    margin = fields.Float("Margin")
    perc  = fields.Float("Percentage")
    salesman_id = fields.Many2one('res.partner', string="Salesman")
    month_total = fields.Float("Month Total")

