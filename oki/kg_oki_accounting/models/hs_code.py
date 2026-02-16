from odoo import models, fields, api,_
from odoo.exceptions import ValidationError, UserError
from datetime import date,datetime

class HSCode(models.Model):
    _name = 'hs.data'

    name = fields.Char()
    partner_id = fields.Many2one('res.partner')
    invoice_id = fields.Many2one('account.move')
    journal_id = fields.Many2one('account.journal')
    pkl_id = fields.Many2one('pkl.data')
    picking_reference = fields.Char()
    date = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency",default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id, string='Company')
    payment_term_id = fields.Many2one('account.payment.term')
    state= fields.Selection([('draft','Draft'),('confirmed','Confirmed')],default='draft')
    total_pkg = fields.Float(compute='get_total')
    total_weight= fields.Float(compute='get_total')
    total_value = fields.Float(compute='get_total')
    total_qty= fields.Float(compute='get_total')
    line_ids = fields.One2many('hs.data.line','hs_id')

    @api.depends('line_ids.no_of_pkg','line_ids.total_weight','line_ids.value_aed','line_ids.total_qty')
    def get_total(self):
        pkg = 0
        total_weight = 0
        tot_aed = 0
        tot_qty = 0
        for line in self.line_ids:
            pkg += line.no_of_pkg
            total_weight += line.total_weight
            tot_aed += line.value_aed
            tot_qty += line.total_qty
        self.total_pkg = pkg
        self.total_weight = total_weight
        self.total_value= tot_aed
        self.total_qty = tot_qty


    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('hs.data') or 'New'
        result = super(HSCode, self).create(vals)
        return result


    def action_confirm(self):
        self.state = 'confirmed'


class PKLLine(models.Model):
    _name = 'hs.data.line'

    hs_id = fields.Many2one('hs.data')
    pkl_line_id = fields.Many2one('pkl.data.line')
    category = fields.Char()
    # product_id = fields.Many2one('product.product')
    hs_code = fields.Char()
    coo = fields.Char()
    no_of_pkg = fields.Float()
    total_weight = fields.Float()
    currency_id= fields.Many2one('res.currency')
    value_aed = fields.Float()
    total_qty = fields.Float()
    lot_id = fields.Many2one('stock.production.lot')
    boe_id = fields.Many2one('bill.of.entry')


