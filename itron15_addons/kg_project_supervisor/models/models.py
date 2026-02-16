# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class kg_project_supervision(models.Model):
#     _name = 'kg_project_supervision.kg_project_supervision'
#     _description = 'kg_project_supervision.kg_project_supervision'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100
