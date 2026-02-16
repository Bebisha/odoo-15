
from odoo import models, api, _
from odoo.exceptions import UserError, ValidationError


class ProformaInvTemplateReport(models.AbstractModel):
    _name = 'report.kg_oki_sale.report_sale_ack'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['sale.order'].browse(docids)
        current_company_id = self.env.company.id
        partner_ids = self.env['res.partner'].browse(docids)
        for partner in docs:
            if current_company_id not in partner.user_id.company_ids.ids:
                raise UserError(
                    _("The current company is not associated with the user for one or more selected partners."))
        return {
            'doc_ids': docids,
            'doc_model': 'sale.order',
            'docs': docs,
        }