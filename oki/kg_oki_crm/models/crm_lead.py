# -*- coding: utf-8 -*-

from odoo import models, fields, api


class kg_oki_crm(models.Model):
    _inherit = 'crm.lead'

    vendor_id = fields.Many2one('res.partner')
    shipping_policy = fields.Text('Shipping Policy')



    def action_new_quotation(self):
        """overrided to include vendor details"""
        action = self.env["ir.actions.actions"]._for_xml_id("sale_crm.sale_action_quotations_new")
        action['context'] = {
            'search_default_opportunity_id': self.id,
            'default_opportunity_id': self.id,
            'search_default_partner_id': self.partner_id.id,
            'default_partner_id': self.partner_id.id,
            'default_campaign_id': self.campaign_id.id,
            'default_medium_id': self.medium_id.id,
            'default_vendor_id': self.vendor_id.id,
            'default_reference': self.referred,
            'default_origin': self.name,
            'default_source_id': self.source_id.id,
            'default_company_id': self.company_id.id or self.env.company.id,
            'default_shipping_policy' : self.shipping_policy,
            'default_tag_ids': [(6, 0, self.tag_ids.ids)]
        }
        if self.team_id:
            action['context']['default_team_id'] = self.team_id.id,
        if self.user_id:
            action['context']['default_user_id'] = self.user_id.id
        return action


