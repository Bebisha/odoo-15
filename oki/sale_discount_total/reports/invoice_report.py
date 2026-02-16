# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2019-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Faslu Rahman(odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU AFFERO
#    GENERAL PUBLIC LICENSE (AGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU AFFERO GENERAL PUBLIC LICENSE (AGPL v3) for more details.
#
#    You should have received a copy of the GNU AFFERO GENERAL PUBLIC LICENSE
#    (AGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################

from odoo import fields, models


class AccountInvoiceReport(models.Model):
    _inherit = 'account.invoice.report'

    discount = fields.Float('Discount', readonly=True)
    profit = fields.Float('Profit')
    total_cost = fields.Float('Total Cost')
    pofit_per = fields.Float('Profit %')

    def _select(self):
        res = super(AccountInvoiceReport,self)._select()
        select_str = res + """, (line.quantity*line.cost) * (CASE WHEN move.move_type IN ('in_invoice','out_refund','in_receipt') THEN -1 ELSE 1 END) as total_cost,line.discount AS discount,line.price_subtotal-(line.quantity*line.cost)  as profit,CASE WHEN (line.quantity*line.cost) != 0 THEN (((line.price_subtotal - (line.quantity*line.cost)) / (line.quantity*line.cost)) * 100) ELSE 0 END as pofit_per"""
        return select_str

