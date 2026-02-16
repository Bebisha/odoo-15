# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError


class Kg_Product(models.Model):
	_inherit = 'project.task'

	date_deadline = fields.Date(string='Deadline',default=fields.Date.today(), index=True, copy=False, tracking=True, task_dependency_tracking=True,required=True)

	@api.onchange('project_id')
	def _onchange_display_project_id(self):
		for rec in self:
			if rec.project_id:
				rec.display_project_id = rec.project_id.id
