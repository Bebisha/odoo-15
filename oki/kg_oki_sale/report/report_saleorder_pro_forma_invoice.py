# -*- encoding: utf-8 -*-
#
#
# Bista Solutions Pvt. Ltd
# Copyright (C) 2012 (http://www.bistasolutions.com)
#
#

from odoo import models, api, _
from odoo.exceptions import UserError, ValidationError


class ProformaInvTemplateReport(models.AbstractModel):
    _name = 'report.kg_oki_sale.report_saleorder_pro_forma_invoice'

    # _description = 'Sponsor Payments Reports'

    # @api.model
    # def _get_report_values(self, docids, data=None):
    #     print("ooooooooooooooooooooooooo")
    #     # Fetch the report and partner records
    #     sponsor_report = self.env['ir.actions.report']._get_report_from_name(
    #         'kg_oki_sale.proforma_inv_template')
    #     print('sponsor_report',sponsor_report)
    #     partner_ids = self.env['res.partner'].browse(docids)
    #     print(partner_ids,'partner_ids')
    #     # Get the current company ID
    #     current_company_id = self.env.company.id
    #
    #     # Check if the condition is met
    #     for partner in partner_ids:
    #         if current_company_id not in partner.user_id.company_ids.ids:
    #             raise UserError(
    #                 "The current company is not associated with the user for one or more selected partners.")

    #     return {
    #         'doc_ids': partner_ids.ids,
    #         'docs': partner_ids,
    #         'doc_model': sponsor_report.model,
    #         'current_company_id': current_company_id,  # Pass current company ID to the template
    #     }

    @api.model
    def _get_report_values(self, docids, data=None):
        print('if----------------')
        docs = self.env['sale.order'].browse(docids)
        print('docs------------', docs)
        # Get the current company ID
        current_company_id = self.env.company.id
        partner_ids = self.env['res.partner'].browse(docids)
        print('partner_ids------------', partner_ids)
        print('current_company_id--------------', current_company_id)

        # Check if the condition is met
        for partner in docs:
            if current_company_id not in partner.user_id.company_ids.ids:
                raise UserError(_("The current company is not associated with the user for one or more selected partners."))
        return {
            'doc_ids': docids,
            'doc_model': 'sale.order',
            'docs': docs,
        }
