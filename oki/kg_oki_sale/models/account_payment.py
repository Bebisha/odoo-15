from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError


class AccountPaymentInherit(models.Model):
    _inherit = 'account.payment'

    # == Payment difference fields ==

    payment_difference = fields.Monetary(string='Amount  Difference', compute='_compute_amount_difference')

    payment_difference_handling = fields.Selection([
        ('open', 'Keep open'),
        ('reconcile', 'Mark as fully paid'),
    ], default='open', string="Payment Difference Handling")
    writeoff_account_id = fields.Many2one('account.account', string="Difference Account", copy=False, )
    writeoff_label = fields.Char(string='Journal Item Label', default='Write-Off')
    check_num = fields.Char()
    check_date = fields.Date()
    available_cust_bank_ids = fields.Many2many(
        comodel_name='res.partner.bank',
        compute='_compute_available_cust_bank_ids',
    )
    cust_bank_id = fields.Many2one(
        comodel_name='res.partner.bank',
    )

    @api.depends('partner_id', 'company_id', 'payment_type', 'destination_journal_id', 'is_internal_transfer')
    def _compute_available_cust_bank_ids(self):
        for pay in self:
            if pay.payment_type == 'inbound':
                pay.available_cust_bank_ids = pay.partner_id.bank_ids \
                    .filtered(lambda x: x.company_id.id in (False, pay.company_id.id))._origin
            else:
                pay.available_cust_bank_ids = False


    @api.constrains('payment_difference_handling')
    def validation_error(self):
        """ set validation error for keep open"""
        total_allocation = sum(self.payment_lines_ids.mapped('allocated_amount'))
        if total_allocation > self.amount:
            # if self.payment_difference_handling == 'open':
                raise ValidationError(
                    'Allocated amount is more than the amount received.Make amount received equal to or greater than amount allocated.')

    @api.depends('amount', 'payment_lines_ids')
    def _compute_amount_difference(self):
        total_allocation = sum(self.payment_lines_ids.mapped('allocated_amount'))
        self.payment_difference = total_allocation - self.amount

    def write(self, vals):
        """ supering write function to set the journal entry write off account """
        writeoff_account_id = vals.get('writeoff_account_id')
        result = super(AccountPaymentInherit, self).write(vals)
        if 'writeoff_account_id' in vals:
            if self.line_ids[2]:
                move_line_to_update = self.line_ids[2]
                move_line_to_update.write({
                    'account_id': writeoff_account_id,
                })
        return result

    def _prepare_move_line_default_vals(self, write_off_line_vals=None):
        ''' Prepare the dictionary to create the default account.move.lines for the current payment.
        :param write_off_line_vals: Optional dictionary to create a write-off account.move.line easily containing:
            * amount:       The amount to be added to the counterpart amount.
            * name:         The label to set on the line.
            * account_id:   The account on which create the write-off.
        :return: A list of python dictionary to be passed to the account.move.line's 'create' method.
        '''
        self.ensure_one()
        write_off_line_vals = write_off_line_vals or {}

        if not self.outstanding_account_id:
            raise UserError(_(
                "You can't create a new payment without an outstanding payments/receipts account set either on the company or the %s payment method in the %s journal.",
                self.payment_method_line_id.name, self.journal_id.display_name))

        # Compute amounts.

        write_off_amount_currency = write_off_line_vals.get('amount', 0.0)

        if self.payment_type == 'inbound':
            # Receive money.
            liquidity_amount_currency = self.amount
        elif self.payment_type == 'outbound':
            # Send money.
            liquidity_amount_currency = -self.amount
            write_off_amount_currency *= -1
        else:
            liquidity_amount_currency = write_off_amount_currency = 0.0

        write_off_balance = self.currency_id._convert(
            write_off_amount_currency,
            self.company_id.currency_id,
            self.company_id,
            self.date,
        )
        liquidity_balance = self.currency_id._convert(
            liquidity_amount_currency,
            self.company_id.currency_id,
            self.company_id,
            self.date,
        )

        counterpart_amount_currency = -liquidity_amount_currency - write_off_amount_currency
        counterpart_balance = -liquidity_balance - write_off_balance
        currency_id = self.currency_id.id

        if self.is_internal_transfer:
            if self.payment_type == 'inbound':
                liquidity_line_name = _('Transfer to %s', self.journal_id.name)
            else:  # payment.payment_type == 'outbound':
                liquidity_line_name = _('Transfer from %s', self.journal_id.name)
        else:
            liquidity_line_name = self.payment_reference

        # Compute a default label to set on the journal items.

        payment_display_name = self._prepare_payment_display_name()

        default_line_name = self.env['account.move.line']._get_default_line_name(
            _("Internal Transfer") if self.is_internal_transfer else payment_display_name[
                '%s-%s' % (self.payment_type, self.partner_type)],
            self.amount,
            self.currency_id,
            self.date,
            partner=self.partner_id,
        )

        line_vals_list = [
            # Liquidity line.
            {
                'name': liquidity_line_name or default_line_name,
                'date_maturity': self.date,
                'amount_currency': liquidity_amount_currency,
                'currency_id': currency_id,
                'debit': liquidity_balance if liquidity_balance > 0.0 else 0.0,
                'credit': -liquidity_balance if liquidity_balance < 0.0 else 0.0,
                'partner_id': self.partner_id.id,
                'account_id': self.outstanding_account_id.id,
            },
            # Receivable / Payable.
            {
                'name': self.payment_reference or default_line_name,
                'date_maturity': self.date,
                'amount_currency': counterpart_amount_currency,
                'currency_id': currency_id,
                'debit': counterpart_balance if counterpart_balance > 0.0 else 0.0,
                'credit': -counterpart_balance if counterpart_balance < 0.0 else 0.0,
                'partner_id': self.partner_id.id,
                'account_id': self.destination_account_id.id,
            },
        ]
        if not self.currency_id.is_zero(write_off_amount_currency):
            # Write-off line.
            line_vals_list.append({
                'name': write_off_line_vals.get('name') or default_line_name,
                'amount_currency': write_off_amount_currency,
                'currency_id': currency_id,
                'debit': write_off_balance if write_off_balance > 0.0 else 0.0,
                'credit': -write_off_balance if write_off_balance < 0.0 else 0.0,
                'partner_id': self.partner_id.id,
                'account_id': write_off_line_vals.get('account_id'),
            })

        # Payments form

        # Balance Amount

        write_off_amount_currency_payment = self.payment_difference
        write_off_balance_payment = self.currency_id._convert(
            write_off_amount_currency_payment,
            self.company_id.currency_id,
            self.company_id,
            self.date,
        )

        # Counter Part

        counterpart_amount_currency_payments = - liquidity_amount_currency - write_off_amount_currency_payment
        counterpart_balance_payment = -liquidity_balance - write_off_balance_payment

        if self.payment_difference_handling == 'reconcile':
            line_vals_list = [
                # Liquidity line.
                {
                    'name': liquidity_line_name or default_line_name,
                    'date_maturity': self.date,
                    'amount_currency': liquidity_amount_currency,
                    'currency_id': currency_id,
                    'debit': liquidity_balance if liquidity_balance > 0.0 else 0.0,
                    'credit': -liquidity_balance if liquidity_balance < 0.0 else 0.0,
                    'partner_id': self.partner_id.id,
                    'account_id': self.outstanding_account_id.id,
                },
                # Receivable / Payable.
                {
                    'name': self.payment_reference or default_line_name,
                    'date_maturity': self.date,
                    'amount_currency': counterpart_amount_currency_payments,
                    'currency_id': currency_id,
                    'debit': counterpart_balance_payment if counterpart_balance_payment > 0.0 else 0.0,
                    'credit': -counterpart_balance_payment if counterpart_balance_payment < 0.0 else 0.0,
                    'partner_id': self.partner_id.id,
                    'account_id': self.destination_account_id.id,
                },
                # Write off
                {
                    'name': self.writeoff_label,
                    'amount_currency': write_off_amount_currency_payment,
                    'currency_id': currency_id,
                    'debit': write_off_balance_payment if write_off_balance_payment > 0.0 else 0.0,
                    'credit': -write_off_balance_payment if write_off_balance_payment < 0.0 else 0.0,
                    'partner_id': self.partner_id.id,
                    'account_id': self.writeoff_account_id.id,
                }
            ]
        return line_vals_list

    @api.onchange('payment_type')
    def get_partner_id(self):
        if self.payment_type == 'inbound':
            for rec in self:
                return {'domain': {'partner_id': [('customer_rank', '>', 0)]}}
        if self.payment_type == 'outbound':
            for rec in self:
                return {'domain': {'partner_id': [('supplier_rank', '>', 0)]}}
