import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, float_repr, image_data_uri
from datetime import datetime,date
from dateutil.relativedelta import relativedelta


class ReportGit(models.AbstractModel):
    _name = 'report.git_listing.git_statement_documents'
    _description = 'GIT statement Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        print(docids)
        print("data----------->>>>",data)
        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))
        total = []
        model = self.env.context.get('active_model')
        company_id = data['form'].get('company_id')
        report_type = data['form'].get('report_type')
        date_from = data['form'].get('date_from', time.strftime('%Y-%m-%d'))
        date_end = data['form'].get('date_to', time.strftime('%Y-%m-%d'))
        browsed_currency_id = data['form'].get('currency_id')
        state = data['form'].get('state')
        print("@@@@@@@@@@@@@@@",state)
        if state == 'open':
            state = ['open', 'boe']
        elif state == 'both':
            state =['open','done']
        else:
            state = ['done']
        if report_type == 'summary':
            shipment = self.env['shipment.advice'].search([('arrival_date','<=',date_end),('arrival_date','>=',date_from),('state','in',state)])
            data = []
            for ship in shipment:
                value = 0
                for line in ship.shipment_lines:
                    value += (line.received_packaging_qty) * line.purchase_line_id.price_unit
                if ship.state == 'open':
                    state = 'Open'
                elif ship.state == 'done':
                    state = 'Closed'
                elif ship.state == 'boe':
                    state = 'BOE'
                elif ship.state == 'both':
                    state = ['open','done']
                line_data = {'git_no':ship.name,'lcl':ship.container_load,'ar_date':ship.arrival_date,'value':value,'con_title':ship.container_title,'state':state}
                data.append(line_data)
        else:
            shipment = self.env['shipment.advice.line'].search([('shipment_id.arrival_date','<=',date_end),('shipment_id.arrival_date','>=',date_from),('shipment_id.state','in',state)])
            data = []
            for ship in shipment:
                line_data = {'eta':ship.arrival_date_shipment,'supplier':ship.vendor_id.name,'git_no':ship.shipment_id.name,'con_title':ship.shipment_id.container_title,'lcl':ship.shipment_id.container_load,'part_no':ship.product_id.default_code,'item_name':ship.product_id.name,'lpo_no':ship.purchase_id.name,'lpo_qty':ship.open_packaging_qty,'value':(ship.received_packaging_qty)*ship.purchase_line_id.price_unit,'git_qty':ship.shipped_packaging_qty,'grv_qty':ship.received_packaging_qty,'diff':(ship.shipped_packaging_qty-ship.received_packaging_qty)}
                data.append(line_data)

        currency_id = self.env['res.currency'].browse(browsed_currency_id[0])
        browsed_company = self.env['res.company'].browse(company_id[0])


        return {
            'doc_ids': self.ids,
            'data':data,
            'doc_model': model,
            'currency_id': currency_id,
            'company_id': browsed_company.name,
            'logo': image_data_uri(browsed_company.logo),
            'company_details': browsed_company.company_details,
            'from_date':date_from,
            'to_date':date_end,
            'r_type':report_type,

        }
