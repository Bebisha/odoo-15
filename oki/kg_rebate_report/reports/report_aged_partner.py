# -*- coding: utf-8 -*-

import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, float_repr, image_data_uri
from datetime import datetime,date
from dateutil.relativedelta import relativedelta


class ReportRebate(models.AbstractModel):
    _name = 'report.kg_rebate_report.rebate_report_documents'
    _description = 'Rebate Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        print("inside--------->>>11111")
        print(data)
        print(data['context'])
        print(data['form'])
        print(data['form']['company_id'])
        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))
        total = []
        model = self.env.context.get('active_model')
        company_id = data['form'].get('company_id')
        date_from = data['form'].get('date_from', time.strftime('%Y-%m-%d'))
        date_end = data['form'].get('date_end', time.strftime('%Y-%m-%d'))
        customer_id =data['form'].get('customer_id')
        target_view = data['form'].get('target_view')
        rebate_id = data['form'].get('rebate_id')
        docs = self.env[model].browse(self.env.context.get('active_id'))
        data1 ={}
        browsed_currency_id = data['form'].get('currency_id')
        currency_id = self.env['res.currency'].browse(browsed_currency_id[0])
        browsed_company = self.env['res.company'].browse(company_id[0])
        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data1': data1,
            'docs': docs,
            'currency_id': currency_id,
            'company_id': browsed_company.name,
            'logo': image_data_uri(browsed_company.logo),
            'company_details': browsed_company.company_details,
        }
