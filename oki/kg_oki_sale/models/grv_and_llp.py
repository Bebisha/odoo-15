# -*- coding: utf-8 -*-
from odoo import models, fields, api


class GRVLines(models.Model):
    _name = 'grvn.lines'
    _description = 'GRV'


    date = fields.Date(string='Date')
    grv = fields.Char(string='GRV')
    landed_cost = fields.Float(string='Landed Cost')
    balance_qty = fields.Float(string='Balance Qty')
    sale_id = fields.Many2one('sale.order')


class LastSellingPrice(models.Model):
    _name = 'lspn.lines'
    _description = 'LSPN'


    date = fields.Date(string='Date')
    invoice_no = fields.Char(string='Invoice No')
    qty = fields.Float(string='Quantity')
    unit_price = fields.Float(string='Unit Price')
    sale_id = fields.Many2one('sale.order')

class GRVOptionalLines(models.Model):
    """ To show the grv of optional product details sales """
    _name = 'grv.optional.lines'
    _description = 'grv.optional.lines'

    date = fields.Date(string='Date')
    grv = fields.Char(string='GRV')
    landed_cost = fields.Float(string='Landed Cost')
    balance_qty = fields.Float(string='Balance Qty')
    sale_id = fields.Many2one('sale.order')


class OptionalLastSellingPrice(models.Model):
    """ To show the Last selling price of optional product sales """
    _name = 'lsp.optional.lines'
    _description = 'lsp.optional.lines'

    date = fields.Date(string='Date')
    invoice_no = fields.Char(string='Invoice No')
    qty = fields.Float(string='Quantity')
    unit_price = fields.Float(string='Unit Price')
    sale_id = fields.Many2one('sale.order')