# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import requests
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, timedelta, date
import time


class ShipmentAdv(models.Model):
    _inherit = 'shipment.advice'

    inspection_status = fields.Selection(
        [('not_inspected', 'Not Inspected'), ('inspecting', 'Inspecting'), ('inspected', 'Inspected')],
        default='not_inspected')

    def inspection_confirm(self):
        self.is_inspected = True
        return {
            'name': _('Shipment Advise'),
            'res_model': 'shipment.advice',
            'type': 'ir.actions.act_window',
            'view_id': self.env.ref('kg_sarya_inventory.shipment_advice_form').id,
            'res_id': self.id,
            'view_mode': 'form',
            'view_type': 'form',
        }


# def _create_summary(self):
# 	ship_obj = self
# 	res = super(ShipmentAdv, self)._create_summary()
# 	order_list = []
# 	for line in self.shipment_summary_lines:
# 		pr_dict = {
# 		"itemIdentifier": {
# 			"sku": line.product_id.product_tmpl_id.default_code
# 		},
# 		"qty": line.shipped_packaging_qty,
# 		# "qualifier": line.product_id.product_tmpl_id.section.name,
# 		"locationInfo": {
# 				# location is mandatory,'STAGE' is hard coded from wms s/w
# 				"display": "STAGE",
# 			},
# 		}
# 		order_list.append(pr_dict)
# 	url = "%s/inventory/receivers" % (self.env.company.wms_url)
# 	mail_list =[]
# 	partner_id = self.env['ir.config_parameter'].sudo().get_param('many2many.wms_partner_id') or False
# 	if partner_id:
# 		if any(char.isdigit() for char in partner_id):
# 			ids = partner_id[1:-1].split(",")
# 			for par in ids:
# 				partners = self.env['res.partner'].search([('id','=',int(par))])
# 				mail_list.append(partners.email)
# 			mail_template = self.env.ref("kg_sarya_wms_api.shipment_notificn_mail_template")
# 			doc_str = ""
# 			if mail_template:
# 				values = mail_template.generate_email(self.id, fields={'subject':'Receipt is created'})
# 				mail_string = ",".join(mail_list)
# 				values['email_to'] = mail_string
# 				values['email_from'] = self.company_id.email
# 				msg = "Dear Customer"+",<p> Delivery is done for the reference no"+str(self.name)+"</p>"
# 				values['body_html'] = msg
# 				mail_mail_obj = self.env['mail.mail']
# 				msg_id = mail_mail_obj.create(values)
# 				if msg_id:
# 					try:
# 						mail_mail_obj.send(msg_id)
# 					except Exception as e:
# 							_logger.info("shipping advise Notification  Mail error :", str(e))
# 	response_data = self.env['sarya.wms.api'].purchase_shipment(url,order_list,ship_obj)
# 	return res


class ShipmentAdviceTotal(models.Model):
    _inherit = 'shipment.advice.summary'

    summary_lines = fields.One2many('shipment.summary.line', 'summary_id')
    state = fields.Selection(
        string='Status',
        selection=[
            ('draft', 'Draft'),
            ('open', 'Open'),
            ('done', 'Closed'),
            ('boe', "BOE"),
            ('cancel', 'Cancelled'),
        ],
        related='shipment_id.state')
    inspection_status = fields.Selection(
        [('not_inspected', 'Not Inspected'), ('inspecting', 'Inspecting'), ('inspected', 'Inspected')],
        related='shipment_id.inspection_status')
    inspected_qty = fields.Float(compute='get_line_ins_qty')

    @api.depends('summary_lines.qty_done')
    def get_line_qty(self):
        for rec in self:
            rec.received_packaging_qty = 0.0
            total = 0.0
            for line in rec.summary_lines:
                total += line.qty_done
            total += rec.scrapped_package_qty
            if total > rec.shipped_packaging_qty:
                raise UserError(_('Total received quantity should not exceed shipping quantity'))

            else:
                rec.received_packaging_qty = total
            shipment_lines = self.shipment_id.shipment_lines.filtered(lambda l: l.product_id.id == rec.product_id.id)
            shipment_line = self.env['shipment.advice.line'].search([('id', 'in', tuple(shipment_lines.ids))],
                                                                    order="purchase_id desc")
            remaining = rec.received_packaging_qty
            for line in shipment_line:
                print("purchase_id-->", line.purchase_id.name)
                if line.shipped_packaging_qty >= remaining:
                    line.received_packaging_qty = remaining
                    remaining = 0
                else:
                    line.received_packaging_qty = line.shipped_packaging_qty
                    remaining = remaining - line.shipped_packaging_qty

    @api.depends('summary_lines.inspected_qty')
    def get_line_ins_qty(self):
        for rec in self:
            rec.inspected_qty = 0.0
            total = 0.0
            for line in rec.summary_lines:
                if line.inspected_qty > line.qty_done:
                    raise UserError(_('Total inspected quantity should not exceed done quantity'))
                total += line.inspected_qty
            rec.inspected_qty = total
            shipment_lines = self.shipment_id.shipment_lines.filtered(lambda l: l.product_id.id == rec.product_id.id)
            shipment_line = self.env['shipment.advice.line'].search([('id', 'in', tuple(shipment_lines.ids))],
                                                                    order="purchase_id desc")
            remaining = rec.inspected_qty
            for line in shipment_line:
                if line.received_packaging_qty >= remaining:
                    line.inspected_packaging_qty = remaining
                    remaining = 0
                else:
                    line.inspected_packaging_qty = line.received_packaging_qty
                    remaining = remaining - line.received_packaging_qty
                line.is_inspected = True

        # print(shipment_line)
        # print("--------------------")
        # shipment_lines.received_packaging_qty =  rec.received_packaging_qty


class ShipmentAdvSummeryLine(models.Model):
    _name = 'shipment.summary.line'

    summary_id = fields.Many2one(
        'shipment.advice.summary', 'Summery', ondelete='cascade', required=True)
    product_id = fields.Many2one('product.product', related="summary_id.product_id")
    lot_name = fields.Char()
    lot_id = fields.Many2one('stock.production.lot')
    expiry_date = fields.Date()
    production_date = fields.Date(compute='_get_expiration_date')
    qty_done = fields.Float()
    inspected_qty = fields.Float()
    remaining_qty = fields.Float()

    @api.depends('expiry_date', 'product_id')
    def _get_expiration_date(self):
        for rec in self:
            rec.production_date = False
            if rec.expiry_date and rec.product_id.activity_date_deadline:
                rec.production_date = rec.expiry_date - timedelta(days=rec.product_id.shelf_life)
            else:
                if not rec.product_id.activity_date_deadline and rec.expiry_date:
                    rec.production_date = rec.expiry_date - timedelta(days=365)

    @api.onchange('qty_done')
    def _onchange_inspected_qty(self):
        self.remaining_qty = self.qty_done

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for rec in self:
            times = str(round(time.time() * 1000))[-2:]
            sq_start = ""
            # print('line-------------', self.id)
            # print('linestr-------------', str(self.id))
            line_id = str(rec.id)
            last_section = line_id[-2:]
            if not rec.product_id.default_code:
                sq_start = rec.product_id.name[0:2] + "-" + times
                sq_start = sq_start.upper()
            else:
                aa = len(rec.product_id.default_code) > 5
                if aa:
                    sq_start = rec.product_id.default_code[0:5] + "-" + times
                else:
                    sq_start = rec.product_id.default_code + "-" + times
            sq_start += last_section.upper()
            rec.lot_name = str(rec.summary_id.shipment_id.name) + "-" + sq_start
            rec.qty_done = rec.summary_id.received_packaging_qty
