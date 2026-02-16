# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from datetime import date


class kg_oki_partner(models.Model):
    _inherit = 'res.partner'

    sale_total = fields.Float(compute='get_sale_total')
    invoice_total = fields.Float(compute='get_invoice_total')
    cust_sequence = fields.Char()
    fax = fields.Char()
    sale_type = fields.Selection([('local', 'Local'), ('export', 'Export')], default='local')

    ship_via = fields.Char(string='Ship Via')
    ship_from = fields.Char(string='Ship From')
    incoterm = fields.Many2one("account.incoterms", string="Incoterm")
    company_id = fields.Many2one('res.company', 'Company', index=True, default=lambda self: self.env.company)

    @api.model
    def create(self, vals):
        """Creating customer sequence"""
        vals['cust_sequence'] = self.env['ir.sequence'].next_by_code('res.partner') or _('New')
        res = super(kg_oki_partner, self).create(vals)
        return res

    pdc_terms = fields.Selection(
        [('mandatory_advance', 'Mandatory Advance'), ('PDC', 'PDC'), ('NET', 'NET'), ('CAD', 'CAD'),
         ('ME CDC', 'ME CDC'),
         ('advance', 'ADVANCE'), ('pdcadv', 'PDCADV'), ('PDC AD', 'PDC AD'), ('ADV', 'ADV')],
        string='PDC Terms')
    number_of_days = fields.Float()

    @api.onchange('number_of_days')
    def get_days_set_days(self):
        self.days_date = date.today()

    def get_sale_total(self):
        for rec in self:
            sale_order_ids = rec.env['sale.order'].sudo().search(
                [('partner_id', '=', rec.id), ('state', 'not in', ('draft', 'cancel'))])
            sale_total = 0
            for sale in sale_order_ids:
                sale_total+=  sale.currency_id._convert(
                    sale.amount_total,
                    self.env.company.currency_id,
                    self.env.company,
                    fields.Date.today()
                )
            # sale_total = sum(sale_order_ids.mapped('amount_total'))
            rec.sale_total = sale_total

    def get_invoice_total(self):
        for rec in self:
            invoice_ids = rec.env['account.move'].sudo().search(
                [('move_type', '=', 'out_invoice'), ('partner_id', '=', rec.id), ('state', '=', 'posted')])
            invoice_total = sum(invoice_ids.mapped('amount_total'))
            rec.invoice_total = invoice_total


class PartnerAcc(models.Model):
    _inherit = 'res.partner.bank'
    iban = fields.Char()


class PartnerAcc(models.Model):
    _inherit = 'res.bank'
    swift_code = fields.Char()
