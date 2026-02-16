import re

from odoo import api, fields, models, tools
from odoo.exceptions import UserError
from odoo.osv.expression import AND, expression

class PurchaseAnalysisReport(models.Model):
    _inherit = 'purchase.report'

    part_no = fields.Char()
    desc = fields.Char()
    remaining_qty = fields.Float()
    price_unit = fields.Float()
    eta = fields.Date()
    # ship_date = fields.Date()
    rep_total_price = fields.Float(string="Untaxed Total")

    def _select(self):
        res = super(PurchaseAnalysisReport,self)._select()
        select_str = res + """, t.default_code AS part_no,t.name as desc,l.shipment_remaing_qty as remaining_qty,l.price_unit as price_unit,l.date_planned as eta
        ,(sum(l.product_qty * l.price_unit) / COALESCE(po.currency_rate, 1.0))::decimal(16,2) * currency_table.rate as rep_total_price"""
        return select_str

    def _group_by(self):
        res = super(PurchaseAnalysisReport, self)._group_by()
        group_str = res +""", t.default_code ,t.name,l.shipment_remaing_qty,l.price_unit,l.date_planned"""
        return group_str
