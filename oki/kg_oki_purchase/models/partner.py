# -*- coding: utf-8 -*-
import re

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from datetime import date


class kg_oki_po_partner(models.Model):
    _inherit = 'res.partner'

    is_shipping_partner = fields.Boolean(default=False,copy=False)
    is_ship_to_partner = fields.Boolean(default=False, copy=False,help='Partner appear in Ship to Address of Purchase order')
    vendor_contact = fields.Many2one('res.partner')
    vendor_contacts = fields.Many2many('vendor.contact',domain="[('parent_id', '=', id)]")
    is_partner_oki = fields.Boolean(string="Is Partner FZE")
    is_llc = fields.Boolean(string='Is LLC')

    @api.model
    def create(self, vals):
        """Creating Shipping Partner"""
        if self.env.context.get('is_shipping', False):
            vals['is_shipping_partner'] =True
        res = super(kg_oki_po_partner, self).create(vals)
        return res

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        partner = self
        name = partner.name or ''
        if partner.company_name or partner.parent_id:
            if not name and partner.type in ['invoice', 'delivery', 'other']:
                name = dict(self.fields_get(['type'])['type']['selection'])[partner.type]
            if not partner.is_company and not self._context.get('show_parent'):
                name = self._get_contact_name(partner, name)
        if self._context.get('show_address_only'):
            name = partner._display_address(without_company=True)
        if self._context.get('show_address'):
            name = name + "\n" + partner._display_address(without_company=True)
        name = re.sub(r'\s+\n', '\n', name)
        if self._context.get('partner_show_db_id'):
            name = "%s (%s)" % (name, partner.id)
        if self._context.get('address_inline'):
            splitted_names = name.split("\n")
            name = ", ".join([n for n in splitted_names if n.strip()])
        if self._context.get('show_email') and partner.email:
            name = "%s <%s>" % (name, partner.email)
        if self._context.get('html_format'):
            name = name.replace('\n', '<br/>')
        if self._context.get('show_vat') and partner.vat:
            name = "%s ‒ %s" % (name, partner.vat)
        return name.strip()