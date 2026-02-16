# -*- coding: utf-8 -*-
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from datetime import date, datetime
from odoo import api, fields, models,_
from odoo.tools import float_repr
from odoo.exceptions import UserError,ValidationError


class CraeteGIT(models.TransientModel):
    """Category git wizard."""

    _name = 'sub.git.wizard'
    _description = 'SUB GIT WIZARD'

    @api.model
    def get_default_sub_git_id(self):
        return self.env['sub.shipment.advice'].browse(self._context.get('active_ids', [])).ids

    sub_ids = fields.Many2many('sub.shipment.advice',default=get_default_sub_git_id)
    shipment_no = fields.Char('Shipment No.', copy=False, tracking=True,required=True)
    container_no = fields.Char('Container No.', copy=False, tracking=True,required=True)
    container_title = fields.Char('Container Title.', copy=False, tracking=True,required=True)
    bill_no = fields.Char('BL No.', copy=False, tracking=True,required=True)
    arrival_date = fields.Date('Arrival Date', tracking=True,required=True)

    def create_draft_git(self):
        if any(record.state in ['draft','closed']  for record in self.sub_ids):
            raise ValidationError(_("GIT Can be created only from confirmed Sub GIT"))
        pur_list = []
        for order in self.sub_ids:
            for line in order.shipment_lines:
                pur_list.append({'line_id':line,'purchase_line_id':line.purchase_line_id.id,'purchase_line':line.purchase_line_id,'ship_qty':line.shipped_packaging_qty,})
        sort_list = sorted(pur_list, key=lambda d: d['purchase_line_id'])
        purchase_line_id = sort_list[0]['purchase_line_id']
        init = 0
        qty = 0
        data_list = []
        if len(sort_list) > 0:
            while(init<len(sort_list)):
                if sort_list[init]['purchase_line_id'] == purchase_line_id:
                    qty += sort_list[init]['ship_qty']
                    if qty > sort_list[init]['purchase_line'].shipment_remaing_qty:
                        print("sort_list[init]['purchase_line'].shipment_remaing_qty", sort_list[init]['purchase_line'].shipment_remaing_qty)
                        raise ValidationError(_("Shipping quantity exceeded open quantity"))
                else:
                    line_id = sort_list[init-1]['line_id']
                    data_list.append((0, 0, {'vendor_id':line_id.vendor_id.id,'product_id':line_id.product_id.id,'purchase_id':line_id.purchase_id.id,'purchase_line_id':line_id.purchase_line_id.id,'open_packaging_qty':line_id.purchase_line_id.shipment_remaing_qty,'shipped_packaging_qty':qty}))
                    purchase_line_id = sort_list[init]['purchase_line_id']
                    qty = sort_list[init]['ship_qty']
                init += 1
            line_id = sort_list[init-1]['line_id']
            data_list.append((0, 0, {'vendor_id': line_id.vendor_id.id, 'product_id': line_id.product_id.id,
                                     'purchase_id': line_id.purchase_id.id,
                                     'purchase_line_id': line_id.purchase_line_id.id,
                                     'open_packaging_qty': line_id.purchase_line_id.shipment_remaing_qty,
                                     'shipped_packaging_qty': qty}))
            git = self.env['shipment.advice'].create({'bill_no':self.bill_no,'arrival_date':self.arrival_date,'shipment_no':self.shipment_no,'container_no':self.container_no,'container_title':self.container_title,'shipment_lines':data_list})
            for order in self.sub_ids:
                order.git_id = git.id
                order.state = 'closed'





