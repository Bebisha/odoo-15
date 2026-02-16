# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from collections import defaultdict
from odoo.tools import float_is_zero, float_compare
from odoo.tools.misc import formatLang
from datetime import date, datetime


class AccountJournlas(models.Model):
    _inherit = "account.journal"
    is_misc = fields.Boolean(default=False,copy=False)


class kg_oki_accounting(models.Model):
    _inherit = 'account.move'

    
    # delivery_advice
    # lic_no = fields.Char()
    marks_number = fields.Char()
    import_code = fields.Char()
    e_mirsal_2_code = fields.Char()
    rep_card_no = fields.Char()
    exit_point = fields.Char()
    destination = fields.Char()
    temp_exist = fields.Char()
    import_re_exp = fields.Char()
    packing_list_no = fields.Char()
    packing_list_date = fields.Date()

    total_in_usd = fields.Monetary(string="Total USD ", compute='_compute_total_in_usd',
                                   currency_field='usd_currency_id', )
    usd_currency_id = fields.Many2one('res.currency', compute='_compute_total_in_usd')

    @api.depends('amount_total')
    def _compute_total_in_usd(self):
        usd = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)
        self.usd_currency_id = usd.id
        date = fields.Date.today()
        for rec in self:
            rec.total_in_usd = rec.currency_id._convert(rec.amount_total, usd, rec.company_id, date)
            # rec.total_in_usd = rec.currency_id.compute(rec.amount_total, usd)

    journal_approval_state = fields.Selection(selection=[
        ('draft', 'Draft'),
        ('am_approval', 'Account Manager Approved'),
        ('gm_approval', 'GM Approved'),
    ], string='Approval Status', required=True, readonly=True, copy=False, tracking=True,
        default='draft')
    pkl_id = fields.Many2one('pkl.data')
    pdc_terms = fields.Selection(
        [('mandatory_advance', 'Mandatory Advance'), ('PDC', 'PDC'), ('NET', 'NET'), ('CAD', 'CAD'),('ME CDC','ME CDC'),
         ('advance', 'ADVANCE'), ('pdcadv', 'PDCADV'),('PDC AD', 'PDC AD'),('ADV','ADV')],
        string='PDC Terms')

    @api.onchange('invoice_date')
    def _onchange_invoice_date(self):
        for rec in self:
            rec.date = rec.invoice_date

    def print_commercial_invoice(self):
        return self.env.ref('kg_oki_sale.action_report_commercial_invoice_account').report_action(self)

    def print_delivery_advice(self):
        return self.env.ref('kg_oki_accounting.action_report_delivery_adv').report_action(self)

    def action_view_pkl(self):
        pkl = self.env['pkl.data'].search([('invoice_id', '=', self.id)])
        print(pkl)
        if len(pkl) == 1:
            return {
                'name': 'PKL',
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'pkl.data',
                'target': 'current',
                'res_id': pkl.id,
            }

    def create_pkl(self):
        action = self.env["ir.actions.actions"]._for_xml_id("kg_oki_accounting.pkl_data_action")
        form_view = [(self.env.ref('kg_oki_accounting.pkl_data_form_view').id, 'form')]
        action['views'] = form_view
        context = {
            'default_partner_id': self.partner_id.id,
            'default_picking_reference': self.payment_reference,
            'default_invoice_id': self.id,
            'default_date': self.invoice_date,
        }
        action['context'] = context
        return action

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False,
                        submenu=False):
        print("inside------->>1")
        res = super().fields_view_get(
            view_id=view_id, view_type=view_type, toolbar=toolbar,
            submenu=submenu)
            # context = self._context
            # if 'params' in context.keys():
            #     print("context.get('params')-->",context.get('params'))
            #     params = context.get('params')
            #     if 'id' in params.keys():
            #         inv = int(params.get('id'))
            #         inv_rec = self.env['account.move'].search([('id','=',inv)])
            #         if inv_rec.move_type == 'out_invoice':
            #             print("inside---->>")
            #             invoice_w_p = self.env.ref('account.account_invoices_without_payment')
            #             report_journal = self.env.ref(
            #                 'bi_print_journal_entries.journal_entry_report_id')
            #             tax_credit = self.env.ref('kg_oki_sale.action_report_tax_credit_note')
            #             invoice = self.env.ref('account.account_invoices')
            #             print("kkk-------->",res.get('toolbar', {}).get('print', []))
            #             for print_submenu in res.get('toolbar', {}).get('print', []):
            #                 print("print_id",print_submenu)
            #                 print("invoice_w_p.id-->",invoice_w_p.id)
            #                 if print_submenu['id'] == invoice_w_p.id:
            #                     print("rv--->>")
            #                     res['toolbar']['print'].remove(print_submenu)
            #                 if print_submenu['id'] == report_journal.id:
            #                     print("in--->>")
            #                     res['toolbar']['print'].remove(print_submenu)
            #                 if print_submenu['id'] == tax_credit.id:
            #                     res['toolbar']['print'].remove(print_submenu)
            #                 if print_submenu['id'] == invoice.id:
            #                     res['toolbar']['print'].remove(print_submenu)

        return res

    def action_post(self):
        """inherited to check the approval status"""
        # if self.move_type in ('out_refund','in_invoice'):
        # if self.move_type != 'entry':
        # 	if self.journal_approval_state != 'gm_approval':
        # 		raise ValidationError(_('Need Approvals before confirmation') )
        if self.move_type == 'out_invoice':
            for rec in self.invoice_line_ids:
                if not rec.sale_line_ids:
                    if rec.product_id and rec.product_id.qty_available < rec.quantity :
                        raise ValidationError('Only %s Quantity is available for the product %s.' % (
                            rec.product_id.qty_available, rec.product_id.name))
            for record in self:
                record.picking_id.invoice_id = record.id
        res = super(kg_oki_accounting, self).action_post()
        return res

    def button_draft(self):
        if self.move_type in ('out_refund', 'in_invoice'):
            self.journal_approval_state = 'draft'
        res = super(kg_oki_accounting, self).button_draft()
        return res

    @api.model
    def create(self, vals):
        if self.env.context.get('default_move_type') in ('out_refund', 'in_invoice'):
            if self.env.user.has_group('account.group_account_manager'):
                vals.update({'journal_approval_state': 'am_approval'})
                note = _(
                    'This journal entry is approved by: "%(mag)s"',
                    mag=self.env.user.partner_id.name)
                self.activity_schedule('kg_oki_accounting.approve_journal_entry_am', note=note,
                                       user_id=self.env.user.id)
        return super(kg_oki_accounting, self).create(vals)

    def approve_ac_manager(self):
        self.journal_approval_state = 'am_approval'
        note = _(
            'This journal entry is approved by: "%(mag)s"',
            mag=self.env.user.partner_id.name)
        self.activity_schedule('kg_oki_accounting.approve_journal_entry_am', note=note, user_id=self.env.user.id)

    def approve_genaral_manager(self):
        self.journal_approval_state = 'gm_approval'
        note = _(
            'This journal entry is approved by: "%(mag)s"',
            mag=self.env.user.partner_id.name)
        self.activity_schedule('kg_oki_accounting.approve_journal_entry_gm', note=note, user_id=self.env.user.id)

    def _get_invoiced_lot_values_by_product(self, product_id):
        """ Get and prepare data to show a table of invoiced lot on the invoice's report. """
        self.ensure_one()

        res = []

        if self.state == 'draft' or not self.invoice_date or self.move_type not in ('out_invoice', 'out_refund'):
            return res

        current_invoice_amls = self.invoice_line_ids.filtered(
            lambda aml: not aml.display_type and aml.product_id and aml.quantity)
        all_invoices_amls = current_invoice_amls.sale_line_ids.invoice_lines.filtered(
            lambda aml: aml.move_id.state == 'posted').sorted(lambda aml: (aml.date, aml.move_name, aml.id))
        index = all_invoices_amls.ids.index(current_invoice_amls[:1].id) if current_invoice_amls[
                                                                            :1] in all_invoices_amls else 0
        previous_amls = all_invoices_amls[:index]

        previous_qties_invoiced = previous_amls._get_invoiced_qty_per_product()
        invoiced_qties = current_invoice_amls._get_invoiced_qty_per_product()
        invoiced_products = invoiced_qties.keys()

        qties_per_lot = defaultdict(float)
        previous_qties_delivered = defaultdict(float)
        stock_move_lines = current_invoice_amls.sale_line_ids.move_ids.move_line_ids.filtered(
            lambda sml: sml.state == 'done' and sml.lot_id).sorted(lambda sml: (sml.date, sml.id))
        for sml in stock_move_lines:
            if sml.product_id not in invoiced_products:
                continue
            product = sml.product_id
            product_uom = product.uom_id
            qty_done = sml.product_uom_id._compute_quantity(sml.qty_done, product_uom)
            # print("qty_done---->>>",qty_done)

            if sml.location_id.usage == 'customer':
                print("customer---->>>")
                returned_qty = min(qties_per_lot[sml.lot_id], qty_done)
                qties_per_lot[sml.lot_id] -= returned_qty
                qty_done = returned_qty - qty_done

            previous_qty_invoiced = previous_qties_invoiced[product]
            previous_qty_delivered = previous_qties_delivered[product]
            # If we return more than currently delivered (i.e., qty_done < 0), we remove the surplus
            # from the previously delivered (and qty_done becomes zero). If it's a delivery, we first
            # try to reach the previous_qty_invoiced
            if float_compare(qty_done, 0, precision_rounding=product_uom.rounding) < 0 or \
                    float_compare(previous_qty_delivered, previous_qty_invoiced,
                                  precision_rounding=product_uom.rounding) < 0:
                previously_done = qty_done if sml.location_id.usage == 'customer' else min(
                    previous_qty_invoiced - previous_qty_delivered, qty_done)
                previous_qties_delivered[product] += previously_done
                qty_done -= previously_done

            qties_per_lot[sml.lot_id] += qty_done

        for lot, qty in qties_per_lot.items():
            if lot.product_id.id == product_id:
                # access the lot as a superuser in order to avoid an error
                # when a user prints an invoice without having the stock access
                lot = lot.sudo()
                if float_is_zero(invoiced_qties[lot.product_id], precision_rounding=lot.product_uom_id.rounding) \
                        or float_compare(qty, 0, precision_rounding=lot.product_uom_id.rounding) <= 0:
                    continue
                invoiced_lot_qty = min(qty, invoiced_qties[lot.product_id])
                invoiced_qties[lot.product_id] -= invoiced_lot_qty
                res.append({
                    'product_name': lot.product_id.display_name,
                    'quantity': formatLang(self.env, invoiced_lot_qty, dp='Product Unit of Measure'),
                    'uom_name': lot.product_uom_id.name,
                    'lot_name': lot.name,
                    'lot_id': lot.id,
                    'product_id': lot.product_id.id
                })

        return res


    @api.model
    def _search_default_journal(self, journal_types):
            company_id = self._context.get('default_company_id', self.env.company.id)
            domain = [('company_id', '=', company_id), ('type', 'in', journal_types)]

            journal = None
            if self._context.get('default_currency_id'):
                currency_domain = domain + [('currency_id', '=', self._context['default_currency_id'])]
                journal = self.env['account.journal'].search(currency_domain, limit=1)

            if not journal:
                if self._context.get('default_move_type') == 'entry':
                    domain += [('is_misc','=',True)]
                journal = self.env['account.journal'].search(domain, limit=1)
            if not journal:
                company = self.env['res.company'].browse(company_id)

                error_msg = _(
                    "No journal could be found in company %(company_name)s for any of those types: %(journal_types)s",
                    company_name=company.display_name,
                    journal_types=', '.join(journal_types),
                )
                raise UserError(error_msg)
            return journal

class kg_oki_accounting_line(models.Model):
    _inherit = 'account.move.line'

    # pr_name = fields.Many2one('product.product')

    # @api.onchange('pr_name')
    # def get_pr_code(self):
    # 	if self.pr_name:
    # 		self.product_id = self.pr_name.id

    date_diff = fields.Integer('Date difference', compute='compute_date_diff')
    # sql_date_diff = fields.Integer('SQL Date difference', related='date_diff', store=True)
    sql_date_diff_2 = fields.Integer('SQL Date difference', related='date_diff', store=True)
    price_unit = fields.Float(string='Unit Price',  digits=(16, 3))


    # @api.depends('move_id.invoice_date_due','date')
    def compute_date_diff(self):
        for rec in self:
            print(rec.sql_date_diff_2, rec.date_maturity)
            if rec.move_id.invoice_date_due and rec.move_id.invoice_date_due < date.today():
                delta = date.today() - rec.move_id.invoice_date_due
                rec.date_diff = delta.days
            else:
                rec.date_diff = 0

    @api.onchange('product_id')
    def get_pr_name(self):
        if self.product_id:
            self.name = self.product_id.name
