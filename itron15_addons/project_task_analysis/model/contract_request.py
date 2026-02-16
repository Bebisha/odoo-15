# -*- coding: utf-8 -*-
import calendar
from datetime import datetime, date, timedelta

from dateutil.relativedelta import relativedelta

from odoo import models, fields, tools, _, api, Command
from odoo.exceptions import ValidationError


class ProjectContractRequest(models.Model):
    _name = 'project.contract.request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Model for Contract Request"

    name = fields.Char('Name', default=lambda self: _('New'), copy=False, )
    contract_type = fields.Selection([('onsite', 'Onsite'), ('offshore', 'Offshore')], 'Contract Type',
                                     default='onsite')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)

    partner_id = fields.Many2one('res.partner', 'Customer', required=True)
    po_no = fields.Char('Contract Number', copy=False)
    date_sign = fields.Date('Sign Date', copy=False)
    date_contract = fields.Date('Contract Date', copy=False)
    date_start = fields.Date('Start Date', default=fields.Date.context_today, copy=False)
    date_end = fields.Date('End Date', readonly=True)
    project_id = fields.Many2one('project.project', 'Project')
    engagement_id = fields.Many2one('project.engagement', 'Contract Period')
    parent_id = fields.Many2one('project.contract.request', copy=False)

    industry = fields.Char('Industry')
    terms = fields.Html(string='Terms&Conditions')
    amc_bool = fields.Boolean('AMC')
    attachments = fields.Binary('Attachment')
    attach_ids = fields.Many2many('ir.attachment',
                                  'attach_rel', 'doc_id',
                                  'attach_id3', string="Attachment",
                                  help='You can attach the copy of your'
                                       ' document.', copy=False)
    resource_id = fields.Many2many('res.users', 'resources_ids_rel', string='Resources')
    contact_count = fields.Float('Contracts', default=0, compute='compute_contracts')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('send', 'Request Send'),
        ('sign', 'Signed'),
        ('approve', 'Confirmed'),
        ('reject', 'Canceled'),
        ('invoice', 'Invoiced'),
    ], string='Status', default='draft', tracking=True)
    total_amount = fields.Float(string="Total Amount", required=True)
    payment_term_id = fields.Many2one(
        'account.payment.term', string='Payment Terms', check_company=True,  # Unrequired company
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]", required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    invoice_id = fields.Many2one('account.move', string='Invoice', )

    def compute_contracts(self):
        for record in self:
            record.contact_count = self.env['project.contract.request'].search_count(
                [('parent_id', '=', self.id)])

    @api.model_create_multi
    def create(self, vals_list):
        """ Create a sequence for the contract request model """
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                sequence = self.env['ir.sequence'].next_by_code('contract.reference')
                vals['name'] = sequence
        return super().create(vals_list)

    @api.onchange('date_start', 'engagement_id')
    def on_change_contract(self):
        month = self.engagement_id.no_month
        confirmation_date = self.date_start + relativedelta(months=month, days=-1)
        self.write({
            "date_end": confirmation_date

        })

    @api.onchange('amc_bool')
    def on_change_amc_periode(self):
        """set contract period for Amc"""
        contract = self.env['project.engagement'].search([('no_month', '=', 12)])
        self.engagement_id = False
        if self.amc_bool:
            self.write({
                "engagement_id": contract.id

            })

    def send_mail(self):
        """Send email to approves"""
        data_config = self.env['res.config.settings'].search([])
        group_send_mail = []

        for config_rec in data_config.contract_approval_ids:
            if config_rec.email:
                group_send_mail.append(config_rec.email)

        subject = _('Contract  for : %s') % self.partner_id.name

        body = _('Contract of type "%s" has been Confirmed for customer "%s".') % (
            self.contract_type, self.partner_id.name)

        base_url = self.env['ir.config_parameter'].get_param('web.base.url')

        url = "{}/web#id={}&view_type=form&model={}".format(base_url, self.id, self._name)

        link_tag = "<a href='{}'>{}</a>".format(url, "Click here to view")

        mail_values = {
            'subject': subject,
            'body_html': body + "<br/>" + link_tag,
            'email_to': ', '.join(group_send_mail),
        }
        self.env['mail.mail'].create(mail_values).send()

    def create_invoice(self):
        """To create Invoice for contracts"""
        for contract_request in self:
            product_id = False
            if contract_request.contract_type == 'onsite':
                product_id = self.env.ref('project_task_analysis.product_product_onsite').id
            elif contract_request.contract_type == 'offshore':
                product_id = self.env.ref('project_task_analysis.product_product_offshore').id

            if product_id:
                product = self.env['product.product'].browse(product_id)
                price = contract_request.total_amount
                journal = self.env['account.journal'].sudo().search([('type', 'in', ['sale'])], limit=1)

                invoice = self.env['account.move'].sudo().create({
                    'move_type': 'out_invoice',
                    'partner_id': contract_request.partner_id.id,
                    'invoice_date': date.today(),
                    'journal_id': journal.id,
                    'currency_id': self.currency_id.id,
                    'invoice_payment_term_id': contract_request.payment_term_id.id or False,
                    'contract_req_id': self.id,
                    'invoice_line_ids': [
                        (0, 0, {
                            'product_id': product.id if product else False,
                            'name': product.name if product else False,
                            'quantity': 1,
                            'price_unit': price,
                        })]
                })

                invoice.action_post()
                self.write({'state': 'invoice', 'invoice_id': invoice.id})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'view_type': 'form',
            'target': 'current',
        }

    def view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'view_type': 'form',
            'target': 'current',
        }

    def request_send(self):
        """email send button"""
        self.send_mail()
        self.write({
            'state': 'send'
        })

    def button_approve(self):
        """approve button"""

        self.write({
            'state': 'approve'
        })
        self.send_mail()

    def button_reject(self):
        """reject button"""
        self.write({
            'state': 'reject'
        })
        # self.send_mail()

    def button_extend(self):
        """Button for extending the contract"""
        for record in self:
            # Duplicate the record with all its field values
            duplicated_record = record.copy()
            duplicated_record.name = "EX" + record.name + "-" + duplicated_record.name
            duplicated_record.parent_id = record.id
            return {
                'name': 'Extend Contract',
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'project.contract.request',
                'res_id': duplicated_record.id,
                'type': 'ir.actions.act_window',
                'target': 'current',
            }

    def get_extended_contracts(self):
        """Smart button to show extended contracts"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Extended',
            'view_mode': 'tree,form',  # Specify view modes as a list
            'res_model': 'project.contract.request',
            'domain': [('parent_id', '=', self.id)],
            'context': {'create': False}  # Context should be a dictionary
        }


class ProjectEngagement(models.Model):
    _name = 'project.engagement'

    name = fields.Char('Name')
    no_month = fields.Integer('No of Months')


class AccountMove(models.Model):
    _inherit = 'account.move'

    contract_req_id = fields.Many2one('project.contract.request', string='Offshore', )


class ProjectContractRequestAmc(models.Model):
    _name = 'project.contract.request.amc'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "AMC"

    name = fields.Char('Name', default=lambda self: _('New'), copy=False)
    contract_type = fields.Selection([('onsite', 'Onsite'), ('offshore', 'Offshore')], 'Contract Type',
                                     default='onsite')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)

    partner_id = fields.Many2one('res.partner', 'Customer', required=True)
    po_no = fields.Char('Contract Number', copy=False)
    date_sign = fields.Date('Sign Date', copy=False)
    date_contract = fields.Date('Contract Date', copy=False)
    date_start = fields.Date('Start Date', default=fields.Date.context_today, copy=False)
    date_end = fields.Date('End Date', readonly=True)
    project_id = fields.Many2one('project.project', 'Project')
    engagement_id = fields.Many2one('project.engagement', 'Contract Period', required=True)
    parent_id = fields.Many2one('project.contract.request.amc', copy=False)

    industry = fields.Char('Industry')
    terms = fields.Html(string='Terms&Conditions')
    amc_bool = fields.Boolean('AMC', default=True)
    # attachments = fields.Binary('Attachment')
    attach_amc_ids = fields.Many2many('ir.attachment',
                                      'attach_rel_amc_',
                                      string="Attachment",
                                      help='You can attach the copy of your'
                                           ' document.', copy=False)
    resource_id = fields.Many2many('res.users', string='Resources')
    contact_count = fields.Float('Contracts', default=0, compute='compute_contracts')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('send', 'Request Send'),
        ('sign', 'Signed'),
        ('approve', 'Confirmed'),
        ('reject', 'Cancelled'),
        ('invoice', 'Invoiced'),
    ], string='Status', default='draft', tracking=True)
    total_amount = fields.Float(string="Total Amount", required=True)
    payment_term_id = fields.Many2one(
        'account.payment.term', string='Payment Terms', check_company=True,  # Unrequired company
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]", required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    invoice_id = fields.Many2one('account.move', string='Invoice', )

    def compute_contracts(self):
        for record in self:
            record.contact_count = self.env['project.contract.request.amc'].search_count(
                [('parent_id', '=', self.id)])

    def action_contract_end_date_over(self):
        """action for schedule action for ending date"""
        print('ooooooooooooooooooo')
        current_date = date.today()
        next_month = current_date.replace(day=1) + timedelta(days=32)  # Ensure we are in the next month
        next_month = next_month.replace(day=current_date.day)
        contracts_ending = self.env['project.contract.request.amc'].search([
            ('date_end', '=', next_month), ('state', '=', 'approve')
        ])
        if contracts_ending:
            for contracts in contracts_ending:

                data_config = self.env['res.config.settings'].search([])
                group_send_mail = []

                for config_rec in data_config.contract_approval_ids:
                    if config_rec.email:
                        group_send_mail.append(config_rec.email)

                subject = _('AMC Contract  Is Expiring')
                body = _('AMC Contract  has been Expiring Next Month  for customer "%s".') % (
                    contracts.partner_id.name)

                # base_url = self.env['ir.config_parameter'].get_param('web.base.url')
                #
                # url = "{}/web#id={}&view_type=form&model={}".format(base_url, self.id, self._name)
                #
                # link_tag = "<a href='{}'>{}</a>".format(url, "Click here to view")

                mail_values = {
                    'subject': subject,
                    'body_html': body,
                    'email_to': ', '.join(group_send_mail),
                }
                self.env['mail.mail'].create(mail_values).send()

    @api.model_create_multi
    def create(self, vals_list):
        """ Create a sequence for the contract request model """
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                sequence = self.env['ir.sequence'].next_by_code('contract.reference')
                vals['name'] = sequence
        return super().create(vals_list)

    @api.onchange('date_start', 'engagement_id')
    def on_change_contract(self):
        month = self.engagement_id.no_month
        confirmation_date = self.date_start + relativedelta(months=month, days=-1)
        self.write({
            "date_end": confirmation_date

        })

    @api.onchange('amc_bool')
    def on_change_amc_periode(self):
        """set contract period for Amc"""
        contract = self.env['project.engagement'].search([('no_month', '=', 12)])
        self.engagement_id = False
        if self.amc_bool:
            self.write({
                "engagement_id": contract.id

            })

    def send_mail(self):
        """Send email to approves"""
        data_config = self.env['res.config.settings'].search([])
        group_send_mail = []

        for config_rec in data_config.contract_approval_ids:
            if config_rec.email:
                group_send_mail.append(config_rec.email)

        subject = _('AMC Contract  for : %s') % self.partner_id.name
        body = _('AMC Contract  has been Confirmed for customer "%s".') % (
            self.partner_id.name)

        base_url = self.env['ir.config_parameter'].get_param('web.base.url')

        url = "{}/web#id={}&view_type=form&model={}".format(base_url, self.id, self._name)

        link_tag = "<a href='{}'>{}</a>".format(url, "Click here to view")

        mail_values = {
            'subject': subject,
            'body_html': body + "<br/>" + link_tag,
            'email_to': ', '.join(group_send_mail),
        }
        self.env['mail.mail'].create(mail_values).send()

    def request_send(self):
        """email send button"""
        self.send_mail()
        self.write({
            'state': 'send'
        })

    def button_approve(self):
        """approve button"""
        if self.attach_amc_ids:

            self.write({
                'state': 'approve'
            })
            self.send_mail()
        else:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _("Invalid Fields"),
                    'type': 'danger',
                    'message': _("Attachment"),
                    'sticky': False,
                }
            }

    def button_reject(self):
        """reject button"""
        self.write({
            'state': 'reject'
        })

    def button_extend(self):
        """Button for extending the contract"""
        for record in self:
            # Duplicate the record with all its field values
            duplicated_record = record.copy()
            duplicated_record.name = "RE" + record.name + "-" + duplicated_record.name
            contract_id = self.search(
                [('parent_id', '=', record.id)], limit=1, order='name desc')
            if contract_id:
                duplicated_record.date_start = contract_id.date_end + timedelta(days=1)
            else:
                duplicated_record.date_start = record.date_end + timedelta(days=1)
            duplicated_record.parent_id = record.id
            duplicated_record.on_change_contract()

            return {
                'name': 'Extend Contract',
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'project.contract.request.amc',
                'res_id': duplicated_record.id,
                'type': 'ir.actions.act_window',
                'target': 'current',
            }

    def get_extended_contracts(self):
        """Smart button to show extended contracts"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Extended',
            'view_mode': 'tree,form',  # Specify view modes as a list
            'res_model': 'project.contract.request.amc',
            'domain': [('parent_id', '=', self.id)],
            'context': {'create': False}  # Context should be a dictionary
        }

    def create_invoice(self):
        for contract_request in self:
            product_id = self.env.ref('project_task_analysis.product_product_amc').id

            if product_id:
                product = self.env['product.product'].browse(product_id)
                price = contract_request.total_amount
                journal = self.env['account.journal'].sudo().search([('type', 'in', ['sale'])], limit=1)

                invoice = self.env['account.move'].sudo().create({
                    'move_type': 'out_invoice',
                    'partner_id': contract_request.partner_id.id,
                    'invoice_date': date.today(),
                    'currency_id': self.currency_id.id,
                    'journal_id': journal.id,
                    'invoice_payment_term_id': contract_request.payment_term_id.id or False,
                    'invoice_line_ids': [
                        (0, 0, {
                            'product_id': product.id if product else False,
                            'name': product.name if product else False,
                            'quantity': 1,
                            'price_unit': price,
                        })]
                })
                self.write({'state': 'invoice', 'invoice_id': invoice.id})
                invoice.action_post()
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Invoice',
                    'res_model': 'account.move',
                    'res_id': self.invoice_id.id,
                    'view_mode': 'form',
                    'view_type': 'form',
                    'target': 'current',
                }

    def view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'view_type': 'form',
            'target': 'current',
        }
