from odoo import models, fields, api,_
import json
from ast import literal_eval
from odoo.exceptions import AccessError, UserError, ValidationError

class kg_oki_sale(models.Model):
	_inherit = 'sale.order'

	invoice_pick_ids = fields.Many2many("account.move", string='Invoices', copy=False)
	picking_in_count = fields.Integer(compute='_get_inv_count')

	def _get_inv_count(self):
		self.picking_in_count = len(self.invoice_pick_ids)


	def action_view_invoice(self):
		"""overrided to change the invoice reference to new field"""
		print("ininink")
		invoices = self.mapped('invoice_pick_ids')
		action = self.env["ir.actions.actions"]._for_xml_id("account.action_move_out_invoice_type")
		if len(invoices) > 1:
			action['domain'] = [('id', 'in', invoices.ids)]
		elif len(invoices) == 1:
			form_view = [(self.env.ref('account.view_move_form').id, 'form')]
			if 'views' in action:
				action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
			else:
				action['views'] = form_view
			action['res_id'] = invoices.id
		else:
			action = {'type': 'ir.actions.act_window_close'}

		context = {
			'default_move_type': 'out_invoice',
		}
		if len(self) == 1:
			context.update({
				'default_partner_id': self.partner_id.id,
				'default_partner_shipping_id': self.partner_shipping_id.id,
				'default_invoice_payment_term_id': self.payment_term_id.id or self.partner_id.property_payment_term_id.id or
												   self.env['account.move'].default_get(
													   ['invoice_payment_term_id']).get('invoice_payment_term_id'),
				'default_invoice_origin': self.name,
				'default_user_id': self.user_id.id,
			})
		action['context'] = context
		return action