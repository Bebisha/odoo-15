from odoo import models, fields, api,_
from odoo.exceptions import ValidationError, UserError

class kg_oki_budget(models.Model):
	_inherit = 'crossovered.budget'

	main_budget = fields.Many2one('crossovered.budget')
	created_editable = fields.Boolean(default=False,copy=False)
	budget_id = fields.Many2one('crossovered.budget')

	def action_create_editable_copy(self):
		"""create a duplicate record"""
		for rec in self:
			new_record = rec.copy()
			new_record.main_budget = rec.id
			new_record.name = new_record.name + '-Editable'		
			new_record.state = 'draft'
			new_record.created_editable = True
			rec.created_editable = True


	def action_view_editable_budget(self):
		editable = self.env['crossovered.budget'].search([('main_budget','=',self.id)])
		return {
		'name': _('Editable Budget'),
		'view_mode': 'form',
		'res_model': 'crossovered.budget',
		'view_id': self.env.ref('account_budget.crossovered_budget_view_form').id,
		'type': 'ir.actions.act_window',
		'res_id':editable.id,
		}

	@api.onchange('budget_id')
	def onchange_budget(self):
		details_list = []
		self.crossovered_budget_line = False
		for rec in self.budget_id.crossovered_budget_line:
			details_list.append((0, 0, {'general_budget_id':rec.general_budget_id.id,'analytic_account_id':rec.analytic_account_id.id,'currency_id':rec.currency_id.id,'previous_budget_amount':rec.planned_amount,'practical_amount':rec.practical_amount,'theoritical_amount':rec.theoritical_amount}))			
		self.crossovered_budget_line = details_list	




class kg_oki_budget_Lines(models.Model):
	_inherit = 'crossovered.budget.lines'

	previous_budget_amount = fields.Float()
	percentage_change = fields.Float(string="Percentage")

	@api.onchange('percentage_change')
	def onchange_percentage_change(self):
		if self.percentage_change and self.previous_budget_amount != 0.00:
			perc_amt = self.percentage_change*self.previous_budget_amount
			print("self.percentage_change------->>",self.percentage_change)
			print("perc_amt----------->>>",perc_amt)
			self.planned_amount = self.previous_budget_amount + perc_amt 

