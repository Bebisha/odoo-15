# -*- coding: utf-8 -*-

from odoo import fields, api, models


class AccountMoveLineInherited(models.Model):
	_inherit = 'account.move.line'

	code_product = fields.Char(string="Default Code",related='product_id.default_code')
