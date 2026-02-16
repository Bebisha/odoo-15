from odoo import models, fields, api, _
from odoo.exceptions import UserError,ValidationError
from datetime import datetime

class RebateConf(models.Model):
    _name = 'rebate.conf'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    # _rec_name = 'seq_name'

    name = fields.Char()
    # seq_name = fields.Char()
    partner_id = fields.Many2one('res.partner')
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
    date_start = fields.Date()
    date_end = fields.Date()
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company.id)
    currency_id = fields.Many2one(related="company_id.currency_id", string='Currency', readonly=False)
    rebate_line_ids = fields.One2many('rebate.conf.line','rebate_id')
    state = fields.Selection([('draft','Draft'),('confirmed','Confirmed'),('closed','Closed')],default='draft')

    @api.onchange('year')
    def get_start_end_year(self):
        if self.year:
            date_start = '01-01-' + str(self.year)
            date_end = '31-12-' + str(self.year)
            self.date_start = datetime.strptime(date_start, '%d-%m-%Y')
            self.date_end = datetime.strptime(date_end, '%d-%m-%Y')
    # @api.model
    # def create(self, vals):
    #     if not vals.get('seq_name') or vals['name'] == _('New'):
    #         vals['seq_name'] = self.env['ir.sequence'].next_by_code('rebate.conf') or _('New')
    #     return super(RebateConf, self).create(vals)

    def action_confirm(self):
        self.state = 'confirmed'

    def action_close(self):
        self.state = 'closed'

class RebateConfInh(models.Model):
    _name = 'rebate.conf.line'

    name = fields.Char()
    rebate_id = fields.Many2one('rebate.conf')
    brand_selection=fields.Selection([('equal_to','Include Selected Brands'),('not_equal','Exclude Selected Brands')])
    brand_id = fields.Many2many('product.manufacturer')
    min_margin = fields.Float()
    jan_per = fields.Float(default='33.50')
    feb_per = fields.Float(default='33')
    mar_per = fields.Float(default='33.50')
    apr_per = fields.Float(default='33.50')
    may_per = fields.Float(default='33')
    june_per = fields.Float(default='33.50')
    july_per = fields.Float(default='33.50')
    agst_per = fields.Float(default='33')
    sep_per = fields.Float(default='33.50')
    oct_per = fields.Float(default='33.50')
    nov_per = fields.Float(default='33')
    dec_per = fields.Float(default='33.50')
    jan_amt = fields.Float(string="Jan",compute='_get_monthy_target')
    feb_amt = fields.Float(string="Feb",compute='_get_monthy_target')
    mar_amt = fields.Float(string="March",compute='_get_monthy_target')
    apr_amt = fields.Float(string="Apr",compute='_get_monthy_target')
    may_amt = fields.Float(string="May",compute='_get_monthy_target')
    june_amt = fields.Float(string="June",compute='_get_monthy_target')
    july_amt = fields.Float(string="July",compute='_get_monthy_target')
    agst_amt = fields.Float(string="Agst",compute='_get_monthy_target')
    sep_amt = fields.Float(string="Sep",compute='_get_monthy_target')
    oct_amt = fields.Float(string="Oct",compute='_get_monthy_target')
    nov_amt = fields.Float(string="Nov",compute='_get_monthy_target')
    dec_amt = fields.Float(string="Dec",compute='_get_monthy_target')
    total_amount = fields.Float()
    q1_rebate_per = fields.Float()
    q2_rebate_per = fields.Float()
    q3_rebate_per = fields.Float()
    q4_rebate_per = fields.Float()
    q1_total_amt = fields.Float()
    q2_total_amt = fields.Float()
    q3_total_amt = fields.Float()
    q4_total_amt = fields.Float()
    anl_rebate_per = fields.Float()
    anl_total_amt = fields.Float()

    @api.constrains('jan_per','feb_per','mar_per','apr_per','may_per','june_per','july_per','agst_per','sep_per','oct_per','nov_per','dec_per')
    def q1_onchange(self):
        for rec in self:
            if float(rec.jan_per+rec.feb_per+rec.mar_per) != 100.0:
                raise UserError('Quarter 1 total percenatge should be 100')
            elif float(rec.apr_per+rec.may_per+rec.june_per) != 100.0:
                raise UserError('Quarter 2 total percenatge should be 100')
            elif float(rec.july_per+rec.agst_per+rec.sep_per) != 100.0:
                raise UserError('Quarter 3 total percenatge should be 100')
            elif float(rec.oct_per+rec.nov_per+rec.dec_per) != 100.0:
                raise UserError('Quarter 4 total percenatge should be 100')

    @api.depends('total_amount','jan_per','feb_per','mar_per','apr_per','may_per','june_per','july_per','agst_per','sep_per','oct_per','nov_per','dec_per')
    def _get_monthy_target(self):
        for rec in self:
            print("rec.total_amount",rec.total_amount)
            if rec.total_amount > 0.00:
                qtr_amount = (25/100)*rec.total_amount
                rec.jan_amt = (rec.jan_per/100)*qtr_amount
                rec.feb_amt = (rec.feb_per/100)*qtr_amount
                rec.mar_amt = (rec.mar_per/100)*qtr_amount
                rec.apr_amt = (rec.apr_per/100)*qtr_amount
                rec.may_amt = (rec.may_per/100)*qtr_amount
                rec.june_amt = (rec.june_per/100)*qtr_amount
                rec.july_amt = (rec.july_per/100)*qtr_amount
                rec.agst_amt = (rec.agst_per/100)*qtr_amount
                rec.sep_amt = (rec.sep_per/100)*qtr_amount
                rec.oct_amt = (rec.oct_per/100)*qtr_amount
                rec.nov_amt = (rec.nov_per/100)*qtr_amount
                rec.dec_amt = (rec.dec_per/100)*qtr_amount
                rec.q1_total_amt = rec.jan_amt+rec.feb_amt+rec.mar_amt
                rec.q2_total_amt = rec.apr_amt+rec.may_amt+rec.june_amt
                rec.q3_total_amt = rec.july_amt+rec.agst_amt+rec.sep_amt
                rec.q4_total_amt = rec.oct_amt+rec.nov_amt+rec.dec_amt
                rec.anl_total_amt = rec.total_amount
            else:
                rec.jan_amt = 0.00
                rec.feb_amt = 0.00
                rec.mar_amt = 0.00
                rec.apr_amt = 0.00
                rec.may_amt = 0.00
                rec.june_amt = 0.00
                rec.july_amt = 0.00
                rec.agst_amt = 0.00
                rec.sep_amt = 0.00
                rec.oct_amt = 0.00
                rec.nov_amt = 0.00
                rec.dec_amt = 0.00
                rec.q1_total_amt =0.00
                rec.q2_total_amt = 0.00
                rec.q3_total_amt = 0.00
                rec.q4_total_amt = 0.00

    # @api.onchange('brand_dtls')
    # def onchange_brand(self):
    #     for rec in self:
    #         if rec.brand_dtls:
    #             for line in rec.rebate_id.rebate_line_ids:
    #                 if rec.brand_dtls == line.brand_dtls and rec.id != line.id:
    #                     rec.brand_dtls = False
    #                     raise ValidationError('Already selected this brand')


    # def action_confirm(self):
    #     print("iiiiiiiiiiiii",self.rebate_id.id)
    #     return {
    #         'view_type': 'form',
    #         'view_mode': 'form',
    #         'res_model': 'rebate.conf',
    #         'res_id': self.rebate_id.id,
    #         'view_id': False,
    #         'type': 'ir.actions.act_window',
    #     }



