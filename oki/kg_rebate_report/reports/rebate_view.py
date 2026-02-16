# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo import tools
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

class RebateDetails(models.Model):
    _name = "rebate.report.details"
    # _auto = False

    partner_id = fields.Many2one('res.partner', 'Customer', readonly=True)
    name = fields.Char()
    quarter = fields.Char()
    target = fields.Float()
    sale = fields.Float()
    sale_per = fields.Float()
    rebate_per = fields.Float()
    difference = fields.Float()
    rebate = fields.Float()

    q1_quarter = fields.Char()
    q1_target = fields.Float()
    q1_sale = fields.Float()
    q1_sale_per = fields.Float()
    q1_rebate_per = fields.Float()
    q1_difference = fields.Float()
    q1_rebate = fields.Float()

    q2_quarter = fields.Char()
    q2_target = fields.Float()
    q2_sale = fields.Float()
    q2_sale_per = fields.Float()
    q2_rebate_per = fields.Float()
    q2_difference = fields.Float()
    q2_rebate = fields.Float()

    q3_quarter = fields.Char()
    q3_target = fields.Float()
    q3_sale = fields.Float()
    q3_sale_per = fields.Float()
    q3_rebate_per = fields.Float()
    q3_difference = fields.Float()
    q3_rebate = fields.Float()

    q4_quarter = fields.Char()
    q4_target = fields.Float()
    q4_sale = fields.Float()
    q4_sale_per = fields.Float()
    q4_rebate_per = fields.Float()
    q4_difference = fields.Float()
    q4_rebate = fields.Float()



