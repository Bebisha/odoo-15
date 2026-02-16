from odoo import models, fields, api,_
from odoo.exceptions import ValidationError, UserError
from datetime import date,datetime

class PKL(models.Model):
    _name = 'pkl.data'

    name = fields.Char()
    partner_id = fields.Many2one('res.partner')
    invoice_id = fields.Many2one('account.move')
    journal_id = fields.Many2one('account.journal')
    picking_reference = fields.Char()
    date = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency")
    company_id = fields.Many2one(comodel_name='res.company', string='Company')
    payment_term_id = fields.Many2one('account.payment.term')
    state= fields.Selection([('draft','Draft'),('confirmed','Confirmed')],default='draft')
    total_pkg = fields.Float(compute='get_total')
    total_weight= fields.Float(compute='get_total')
    line_ids = fields.One2many('pkl.data.line','pkl_id')
    is_hs_created = fields.Boolean(default=False)

    @api.depends('line_ids.no_of_pkg','line_ids.total_weight')
    def get_total(self):
        pkg = 0
        total_weight = 0
        for line in self.line_ids:
            pkg += line.no_of_pkg
            total_weight += line.total_weight
        self.total_pkg = pkg
        self.total_weight = total_weight

    def action_create_hs_code(self):
        line_data=[]
        for rec in self.line_ids:
            line_data.append((0, 0, {'category': rec.category,
                                        'hs_code': rec.hs_code,
                                        'category': rec.category,
                                        'coo': rec.coo,
                                        'no_of_pkg': rec.no_of_pkg,
                                        'total_weight':rec.total_weight,
                                        'pkl_line_id':rec.id}))
        hs_id = self.env['hs.data'].create({'pkl_id':self.id,'date':self.date,'partner_id':self.partner_id.id,'invoice_id':self.invoice_id.id,'journal_id':self.journal_id.id,'picking_reference':self.picking_reference,'currency_id':self.currency_id.id,'company_id':self.company_id.id,'line_ids':line_data})
        self.is_hs_created = True
        return {
            'name': 'HS Code',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'hs.data',
            'target': 'current',
            'res_id': hs_id.id,
        }

        # print("jjjjjjjjjjjjjjjjjj")

    def view_hs_code(self):
        hs = self.env['hs.data'].search([('pkl_id', '=', self.id)])
        print(hs)
        if len(hs) == 1:
            return {
                'name': 'HS CODE',
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'hs.data',
                'target': 'current',
                'res_id': hs.id,
            }

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('pkl.data') or 'New'
        result = super(PKL, self).create(vals)
        result.invoice_id.pkl_id = result.id
        return result


    def action_confirm(self):
        self.state = 'confirmed'


class PKLLine(models.Model):
    _name = 'pkl.data.line'

    pkl_id = fields.Many2one('pkl.data')
    # product_id = fields.Many2one('product.product')
    category = fields.Char()
    hs_code = fields.Char()
    coo = fields.Char()
    no_of_pkg = fields.Float()
    total_weight = fields.Float()


