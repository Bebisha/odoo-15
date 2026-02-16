import base64
from datetime import datetime

import xlsxwriter
from six import BytesIO

from odoo import fields, models, api


class KgCrmEstimation(models.Model):
    _name = 'kg.crm.estimation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'CRM Estimation'

    name = fields.Char("Name")
    customer_id = fields.Many2one('res.partner', 'Customer', required=True)
    date = fields.Date('Date')
    scope_of_work = fields.Text(string="Scope of Work")
    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.company.currency_id.id)
    total = fields.Monetary(string='Total',compute='_compute_total', store=True, currency_field='currency_id')
    margin = fields.Float(string='Margin')
    margin_amount = fields.Monetary(string='Margin Amount',compute='_compute_margin_amount', store=True, currency_field='currency_id')
    proposal_cost = fields.Monetary(string='Proposal Cost', compute='_compute_proposal_cost', store=True, currency_field='currency_id')
    lead_id = fields.Many2one('crm.lead', string="Lead", ondelete='cascade')
    estimation_line_ids = fields.One2many('kg.crm.estimation.line', 'estimation_id')
    is_confirmed = fields.Boolean(string='Is Confirmed', default=False)

    @api.depends('estimation_line_ids.cost')
    def _compute_total(self):
        for estimation in self:
            estimation.total = sum(line.cost for line in estimation.estimation_line_ids)

    @api.depends('total', 'margin')
    def _compute_margin_amount(self):
        for estimation in self:
            estimation.margin_amount = estimation.total * (estimation.margin)

    @api.depends('total', 'margin_amount')
    def _compute_proposal_cost(self):
        for estimation in self:
            estimation.proposal_cost = estimation.total + estimation.margin_amount
            print(estimation.proposal_cost,"estimation.proposal_cost")

    def button_confirm(self):
        self.write({'is_confirmed': True})
        return {'type': 'ir.actions.act_window_close'}

    def create_quotation(self):
        print("create_quotation")


class CrmEstimationLine(models.Model):
    _name = 'kg.crm.estimation.line'
    _description = 'CRM Estimation Line'
    _rec_name = 'item_id'

    item_id = fields.Many2one('product.product',string="Item", required=True)
    effort = fields.Float(string="Effort (In Week)")
    cost= fields.Monetary(string='Cost', compute='_compute_cost', store=True, currency_field='currency_id')
    estimation_id = fields.Many2one('kg.crm.estimation')
    currency_id = fields.Many2one('res.currency', related='estimation_id.currency_id', store=True, readonly=True)

    @api.depends('effort')
    def _compute_cost(self):
        config_param_rec = self.env['ir.config_parameter'].sudo()
        per_weak_cost = float(config_param_rec.get_param('kg_crm.per_weak_cost', default=0.0))
        for line in self:
            if per_weak_cost != 0:
                line.cost = per_weak_cost * line.effort
            else:
                line.cost = line.effort


