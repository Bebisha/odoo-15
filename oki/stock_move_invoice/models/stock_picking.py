# -*- coding: utf-8 -*-
from collections import defaultdict
from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta

from odoo import fields, models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'
    invoice_count = fields.Integer(string='Invoices', compute='_compute_invoice_count')
    operation_code = fields.Selection(related='picking_type_id.code')
    is_return = fields.Boolean()
    is_credit_approve = fields.Boolean('IS Confirm', copy=False)
    is_credit_req = fields.Boolean('IS Confirm', copy=False)
    is_create_invoice = fields.Boolean(default=False, copy=False)

    def _compute_invoice_count(self):
        """This compute function used to count the number of invoice for the picking"""
        for picking_id in self:
            move_ids = picking_id.env['account.move'].search([('invoice_origin', '=', picking_id.name)])
            if move_ids:
                self.invoice_count = len(move_ids)
            else:
                self.invoice_count = 0

    def _action_done(self):
        """Call `_action_done` on the `stock.move` of the `stock.picking` in `self`.
        This method makes sure every `stock.move.line` is linked to a `stock.move` by either
        linking them to an existing one or a newly created one.

        If the context key `cancel_backorder` is present, backorders won't be created.

        :return: True
        :rtype: bool
        """
        self._check_company()

        todo_moves = self.mapped('move_lines').filtered(
            lambda self: self.state in ['draft', 'waiting', 'partially_available', 'assigned', 'confirmed'])
        for picking in self:
            if picking.owner_id:
                picking.move_lines.write({'restrict_partner_id': picking.owner_id.id})
                picking.move_line_ids.write({'owner_id': picking.owner_id.id})
        todo_moves._action_done(cancel_backorder=self.env.context.get('cancel_backorder'))
        self.write({'priority': '0'})

        # if incoming moves make other confirmed/partially_available moves available, assign them
        done_incoming_moves = self.filtered(lambda p: p.picking_type_id.code == 'incoming').move_lines.filtered(
            lambda m: m.state == 'done')
        done_incoming_moves._trigger_assign()

        self._send_confirmation_email()
        return True

    def button_validate(self):
        next_sequence = []
        if self.picking_type_id.code == 'outgoing':
            for rec in self:
                start_date = rec.date_done.replace(day=1)
                end_date = start_date + relativedelta(months=1) - timedelta(days=1)
                acc_moves = self.env['account.move'].search([
                    ('move_type', '=', 'entry'),
                    ('date', '>=', start_date),
                    ('date', '<=', end_date)
                ])
                last_entries = defaultdict(lambda: None)
                for move in acc_moves:
                    if move.name:
                        year_month = (move.date.year, move.date.month)
                        existing_sequences = [int(seq[-4:]) for seq in last_entries.values()
                                              if seq and seq.startswith(f"STJ/{year_month[0]}/{year_month[1]:02}/")]
                        max_sequence_number = max(existing_sequences) if existing_sequences else 0
                        sequence_number = max_sequence_number + 1
                        last_entries[year_month] = f"STJ/{year_month[0]}/{year_month[1]:02}/{sequence_number:04}"
                year_months = {(rec.date_done.year, rec.date_done.month) for rec in self}
                for year_month in year_months:
                    if last_entries[year_month] is None:
                        last_entries[year_month] = f"STJ/{year_month[0]}/{year_month[1]:02}/0001"
                for year_month, sequence in last_entries.items():
                    next_sequence = sequence
                if len(rec.sale_id) == 1:
                    if rec.sale_id.state != 'approved':
                        raise UserError(_("Need accounts approval before validation"))

        for line in self.move_lines.stock_valuation_layer_ids:
            line.account_move_id.date = self.date_done
            line.stock_move_id.date = self.date_done

        return_val = self.env.context.get('is_return')
        res = super(StockPicking, self).button_validate()
        for rec in self:
            if self.picking_type_id.code == 'outgoing' and not self.is_return and not self.is_create_invoice:
                self.create_invoice()
                self.is_create_invoice = True
            if self.picking_type_id.code == 'incoming' and not self.is_return and not self.is_create_invoice:
                self.purchase_id.action_create_invoice()
                self.is_create_invoice = True
            if self.picking_type_id.code == 'incoming' and self.is_return and not self.is_create_invoice:
                self.create_customer_credit()
                self.is_create_invoice = True
            if self.picking_type_id.code == 'outgoing' and self.is_return and not self.is_create_invoice:
                self.purchase_id.action_create_invoice()
                self.is_create_invoice = True
            if rec.date_done:
                current_date = datetime.now()
                if rec.date_done.year < current_date.year or rec.date_done.month < current_date.month:
                    if not rec.is_sequence and rec.picking_type_id.code == 'outgoing':
                        return {
                            'name': _('Warning'),
                            'type': 'ir.actions.act_window',
                            'view_mode': 'form',
                            'res_model': 'update.sequence.wizard',
                            'target': 'new',
                            'context': {'default_picking_id': rec.id, 'default_sequence': next_sequence}
                        }
        return res

    def credit_approve(self):
        for rec in self:
            rec.is_credit_approve = True
            rec.partner_id.over_credit = True
            activity_type = self.env.ref('kg_oki_sale.approve_notification')
            res_id = self.id
            res_model = 'stock.picking'
            activitie = self.env['mail.activity'].search(
                [('activity_type_id', '=', activity_type.id), ('res_model', '=', res_model),
                 ('res_id', '=', res_id), ('user_id', '!=', self.env.user.id)])
            for act in activitie:
                act.unlink()
            activitie = self.env['mail.activity'].search(
                [('activity_type_id', '=', activity_type.id), ('res_model', '=', res_model),
                 ('res_id', '=', res_id), ('user_id', '=', self.env.user.id)])
            for act in activitie:
                act.action_feedback()
            # body = _(
            #     'Over credit approved by "%(mag)s"',
            #     mag=rec.env.user.partner_id.name)
            # rec.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=rec.env.user.id)

    def req_credit_approve(self):
        print("req_credit_approve--->>")
        for picking_id in self:
            if picking_id.picking_type_id.code == 'outgoing':
                customer_journal_id = picking_id.company_id.customer_journal_id.id or False
                if not customer_journal_id:
                    raise UserError(_("Please configure the journal from settings"))
                invoice_line_list = []
                for move_ids_without_package in picking_id.move_ids_without_package:
                    if move_ids_without_package.quantity_done > 0:
                        vals = (0, 0, {
                            'name': move_ids_without_package.description_picking,
                            'product_id': move_ids_without_package.product_id.id,
                            'price_unit': move_ids_without_package.sale_line_id.price_unit,
                            'account_id': move_ids_without_package.product_id.property_account_income_id.id if move_ids_without_package.product_id.property_account_income_id
                            else move_ids_without_package.product_id.categ_id.property_account_income_categ_id.id,
                            'tax_ids': [(6, 0, [picking_id.company_id.account_sale_tax_id.id])],
                            'quantity': move_ids_without_package.quantity_done,
                            # 'cost': move_ids_without_package.sale_line_id.purchase_price,
                            'sale_discount': move_ids_without_package.sale_line_id.discount,
                            'discount': move_ids_without_package.sale_line_id.discount,
                            # 'sale_line_ids': [(6, 0, [move_ids_without_package.sale_line_id.id])],
                        })
                        invoice_line_list.append(vals)
                invoice = picking_id.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'invoice_origin': picking_id.name,
                    'invoice_user_id': self.sale_id.user_id.id,
                    'narration': picking_id.name,
                    'partner_id': picking_id.partner_id.id,
                    'currency_id': picking_id.env.user.company_id.currency_id.id,
                    'journal_id': int(customer_journal_id),
                    'payment_reference': picking_id.name,
                    'picking_id': picking_id.id,
                    'invoice_line_ids': invoice_line_list,
                    'invoice_incoterm_id': self.sale_id.incoterm.id,
                    'invoice_payment_term_id': self.sale_id.payment_term_id.id,
                    'pdc_terms': self.partner_id.pdc_terms,

                })
                result = invoice.check_limit_rqst()
                if result:
                    user_id = self.env['res.users'].search([])
                    for rec in user_id:
                        if rec.has_group('account.group_account_manager'):
                            body = _(
                                'Please do the approval of Over credit for the customer "%(mag)s"',
                                mag=self.partner_id.name)
                            self.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=rec.id)
                    invoice.unlink()
                    self.is_credit_req = True

    def create_invoice(self):
        """This is the function for creating customer invoice
        from the picking"""
        # self.ensure_once()
        for picking_id in self:
            current_user = self.env.uid
            if picking_id.picking_type_id.code == 'outgoing':
                customer_journal_id = picking_id.company_id.customer_journal_id.id or False
                if not customer_journal_id:
                    raise UserError(_("Please configure the journal from settings"))
                invoice_line_list = []
                sale_id = self.env['sale.order']
                lot_cost_by_product = {}
                for move_line in picking_id.move_line_nosuggest_ids:
                    if move_line.lot_id:
                        lot_cost_by_product[move_line.product_id.id] = move_line.lot_id.landed_cost

                for move_ids_without_package in picking_id.move_ids_without_package:
                    sale_id = move_ids_without_package.sale_line_id.order_id
                    if move_ids_without_package.quantity_done > 0:
                        product_id = move_ids_without_package.product_id.id
                        lot_cost = lot_cost_by_product.get(product_id, 0)
                        tax = self.env['account.tax'].search([('amount','=',0),('type_tax_use','=','sale'),('name','=','VAT 0%')],limit=1)
                        vals = (0, 0, {
                            'name': move_ids_without_package.description_picking,
                            'product_id': move_ids_without_package.product_id.id,
                            'product_uom_id': move_ids_without_package.product_id.uom_id.id,
                            'price_unit': move_ids_without_package.sale_line_id.price_unit,
                            'account_id': move_ids_without_package.product_id.property_account_income_id.id if move_ids_without_package.product_id.property_account_income_id
                            else move_ids_without_package.product_id.categ_id.property_account_income_categ_id.id,
                            'tax_ids': [(6, 0, [move_ids_without_package.sale_line_id.tax_id.id if move_ids_without_package.sale_line_id.tax_id.id else tax.id])],
                            'quantity': move_ids_without_package.quantity_done,
                            'cost': lot_cost,
                            'sale_discount': move_ids_without_package.sale_line_id.discount,
                            'discount': move_ids_without_package.sale_line_id.discount,
                            'sale_line_ids': [(6, 0, [move_ids_without_package.sale_line_id.id])],
                        })
                        invoice_line_list.append(vals)
                for line in sale_id.order_line:
                    if line.product_id.detailed_type == 'service':
                        vals = (0, 0, {
                            'name': line.product_id.name,
                            'product_id': line.product_id.id,
                            'price_unit': line.price_unit,
                            'account_id': line.product_id.property_account_income_id.id if line.product_id.property_account_income_id
                            else line.product_id.categ_id.property_account_income_categ_id.id,
                            'tax_ids': [(6, 0, [sale_id.company_id.account_sale_tax_id.id])],
                            'quantity': line.product_uom_qty,
                            'sale_discount': line.discount,
                            'discount': line.discount,
                            'sale_line_ids': [(6, 0, [line.id])],
                        })
                        line.qty_delivered = line.product_uom_qty
                        invoice_line_list.append(vals)
                invoice = picking_id.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'invoice_date': datetime.today(),
                    'attention_id': self.sale_id.attention_id.id,
                    'invoice_origin': picking_id.name,
                    'invoice_user_id': self.sale_id.user_id.id,
                    'narration': picking_id.name,
                    'partner_id': picking_id.partner_id.id,
                    'currency_id': self.sale_id.currency_id.id if len(self.sale_id) == 1 else self.env.company.currency_id.id,
                    'journal_id': int(customer_journal_id),
                    'payment_reference': picking_id.name,
                    'picking_id': picking_id.id,
                    'invoice_line_ids': invoice_line_list,
                    'invoice_incoterm_id': self.sale_id.incoterm.id,
                    'invoice_payment_term_id': self.sale_id.payment_term_id.id,
                    'pdc_terms': self.partner_id.pdc_terms,
                    'sale_id': sale_id.id,
                    'ref': sale_id.client_order_ref
                })
                print("sfffffffffff")
                invoice.check_warning()
                invoice.check_limit()
                invoice.check_pdc()
                invoice.invoice_due()
                print("invoice--->",invoice)
                self.sale_id.write({'invoice_pick_ids': [(6, 0, invoice.ids)]})
                self.sale_id.invoice_pick_ids = [(6, 0, invoice.ids)]
                # invoice.action_post()
                if self.is_credit_approve == True:
                    self.partner_id.over_credit = False
                    self.is_credit_approve = False
                return invoice

    def create_bill(self):
        """This is the function for creating vendor bill
                from the picking"""
        for picking_id in self:
            current_user = self.env.uid
            if picking_id.picking_type_id.code == 'incoming':
                po_ref = ''
                vendor_journal_id = picking_id.company_id.vendor_journal_id.id or False
                if not vendor_journal_id:
                    raise UserError(_("Please configure the journal from the settings."))
                invoice_line_list = []
                date = fields.Date.today()
                for move_ids_without_package in picking_id.move_ids_without_package:
                    po_ref = move_ids_without_package.purchase_line_id.order_id.name
                    incoterm_id = move_ids_without_package.purchase_line_id.order_id.incoterm_id.id
                    payment_term_id = move_ids_without_package.purchase_line_id.order_id.payment_term_id.id
                    company_currency = self.env.company.currency_id
                    vals = (0, 0, {
                        'name': move_ids_without_package.description_picking,
                        'product_id': move_ids_without_package.product_id.id,
                        'price_unit': move_ids_without_package.purchase_line_id.currency_id._convert(
                            move_ids_without_package.purchase_line_id.price_unit,
                            company_currency,
                            move_ids_without_package.purchase_line_id.company_id, date,
                            round=False),
                        'account_id': self.env['account.account'].with_company(picking_id.company_id).search([
                            ('id', '=', move_ids_without_package.product_id.property_account_expense_id.id),
                            '|',
                            ('company_id', '=', picking_id.company_id.id),
                            ('company_id', '=', False)
                        ], limit=1).id or
                                      self.env['account.account'].with_company(picking_id.company_id).search([
                                          ('id', '=',
                                           move_ids_without_package.product_id.categ_id.property_account_expense_categ_id.id),
                                          '|',
                                          ('company_id', '=', picking_id.company_id.id),
                                          ('company_id', '=', False)
                                      ], limit=1).id,
                        'tax_ids': [(6, 0, [picking_id.company_id.account_purchase_tax_id.id])],
                        'quantity': move_ids_without_package.quantity_done,
                        'product_uom_id': move_ids_without_package.purchase_line_id.product_uom,
                        'tax_ids': [(6, 0, move_ids_without_package.purchase_line_id.taxes_id.ids)],
                        'analytic_account_id': move_ids_without_package.purchase_line_id.account_analytic_id.id,
                        'analytic_tag_ids': [(6, 0, move_ids_without_package.purchase_line_id.analytic_tag_ids.ids)],
                        'purchase_line_id': move_ids_without_package.purchase_line_id.id,
                        'discount': move_ids_without_package.purchase_line_id.discount,
                    })

                    invoice_line_list.append(vals)
                invoice = picking_id.env['account.move'].create({
                    'move_type': 'in_invoice',
                    'invoice_date': self.date_done,
                    'invoice_origin': picking_id.name,
                    'invoice_user_id': current_user,
                    'narration': picking_id.name,
                    'partner_id': picking_id.partner_id.id,
                    'currency_id': picking_id.env.user.company_id.currency_id.id,
                    'journal_id': int(vendor_journal_id),
                    'payment_reference': po_ref,
                    'invoice_incoterm_id': incoterm_id,
                    'invoice_payment_term_id': payment_term_id,
                    'picking_id': picking_id.id,
                    'invoice_line_ids': invoice_line_list
                })
                return invoice

    def create_customer_credit(self):
        """This is the function for creating customer credit note
                from the picking"""
        for picking_id in self:
            current_user = picking_id.env.uid
            if picking_id.picking_type_id.code == 'incoming':
                customer_journal_id = picking_id.company_id.customer_journal_id.id or False
                if not customer_journal_id:
                    raise UserError(_("Please configure the journal from settings"))
                invoice_line_list = []
                for move_ids_without_package in picking_id.move_ids_without_package:
                    vals = (0, 0, {
                        'name': move_ids_without_package.description_picking,
                        'product_id': move_ids_without_package.product_id.id,
                        'price_unit': move_ids_without_package.sale_line_id.price_unit,
                        'account_id': move_ids_without_package.product_id.property_account_income_id.id if move_ids_without_package.product_id.property_account_income_id
                        else move_ids_without_package.product_id.categ_id.property_account_income_categ_id.id,
                        'tax_ids': [(6, 0, [picking_id.company_id.account_sale_tax_id.id])],
                        'quantity': move_ids_without_package.product_uom_qty,
                    })
                    invoice_line_list.append(vals)
                invoice = picking_id.env['account.move'].create({
                    'move_type': 'out_refund',
                    'invoice_origin': picking_id.name,
                    'invoice_user_id': current_user,
                    'narration': picking_id.name,
                    'partner_id': picking_id.partner_id.id,
                    'currency_id': picking_id.env.user.company_id.currency_id.id,
                    'journal_id': int(customer_journal_id),
                    'payment_reference': picking_id.name,
                    'picking_id': picking_id.id,
                    'invoice_line_ids': invoice_line_list
                })
                return invoice

    def create_vendor_credit(self):
        """This is the function for creating refund
                from the picking"""
        for picking_id in self:
            current_user = self.env.uid
            if picking_id.picking_type_id.code == 'outgoing':
                vendor_journal_id = picking_id.company_id.vendor_journal_id.id or False
                if not vendor_journal_id:
                    raise UserError(_("Please configure the journal from the settings."))
                invoice_line_list = []
                for move_ids_without_package in picking_id.move_ids_without_package:
                    vals = (0, 0, {
                        'name': move_ids_without_package.description_picking,
                        'product_id': move_ids_without_package.product_id.id,
                        'price_unit': move_ids_without_package.product_id.lst_price,
                        'account_id': move_ids_without_package.product_id.property_account_income_id.id if move_ids_without_package.product_id.property_account_income_id
                        else move_ids_without_package.product_id.categ_id.property_account_income_categ_id.id,
                        'tax_ids': [(6, 0, [picking_id.company_id.account_purchase_tax_id.id])],
                        'quantity': move_ids_without_package.quantity_done,
                    })
                    invoice_line_list.append(vals)
                    invoice = picking_id.env['account.move'].create({
                        'move_type': 'in_refund',
                        'invoice_origin': picking_id.name,
                        'invoice_user_id': current_user,
                        'narration': picking_id.name,
                        'partner_id': picking_id.partner_id.id,
                        'currency_id': picking_id.env.user.company_id.currency_id.id,
                        'journal_id': int(vendor_journal_id),
                        'payment_reference': picking_id.name,
                        'picking_id': picking_id.id,
                        'invoice_line_ids': invoice_line_list
                    })
                    return invoice

    def action_open_picking_invoice(self):
        """This is the function of the smart button which redirect to the
        invoice related to the current picking"""
        return {
            'name': 'Invoices',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('invoice_origin', '=', self.name)],
            'context': {'create': False},
            'target': 'current'
        }


class StockReturnInvoicePicking(models.TransientModel):
    _inherit = 'stock.return.picking'

    def _create_returns(self):
        """in this function the picking is marked as return"""
        new_picking, pick_type_id = super(StockReturnInvoicePicking, self)._create_returns()
        picking = self.env['stock.picking'].browse(new_picking)
        picking.write({'is_return': True})
        return new_picking, pick_type_id
