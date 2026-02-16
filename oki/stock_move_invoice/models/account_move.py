# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    picking_id = fields.Many2one('stock.picking', string='Picking')
    invoice_id = fields.Many2one('account.move',help="for linking expense with invoice")
    is_commercial = fields.Boolean(defult=False)
    attention_id = fields.Many2one('res.partner')
    sale_id = fields.Many2one('sale.order')

    def action_post(self):
        """Updating invoice qty in sale"""
        res = super(AccountMove, self).action_post()
        if self.move_type == 'out_invoice' and self.picking_id and 'S00' in self.picking_id.origin:
            sale_order = self.env['sale.order'].search([('name','=',self.picking_id.origin)])
            for line in self.invoice_line_ids:
                for so_line in sale_order.order_line :
                    if so_line.product_id == line.product_id:
                        so_line.update({'qty_invoiced':line.quantity})
        return res

    def action_expenses(self):
        expense = self.env['account.move'].search([('invoice_id','=',self.id)])
        print(expense)
        if len(expense) == 1:
            return {
                'name': 'Expenses',
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'account.move',
                'target': 'current',
                'res_id':expense.id,
            }
        else:
            return {
                'name': 'Expenses',
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'account.move',
                'context': {'default_move_type': 'in_invoice','default_invoice_id':self.id},
                'target': 'current',
            }



class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    hs_code = fields.Char()
    coo = fields.Char()