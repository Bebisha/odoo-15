from odoo import models, fields, api, _
from odoo.exceptions import UserError,ValidationError
from datetime import datetime

class SuRebateConf(models.Model):
    _name = 'supplier.rebate.conf'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    # _rec_name = 'seq_name'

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

    year = fields.Selection(year_selection,string="Year",default=get_year,)
    name = fields.Char()
    # seq_name = fields.Char()
    partner_id = fields.Many2one('res.partner')
    date_start = fields.Date()
    date_end = fields.Date()
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company.id)
    currency_id = fields.Many2one(related="company_id.currency_id", string='Currency', readonly=False)
    rebate_line_ids = fields.One2many('supplier.rebate.conf.line','rebate_id')
    state = fields.Selection([('draft','Draft'),('confirmed','Confirmed'),('closed','Closed')],default='draft')
    q1_target = fields.Float()
    q2_target = fields.Float()
    q3_target = fields.Float()
    q4_target = fields.Float()
    target = fields.Float()
    achive_per = fields.Float(default=100)
    achive_per_120 = fields.Float(default=120)
    achive_per_130 = fields.Float(default=130)
    achive_amt = fields.Float(compute='_get_achive_amt')
    achive_amt_120 = fields.Float(compute='_get_rebate_amt')
    achive_amt_130 = fields.Float(compute='_get_rebate_amt')

    q1_rebate_per = fields.Float()
    q2_rebate_per = fields.Float()
    q3_rebate_per = fields.Float()
    q4_rebate_per = fields.Float()
    annual_rebate_per = fields.Float()

    @api.depends('achive_per','achive_per_120','achive_per_130','target')
    def _get_achive_amt(self):
        for rec in self:
            if rec.achive_per and rec.target:
                rec.achive_amt = (rec.achive_per/100)*rec.target
            else:
                rec.achive_amt = 0.0
            if rec.achive_per_120 and rec.target:
                rec.achive_amt_120 = (rec.achive_per_120/100)*rec.target
            else:
                rec.achive_amt_120 = 0.0
            if rec.achive_per_130 and rec.target:
                rec.achive_amt_130 = (rec.achive_per_130/100)*rec.target
            else:
                rec.achive_amt_130 = 0.0

    def action_confirm(self):
        self.state = 'confirmed'

    def action_close(self):
        self.state = 'closed'

    @api.onchange('q1_target','q2_target','q3_target','q4_target')
    def get_total_target(self):
        self.target = self.q1_target+self.q2_target+self.q3_target+self.q4_target


class SuRebateConfInh(models.Model):
    _name = 'supplier.rebate.conf.line'

    rebate_id = fields.Many2one('supplier.rebate.conf')
    target= fields.Float(related='rebate_id.target')
    achive_per = fields.Float()
    achive_amt =fields.Float(compute='_get_achive_amt')
    rebate_per = fields.Float()
    rebate_amount = fields.Float(compute='_get_rebate_amt')
    achive_per_120 = fields.Float()
    achive_amt_120 = fields.Float(compute='_get_rebate_amt')
    achive_per_130 = fields.Float()
    achive_amt_130 = fields.Float(compute='_get_rebate_amt')



    @api.depends('achive_per','target')
    def _get_achive_amt(self):
        for rec in self:
            if rec.achive_per and rec.target:
                rec.achive_amt = (rec.achive_per/100)*rec.target
            else:
                rec.achive_amt = 0.0
            if rec.achive_per_120 and rec.target:
                rec.achive_amt_120 = (rec.achive_per_120/100)*rec.target
            else:
                rec.achive_amt_120 = 0.0
            if rec.achive_per_130 and rec.target:
                rec.achive_amt_130 = (rec.achive_per_130/100)*rec.target
            else:
                rec.achive_amt_130 = 0.0


    @api.depends('achive_per','achive_per_120','achive_per_130','target')
    def _get_achive_amt(self):
        for rec in self:
            if rec.achive_per and rec.target:
                rec.achive_amt = (rec.achive_per/100)*rec.target
            else:
                rec.achive_amt = 0.0
            if rec.achive_per_120 and rec.target:
                rec.achive_amt_120 = (rec.achive_per_120/100)*rec.target
            else:
                rec.achive_amt_120 = 0.0
            if rec.achive_per_130 and rec.target:
                rec.achive_amt_130 = (rec.achive_per_130/100)*rec.target
            else:
                rec.achive_amt_130 = 0.0

    @api.depends('achive_amt','rebate_per')
    def _get_rebate_amt(self):
        for rec in self:
            if rec.achive_amt and rec.rebate_per:
                rec.rebate_amount = (rec.rebate_per/100)*rec.achive_amt
            else:
                rec.rebate_amount = 0.0



