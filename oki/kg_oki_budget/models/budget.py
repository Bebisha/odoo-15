from odoo import models, fields, api,_
from odoo.exceptions import ValidationError, UserError
import calendar
from datetime import datetime

class BudgetYear(models.Model):
	_name = 'crossovered.budget.year'
	_inherit = ['mail.thread', 'mail.activity.mixin']

	name = fields.Char('Budget Name', required=True, states={'done': [('readonly', True)]})
	user_id = fields.Many2one('res.users', 'Responsible', default=lambda self: self.env.user)
	date_from = fields.Date('Start Date', states={'done': [('readonly', True)]})
	date_to = fields.Date('End Date', states={'done': [('readonly', True)]})
	state = fields.Selection([
		('draft', 'Draft'),
		('cancel', 'Cancelled'),
		('confirm', 'Confirmed'),
	], 'Status', default='draft', index=True, required=True, readonly=True, copy=False, tracking=True)
	company_id = fields.Many2one('res.company', 'Company', required=True,
								 default=lambda self: self.env.company)
	budget_line_ids =  fields.One2many('crossovered.budget.year.line','year_id')

	def action_confirm_budget(self):
		for rec in self:
			if len(rec.budget_line_ids) == 0:
				raise ValidationError("There is no budget linked.")
			else:
				for line in rec.budget_line_ids:
					if line.budget_id.state ==  'draft':
						line.budget_id.state = 'confirm'

	def action_view_budgets(self):
		budgets = self.env['crossovered.budget'].search([('year_id','=',self.id)])
		return {
			'name': 'Budgets',
			'view_mode': 'tree,form',
			'res_model': 'crossovered.budget',
			'view_id': False,
			'type': 'ir.actions.act_window',
			'domain': [('id','in',budgets.ids)],
		}

	def action_copy_budget(self):
		for rec in self:
			if len(rec.budget_line_ids) == 0:
				raise ValidationError("Please select budget of January in line to create copy.")
			elif len(rec.budget_line_ids) > 1:
				raise ValidationError("Copy can be created only if single budget is selected")
			else:
				first_bud = rec.budget_line_ids[0].budget_id
				month_list = [{'name':'FEB','count':2},{'name':'MARCH','count':3},{'name':'APRIL','count':4},{'name':'MAY','count':5},{'name':'JUNE','count':6},{'name':'JULY','count':7},{'name':'AGST','count':8},{'name':'SEP','count':9},{'name':'OCT','count':10},{'name':'NOV','count':11},{'name':'DEC','count':12}]
				data = []
				for line in month_list:
					budget = first_bud.copy()
					from_date = first_bud.date_from
					year = from_date.year
					first, last = calendar.monthrange(year, line.get('count'))
					month_from_date = datetime(year, line.get('count'), 1)
					month_to_date = datetime(year, line.get('count'), last)
					budget.update(
						{'year_id': self.id, 'name': 'Budget-'+ str(line.get('name'))+" "+str(year), 'date_from': month_from_date,
						 'date_to': month_to_date})
					data.append((0, 0, {'budget_id': budget.id}))
				rec.budget_line_ids = data
				for bline in rec.budget_line_ids:
					for bud in bline.budget_id.crossovered_budget_line:
						bud.update(
							{'date_from': bline.budget_id.date_from, 'date_to': bline.budget_id.date_to})

	def action_budget_confirm(self):
		for rec in self:
			rec.state = 'confirm'
			# if any(line.budget_id.state in  ['draft','cancel'] for line in rec.budget_line_ids):
			# 	raise UserError(_("You can't confirm now.There are draft/cancelled budget linked with this entry."))
			for line in rec.budget_line_ids:
				if line.budget_id.state == 'draft' :
					line.budget_id.state = 'confirm'
				line.year_id = self.id
				line.budget_id.year_id = self.id

class BudgetInh(models.Model):
	_name = 'crossovered.budget.year.line'

	year_id = fields.Many2one('crossovered.budget.year')
	budget_id = fields.Many2one('crossovered.budget')
	date_from = fields.Date(related='budget_id.date_from')
	date_to = fields.Date(related='budget_id.date_to')

class BudgetInh(models.Model):
	_inherit = 'crossovered.budget'
	year_id = fields.Many2one('crossovered.budget.year')

class BudgetInh(models.Model):
	_inherit = 'crossovered.budget.lines'
	year_id = fields.Many2one('crossovered.budget.year',related='crossovered_budget_id.year_id')

	@api.constrains('date_from', 'date_to')
	def _line_dates_between_budget_dates(self):
		for line in self:
			if not line.crossovered_budget_id.year_id:
				budget_date_from = line.crossovered_budget_id.date_from
				budget_date_to = line.crossovered_budget_id.date_to
				if line.date_from:
					date_from = line.date_from
					if (budget_date_from and date_from < budget_date_from) or (
							budget_date_to and date_from > budget_date_to):
						raise ValidationError(
							_('"Start Date" of the budget line should be included in the Period of the budget'))
				if line.date_to:
					date_to = line.date_to
					if (budget_date_from and date_to < budget_date_from) or (budget_date_to and date_to > budget_date_to):
						raise ValidationError(
							_('"End Date" of the budget line should be included in the Period of the budget'))




