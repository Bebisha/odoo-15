import collections

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class ConsolidationJournalInh(models.Model):
    _inherit = "consolidation.journal"

    balance = fields.Monetary(compute="_compute_balance", string="Balance", readonly=True,store=True)

#
# class AccountAccount(models.Model):
#     _inherit = "account.account"
#
#     def _compute_account_group(self):
#         pass
#
#     @api.onchange('group_id')
#     def onnchnge_code(self):
#         start = int(self.group_id.code_prefix_start)
#         end = int(self.group_id.code_prefix_end)
#
#         for rec in range(start, end + 1):
#             account = self.search([('code', '=', rec)])
#             if not account:
#                 if rec != 0:
#                     self.code = rec
#                     break
#         My_list = [*range(start, end + 1)]
#         if int(self.code) not in My_list:
#             raise ValidationError('There is no CODE  for this Group')