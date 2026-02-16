# -*- coding: utf-8 -*-
import ast
import base64

from odoo import models, fields, api, _, Command
import json
from ast import literal_eval
from odoo.exceptions import AccessError, UserError, ValidationError
from datetime import datetime, timedelta

SALE_ORDER_STATE = [
    ('draft', "Quotation"),
    ('sent', "Quotation Sent"),
    ('sale', "Sales Order"),
    ('approved', "Approved"),
    ('cancel', "Cancelled"),
]


class kg_oki_sale(models.Model):
    _inherit = 'sale.order'

    def copy(self, default=None):
        self.ensure_one()
        if default is None:
            default = {}
        limit_amount = self.company_id.quotation_limit
        if self.amount_total > float(limit_amount):
            default['approve_status'] = True
        default['picking_type_id'] = self.picking_type_id.id
        return super(kg_oki_sale, self).copy(default)

    customer_type = fields.Selection([('new', 'New'), ('existing', 'Existing')], default="existing")
    customer_name = fields.Char()
    new_street = fields.Char()
    new_street2 = fields.Char()
    new_zip = fields.Char(change_default=True)
    new_city = fields.Char()
    new_state_id = fields.Many2one("res.country.state", string='State', ondelete='restrict')
    new_country_id = fields.Many2one('res.country', string='Country', ondelete='restrict')
    new_payment_term = fields.Char(copy=False)
    approve_status = fields.Boolean(default=False, copy=False)
    approve_state = fields.Selection(
        [('not_approved', 'Not Approved'), ('need_approval', 'Need Approval'), ('approved', 'Approved')],
        default='not_approved', copy=False)
    delivery_status = fields.Selection(
        [('not_delivered', 'Not Delivered'), ('partialy_delivered', 'Partialy Delivered'),
         ('fully_delivered', 'Fully Delivered')],
        default='not_delivered', copy=False, compute='get_delivery_status')
    compute_status = fields.Boolean(compute='compute_approval_status', default=False)
    ship_via = fields.Char()
    ship_from = fields.Char()
    pdc_terms = fields.Selection(
        [('mandatory_advance', 'Mandatory Advance'), ('PDC', 'PDC'), ('NET', 'NET'), ('CAD', 'CAD'),
         ('ME CDC', 'ME CDC'),
         ('advance', 'ADVANCE'), ('pdcadv', 'PDCADV'), ('PDC AD', 'PDC AD'), ('ADV', 'ADV')],
        string='PDC Terms')

    vendor_id = fields.Many2one('res.partner')
    is_created_customer = fields.Boolean(default=False, copy=False)

    shipping_policy = fields.Text(copy=False)
    po_created = fields.Boolean(default=False, copy=False)
    po_ref = fields.Many2one('purchase.order', copy=False)
    po_reference = fields.Char()
    show_image = fields.Boolean(default=False, copy=False)
    air_freight = fields.Monetary()

    partner_id = fields.Many2one(
        'res.partner', string='Customer', readonly=True,
        states={'draft': [('readonly', False)], 'sent': [('readonly', False)]}, index=True, required=False,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]", )

    pricelist_id = fields.Many2one(
        'product.pricelist', string='Currency', check_company=True,  # Unrequired company
        required=False, readonly=True, states={'draft': [('readonly', False)], 'sent': [('readonly', False)]},
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]", tracking=1,
        help="If you change the pricelist, only newly added lines will be affected.")

    partner_invoice_id = fields.Many2one(
        'res.partner', string='Invoice Address',
        readonly=True, required=False,
        states={'draft': [('readonly', False)], 'sent': [('readonly', False)], 'sale': [('readonly', False)]},
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]", )

    partner_shipping_id = fields.Many2one(
        'res.partner', string='Delivery Address', readonly=True, required=False,
        states={'draft': [('readonly', False)], 'sent': [('readonly', False)], 'sale': [('readonly', False)]},
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]", )

    picking_type_id = fields.Many2one('stock.picking.type', copy=False, string="Warehouse")
    user_config = fields.Many2one('res.users')

    limit_amount = fields.Boolean('Limit Amount', compute='compute_limit_amount', copy=False)
    approve_activity = fields.Boolean('Approve', compute='compute_activity_create', store=True, copy=False)
    is_confirm = fields.Boolean('IS Confirm', copy=False)
    is_approve = fields.Boolean('Is Approve', default=False, copy=False)
    is_new_customer = fields.Boolean('Is New Customer', default=False, copy=False)
    reference = fields.Char(string='Reference')
    amount_words = fields.Char(string='Amount in Words', compute='amount_in_words')
    attention_id = fields.Many2one('res.partner')
    currency_rate = fields.Float()
    is_change_currency = fields.Boolean(default=False)
    qtn_reference = fields.Char()
    so_reference = fields.Char()
    date_order = fields.Date(string='Order Date', required=True, readonly=True, index=True,
                             states={'draft': [('readonly', False)], 'sent': [('readonly', False)]}, copy=False,
                             default=fields.Datetime.now,
                             help="Creation date of draft/sent orders,\nConfirmation date of confirmed orders.")
    signed_on = fields.Date('Signed On', help='Date of the signature.', copy=False)

    commitment_date = fields.Date('Delivery Date', copy=False,
                                  states={'done': [('readonly', True)], 'cancel': [('readonly', True)]},
                                  help="This is the delivery date promised to the customer. "
                                       "If set, the delivery order will be scheduled based on "
                                       "this date rather than product lead times.")
    expected_date = fields.Date("Expected Date", compute='_compute_expected_date', store=False,
                                # Note: can not be stored since depends on today()
                                help="Delivery date you can promise to the customer, computed from the minimum lead time of the order lines.")

    effective_date = fields.Date("Effective Date", compute='_compute_effective_date', store=True,
                                 help="Completion date of the first delivery order.")
    validity_date = fields.Date(string='Expiration', required=False, readonly=True, copy=False,
                                states={'draft': [('readonly', False), ('required', False)],
                                        'sent': [('readonly', False)]}, default=False)
    llc_cust_id = fields.Many2many('res.partner', string='sub customer')
    create_fze = fields.Boolean(default=False, copy=False)
    grv_line_ids = fields.One2many(
        comodel_name='grvn.lines',
        inverse_name='sale_id',
        readonly=True)
    lsp_line_ids = fields.One2many(
        comodel_name='lspn.lines',
        inverse_name='sale_id',
        readonly=True)

    grv_option_ids = fields.One2many('grv.optional.lines', inverse_name='sale_id', readonly=True)
    lsp_option_ids = fields.One2many('lsp.optional.lines', 'sale_id', readonly=True)

    state = fields.Selection(
        selection=SALE_ORDER_STATE,
        string="Status",
        readonly=True, copy=False, index=True,
        tracking=3,
        default='draft')

    def set_actual_cost_visibility(self):
            if self.env.user.has_group('sales_team.group_sale_manager'):
               return True
            else:
                return False

    is_show_actual_cost = fields.Boolean(default=set_actual_cost_visibility)



    def get_delivery_status(self):
        for rec in self:
            actual_picking = rec.picking_ids.filtered(lambda l: l.state != 'cancel')
            if len(rec.picking_ids) == 0:
                rec.delivery_status = 'not_delivered'
            else:
                picking = rec.picking_ids.filtered(lambda l: l.state == 'done')
                if len(actual_picking) == len(picking):
                    rec.delivery_status = 'fully_delivered'
                elif len(rec.picking_ids.filtered(lambda l: l.state not in ['done', 'cancel'])) > 0:
                    rec.delivery_status = 'partialy_delivered'

    def action_remove_vat(self):
        """ action to remove order line vat """
        for orderline in self.order_line:
            orderline.tax_id = False

    def action_accounts_approve(self, records):
        """Function to approve accounts in batches."""
        non_sale_orders = records.filtered(lambda sale: sale.state != 'sale')
        if non_sale_orders:
            raise ValidationError(
                f"You have selected orders that are not in the 'Sale Order' state. The following orders cannot be approved: {', '.join(non_sale_orders.mapped('name'))}"
            )
        records.filtered(lambda sale: sale.state == 'sale').action_approve()

    def action_approve(self):
        activity = self.env.ref('kg_oki_sale.approve_sales_order_account')
        for rec in self:
            activitie = self.env['mail.activity'].search(
                [('activity_type_id', '=', activity.id), ('res_id', '=', rec.id)])
            for act in activitie:
                act.unlink()
        note = _('Sale Order Approved')
        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        for order in self:
            order.activity_schedule(
                activity_type_id=activity_type.id,
                user_id=order.user_id.id or self.env.user.id,
                note=note,
                summary=_('Sale Order Approved'),
            )
        self.state = 'approved'
        self.create_fze = True

    @api.onchange('sale_order_option_ids')
    def onchange_optional_product(self):
        for rec in self.sale_order_option_ids:
            self.product_id = rec.product_id
            self.grv_option_ids = False
            self.lsp_option_ids = False
        lot = self.env['stock.production.lot'].search(
            [('product_id', '=', self.product_id.id)])
        lot_vals = []
        move_line = lot.mapped('picking_id')
        # count = 0
        for line in move_line:
            picking_lot = lot.filtered(lambda p: p.picking_id.id == line.id)
            if picking_lot:
                for picking_lots in picking_lot:
                    if picking_lots.product_qty > 0:
                        lot_vals.append((0, 0, {
                            'date': picking_lots.picking_id.scheduled_date,
                            'grv': picking_lots.picking_id.name,
                            'landed_cost': picking_lots.landed_cost,
                            'balance_qty': picking_lots.product_qty,
                        }))
                    # count += 1
        if lot_vals:
            self.write({
                'grv_option_ids': lot_vals
            })

        cr = self._cr
        if self.product_id:
            query = """
                           SELECT
                                  am.name AS invoice_no,
                                  aml.quantity AS invoice_qty,
                                  am.invoice_date AS invoice_date,
                                  aml.price_unit AS invoice_amount
                              FROM
                                  account_move am
                                  JOIN account_move_line aml ON am.id = aml.move_id
                              WHERE
                                  aml.product_id = %s
                                  AND am.move_type = 'out_invoice'
                                  AND aml.exclude_from_invoice_tab = False
                          """
            params = (tuple(self.product_id.ids),)
            if self.partner_id:
                query += "AND am.partner_id = %s"
                params += (self.partner_id.id,)
            query += " ORDER BY am.invoice_date DESC"
            cr.execute(query, params)
            details = cr.dictfetchall()
            details_lis = []
            if details:
                for i in details:
                    details_lis.append((0, 0, {'invoice_no': i['invoice_no'],
                                               'date': i['invoice_date'],
                                               'unit_price': i['invoice_amount'],
                                               'qty': i['invoice_qty'],
                                               }))
            if details:
                self.write({
                    'lsp_option_ids': details_lis
                })

    @api.onchange('order_line')
    def onchange_product(self):
        for rec in self.order_line:
            self.product_id = rec.product_id
            self.grv_line_ids = False
            self.lsp_line_ids = False
        lot = self.env['stock.production.lot'].search(
            [('product_id', '=', self.product_id.id),('product_qty','>',0),('company_id', '=', self.env.company.id),])
        lot_vals = []
        move_line = lot.mapped('picking_id')
        # count = 0
        for line in move_line:
            picking_lot = lot.filtered(lambda p: p.picking_id.id == line.id)
            if picking_lot:
                for picking_lots in picking_lot:
                    if picking_lots.product_qty > 0:
                        lot_vals.append((0, 0, {
                            'date': picking_lots.picking_id.scheduled_date,
                            'grv': picking_lots.picking_id.name,
                            'landed_cost': picking_lots.landed_cost,
                            'balance_qty': picking_lots.product_qty,
                        }))
        for lt in lot:
            if lt.kitting_id:
                lot_vals.append((0, 0, {
                    'date': lt.kitting_id.date_planned_start,
                    'grv': lt.kitting_id.name,
                    'landed_cost': lt.landed_cost,
                    'balance_qty': lt.product_qty,
                }))
            elif lt.unkitting_id:
                lot_vals.append((0, 0, {
                    'date': lt.unkitting_id.create_date,
                    'grv': lt.unkitting_id.name,
                    'landed_cost': lt.landed_cost,
                    'balance_qty': lt.product_qty,
                }))



                    # count += 1
        if lot_vals:
            self.write({
                'grv_line_ids': lot_vals
            })

        cr = self._cr
        if self.product_id:
            query = """
                             SELECT
                                    am.name AS invoice_no,
                                    aml.quantity AS invoice_qty,
                                    am.invoice_date AS invoice_date,
                                    aml.price_unit AS invoice_amount
                                FROM
                                    account_move am
                                    JOIN account_move_line aml ON am.id = aml.move_id
                                WHERE
                                    aml.product_id = %s
                                    AND am.move_type = 'out_invoice'
                                    AND aml.exclude_from_invoice_tab = False
                            """
            params = (tuple(self.product_id.ids),)
            if self.partner_id:
                query += "AND am.partner_id = %s"
                params += (self.partner_id.id,)
            query += " ORDER BY am.invoice_date DESC"

            cr.execute(query, params)
            details = cr.dictfetchall()

            details_lis = []
            # if self.product_id:
            #     cr.execute("""
            #                 SELECT
            #                     am.name AS invoice_no,
            #                     aml.quantity AS invoice_qty,
            #                     am.invoice_date AS invoice_date,
            #                     aml.price_unit AS invoice_amount
            #                 FROM
            #                     account_move am
            #                     JOIN account_move_line aml ON am.id = aml.move_id
            #                 WHERE
            #                     aml.product_id = %s
            #                     AND am.move_type = 'out_invoice'
            #                     AND aml.exclude_from_invoice_tab = False
            #                 ORDER BY
            #                     am.invoice_date DESC
            #                 """, (self.product_id.id,))
            #     details = cr.dictfetchall()
            #     details_lis = []
            if details:
                for i in details:
                    details_lis.append((0, 0, {'invoice_no': i['invoice_no'],
                                               'date': i['invoice_date'],
                                               'unit_price': i['invoice_amount'],
                                               'qty': i['invoice_qty'],
                                               }))
            if details:
                self.write({
                    'lsp_line_ids': details_lis
                })

    def action_so_po(self):
        if self.po_ref:
            return {
                'name': _('PO'),
                'view_mode': 'form',
                'res_model': 'purchase.order',
                'view_id': self.env.ref('purchase.purchase_order_form').id,
                'type': 'ir.actions.act_window',
                'res_id': self.po_ref.id,
            }

    def action_order_actmnt(self):
        return self.env.ref('kg_oki_sale.action_report_ale_ack').report_action(self)

    def action_pro_forma_invoice_sale(self):
        return self.env.ref('sale.action_report_pro_forma_invoice').report_action(self)

    @api.onchange('pricelist_id')
    def onchange_prlist(self):
        if self.pricelist_id:
            if self.pricelist_id.currency_id != self.company_id.currency_id:
                self.is_change_currency = True
                self.currency_rate = self.pricelist_id.currency_id.rate
                for line in self.order_line:
                    line.price_unit = line.product_id.list_price * self.currency_rate
            else:
                self.is_change_currency = False
                for line in self.order_line:
                    line.price_unit = line.product_id.list_price

    @api.onchange('currency_rate')
    def onchange_rate(self):
        if self.currency_rate:
            for line in self.order_line:
                line.price_unit = line.product_id.list_price * self.currency_rate

    def amount_in_words(self):
        for rec in self:
            rec.currency_id = rec.company_id.currency_id.id
            rec.amount_words = str(rec.currency_id.amount_to_text(rec.amount_total))

    @api.onchange('new_state_id')
    def _onchange_country(self):
        if self.new_state_id:
            state_search = self.env['res.country.state'].search([('id', '=', self.new_state_id.id)])
            self.new_country_id = state_search.country_id

    @api.depends('amount_total')
    def compute_limit_amount(self):
        for rec in self:
            config_quotation_limit = rec.company_id.quotation_limit
            if config_quotation_limit != 0.0:
                if float(config_quotation_limit) < rec.amount_total:
                    rec.limit_amount = True
                else:
                    rec.limit_amount = False
            else:
                rec.limit_amount = False

    @api.depends('limit_amount')
    def compute_activity_create(self):
        for rec in self:
            if rec.limit_amount:
                if rec.approve_activity == False:
                    config_approve_users = self.company_id.approve_users_ids.ids
                    quotation_limit = self.company_id.quotation_limit
                    user_list = []
                    if len(config_approve_users) > 0:
                        for i in config_approve_users:
                            users = self.env['res.users'].search([('id', '=', i)])
                            user_list.append(users.partner_id.name)
                        approve_users = ','.join([str(elem) for elem in user_list])
                        body = _(
                            'Created ' + rec.name + ' Quotation, limit amount of "%(limit)s" exceeded, Please check and approve: "%(mag)s"',
                            limit=quotation_limit, mag=approve_users)
                        for usr in config_approve_users:
                            rec.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=usr)
                        rec.approve_activity = True
            else:
                rec.approve_activity = False

    @api.onchange('partner_id')
    def onchange_partner_type_id(self):
        if self.customer_type == 'existing':
            if self.partner_id.sale_type == 'local':
                picking = self.env['stock.picking.type'].search(
                    [('delivery_type', '=', 'local'), ('company_id', '=', self.company_id.id),
                     ('code', '=', 'outgoing')])
                if len(picking) == 0:
                    raise ValidationError(_('Please Configure picking type'))
                self.picking_type_id = picking[0].id
            elif self.partner_id.sale_type == 'export':
                picking = self.env['stock.picking.type'].search(
                    [('delivery_type', '=', 'export'), ('company_id', '=', self.company_id.id),
                     ('code', '=', 'outgoing')])
                if len(picking) == 0:
                    raise ValidationError(_('Please Configure picking type'))
                self.picking_type_id = picking[0].id
            self.partner_invoice_id = self.partner_id.id
            self.partner_shipping_id = self.partner_id.id
        else:
            picking = self.env['stock.picking.type'].search(
                [('delivery_type', '=', 'local'), ('company_id', '=', self.company_id.id),
                 ('code', '=', 'outgoing')])
            if len(picking) == 0:
                raise ValidationError(_('Please Configure picking type'))
            self.picking_type_id = picking[0].id
        if self.partner_id:
            self.pdc_terms = self.partner_id.pdc_terms
            self.ship_via = self.partner_id.ship_via
            self.ship_from = self.partner_id.ship_from
            self.incoterm = self.partner_id.incoterm.id

    @api.onchange('customer_type')
    def onchangecustomer_type(self):
        if self.customer_type == 'new':
            self.partner_id = False
        if self.customer_type == 'existing':
            self.customer_name = False
            self.new_street = False
            self.new_street2 = False
            self.new_zip = False
            self.new_city = False
            self.new_state_id = False
            self.new_country_id = False

    def create_customer(self):
        if self.new_payment_term == False:
            raise UserError(_('Need to specify payment term.'))
        if self.picking_type_id.delivery_type == 'local':
            sale_type = 'local'
        else:
            sale_type = 'export'
        partner = self.env['res.partner'].sudo().create(
            {'name': self.customer_name, 'street': self.new_street, 'street2': self.new_street2, 'zip': self.new_zip,
             'city': self.new_city, 'state_id': self.new_state_id.id, 'country_id': self.new_country_id.id,
             'sale_type': sale_type, 'property_payment_term_id': self.payment_term_id.id})
        self.partner_id = partner.id
        self.partner_invoice_id = partner.id
        self.partner_shipping_id = partner.id
        self.is_created_customer = True
        self.is_new_customer = True
        self.customer_type = 'existing'

    def approve_quotation(self):
        self.is_approve = True
        approve_activity = self.env.ref('kg_oki_sale.approve_notification')
        approve_activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == approve_activity)
        approve_activity_2.action_done()
        approve_users_ids = self.company_id.approve_users_ids
        if len(approve_users_ids.ids) > 0:
            if self.approve_state == 'need_approval':
                if not self.env.user.id in approve_users_ids.ids:
                    raise UserError(_('You have no permission to approve.'))
                else:
                    self.approve_status = False
                self.approve_state = 'approved'
                # note = _(
                #     'This sale order is approved by: "%(mag)s"',
                #     mag=self.env.user.partner_id.name)
                # self.activity_schedule('kg_oki_sale.approve_sales_order', note=note, user_id=self.env.user.id)
                confirm_approve_activity = self.env.ref('kg_oki_sale.approve_sales_order')
                print("approve_sales_order--???old")
                confirm_approve_activity_2 = self.activity_ids.filtered(
                    lambda l: l.activity_type_id == confirm_approve_activity and l.user_id == self.env.user.id)
                delete_approve_activity_2 = self.activity_ids.filtered(
                    lambda l: l.activity_type_id == confirm_approve_activity and l.user_id != self.env.user.id)
                confirm_approve_activity_2.action_done()
                delete_approve_activity_2.unlink()
        else:
            raise ValidationError(_('Please select approve users in configuration'))
        return True

    def action_draft(self):
        self.so_reference = self.name if "S" in self.name else False
        self.name = self.qtn_reference if self.qtn_reference  else self.name
        return super(kg_oki_sale, self).action_draft()

    def action_confirm(self):
        user_id = self.env['res.users'].search([])
        note = _(
            'Need approval:', )
        for rec in user_id:
            if rec.has_group('account.group_account_manager'):
                self.activity_schedule('kg_oki_sale.approve_sales_order_account', note=note, user_id=rec.id)
        if not self.client_order_ref:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'danger',
                    'title': _("Customer Reference"),
                    'message': _("There is no customer reference ."),
                    'sticky': False, }}
        self.qtn_reference = self.name
        print("self.so_reference-->",self.so_reference)
        if not self.so_reference:
            print("if------------------->")
            self.name = self.env['ir.sequence'].next_by_code('sale.order')
        else:
            self.name = self.so_reference
            print("else------------------->")

        if self.customer_type == 'new' and self.is_created_customer == False:
            cust = self.create_customer()
        config_quotation_limit = self.company_id.quotation_limit
        if config_quotation_limit != 0.0:
            if float(config_quotation_limit) < self.amount_total and self.is_approve == False:
                if self.env.user.id != 1:
                    raise UserError(_('Need approval for confirmation.'))
        if not self.order_line.product_id:
            raise UserError(_('Order lines under line items required'))
        if self.is_approve == False:
            re_approve_activity = self.env.ref('kg_oki_sale.approve_notification')
            re_approve_activity_2 = self.activity_ids.filtered(lambda l: l.activity_type_id == re_approve_activity)
            re_approve_activity_2.unlink()
        res = super(kg_oki_sale, self).action_confirm()
        self.picking_ids.do_unreserve()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for i in vals_list:
            req_for_quo = self.env['ir.sequence'].sudo().next_by_code('sale.quotation')
            update_seq = {'name': req_for_quo}
            i.update(update_seq)
            if i.get('customer_type') == 'new':
                self._validate_picking_type(i)
        return super(kg_oki_sale, self).create(vals_list)

    def _validate_picking_type(self, vals):
        """ To set the warehouse of sale order in save button """
        company_id = vals.get('company_id', False)
        picking = self.env['stock.picking.type'].search([
            ('delivery_type', '=', 'local'),
            ('company_id', '=', company_id),
            ('code', '=', 'outgoing')
        ])
        if not picking:
            raise ValidationError(_('Please configure picking type'))
        vals['picking_type_id'] = picking[0].id

        # if i.get('name'):
        #     if 'S' in i['name']:
        #         so_sequence = self.env['ir.sequence'].search(
        #             [('code', '=', 'sale.order'), ('company_id', '=', self.env.company.id)], limit=1)
        #         so_sequence.sudo().number_next_actual = so_sequence.number_next_actual - 1
        #     if 'Q' in i['name']:
        #         qo_sequence = self.env['ir.sequence'].search(
        #             [('code', '=', 'sale.quotation'), ('company_id', '=', self.env.company.id)], limit=1)
        #         qo_sequence.sudo().number_next_actual = qo_sequence.number_next_actual - 1
        #
        #     req_for_quo = self.env['ir.sequence'].sudo().next_by_code('sale.quotation')
        #     update_seq = {'name': req_for_quo}
        #     i.update(update_seq)
        #     return super(kg_oki_sale, self).create(vals_list)
        # else:
        # return super(kg_oki_sale, self).create(vals_list)

    @api.depends('amount_total')
    def compute_approval_status(self):
        self.compute_status = False
        if self.approve_state != 'approved':
            limit_amount = self.company_id.quotation_limit
            if limit_amount != 0.0:
                if self.amount_total > float(limit_amount):
                    self.approve_status = True
                    self.approve_state = 'need_approval'
                else:
                    self.approve_status = False
            else:
                self.approve_status = False

    def action_quotation_send(self):
        res = super(kg_oki_sale, self).action_quotation_send()
        if self.customer_type == 'new':
            if self.is_new_customer == False:
                raise UserError(_('You are new Customer. So first click create Customer button and after send mail'))
        return res

    def credit_approve(self):
        for rec in self:
            rec.is_credit_approve = True
            rec.partner_id.over_credit = True
            body = _(
                'Over credit approved by "%(mag)s"',
                mag=rec.env.user.partner_id.name)
            rec.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=rec.env.user.id)


class SaleLine(models.Model):
    _inherit = 'sale.order.line'

    saleperson_cost = fields.Float(related='product_id.saleperson_cost', store=True)
    purchase_price = fields.Float(
        string='LC',
        digits='Product Price', store=True, readonly=False, )
    availability = fields.Char()
    so_partner_id = fields.Many2one('res.partner')
    open_qty = fields.Float(compute='get_open_qty', help='Qty remaining to deliver', store=True)
    brand_id = fields.Char(string='Brand')
    price_subtotal = fields.Monetary(compute='_compute_amount', string='Subtotal', store=True,
                                     currency_field='my_currency_id', options="{'currency': False}")
    my_currency_id = fields.Many2one('res.currency', string='Currency')
    est_ship_date = fields.Date(string="Est.Ship Date")
    vat_readonly = fields.Boolean(string="VAT readonly", default=False)
    llc_cust_id = fields.Many2one('res.partner', string='sub customer')
    shipment_adv_qty = fields.Float(string="Shipment Advise qty", compute='_compute_adv_qty')
    new_onhand_qty = fields.Float(string="Shipment Advise qty")
    shipment_remaing_qty = fields.Float(compute='_compute_adv_qty', string='Remaining Quantity', readonly=True,
                                        force_save=True, store=True)
    ignored_remaining = fields.Boolean(defaul=False)

    def ignore_remaining(self):
        for line in self:
            if not line.ignored_remaining:
                line.ignored_remaining = True
            else:

                pass

    @api.depends('ignored_remaining', 'product_uom_qty')
    def _compute_adv_qty(self):
        for line in self:
            order_line = line.search([('order_id.state', 'in', ('sale', 'done', 'approved')),
                                      ('product_id', '=', line.product_id.id), ('order_id', '=', line.order_id.id),
                                      ('ignored_remaining', '=', True), ('id', '=', line.id)])
            reserved = sum(order_line.mapped('product_uom_qty')) - sum(order_line.mapped('qty_delivered'))
            line.order_id.reserved_qty = float(line.order_id.reserved_qty) - reserved

    @api.onchange('product_id')
    def product_id_change(self):
        res = super(SaleLine, self).product_id_change()
        vals = {}
        if self.product_id:
            vals['name'] = self.product_id.name
            vals['brand_id'] = self.product_id.brand_id.name
        if self.order_id.pricelist_id.currency_id != self.company_id.currency_id:
            self.price_unit = self.product_id.list_price * self.order_id.currency_rate
        self.update(vals)
        return res

    @api.onchange('price_unit')
    def _get_cost(self):
        for rec in self:
            if rec.price_unit:
                if self.env.company.company_wise == 'llc':
                    rec.purchase_price = rec.price_unit

    @api.depends('qty_delivered', 'product_uom_qty')
    def get_open_qty(self):
        for rec in self:
            rec.open_qty = 0.0
            if any(record.state != 'done' for record in rec.order_id.picking_ids):
                if rec.product_uom_qty - rec.qty_delivered > 0:
                    rec.open_qty = rec.product_uom_qty - rec.qty_delivered

    @api.constrains('price_unit')
    def check_with_price(self):
        if self.env.context.get('active_model')  !=  'sale.fzepo.creation':
            for rec in self:
                if not self.order_id.partner_id.is_partner_oki:
                    if rec.price_unit < rec.purchase_price:
                        if rec.company_id:
                            raise ValidationError(
                                _('Unit price should be greater than cost for the product: %s', rec.product_id.name))

    def _compute_tax_id(self):
        for line in self:
            # if line.company_id.company_wise == 'fze':
            #     line.tax_id = self.product_id.taxes_id
            # else:
            line = line.with_company(line.company_id)
            fpos = line.order_id.fiscal_position_id or line.order_id.fiscal_position_id.get_fiscal_position(
                line.order_partner_id.id)
            # If company_id is set, always filter taxes by the company
            taxes = line.product_id.taxes_id.filtered(lambda t: t.company_id == line.env.company)
            line.tax_id = fpos.map_tax(taxes)

    def _prepare_procurement_values(self, group_id=False):
        """ Prepare specific key for moves or other components that will be created from a stock rule
        comming from a sale order line. This method could be override in order to add other custom key that could
        be used in move/po creation.
        """
        values = super(SaleLine, self)._prepare_procurement_values(group_id)
        self.ensure_one()
        # Use the delivery date if there is else use date_order and lead time
        date_deadline = self.order_id.commitment_date or (
                self.order_id.date_order + timedelta(days=self.customer_lead or 0.0))
        date_planned = date_deadline - timedelta(days=self.order_id.company_id.security_lead)
        values.update({
            'group_id': group_id,
            'sale_line_id': self.id,
            'date_planned': date_planned,
            'date_deadline': date_deadline,
            'route_ids': self.route_id,
            'warehouse_id': self.order_id.warehouse_id or False,
            'partner_id': self.order_id.partner_shipping_id.id,
            'product_description_variants': self._get_sale_order_line_multiline_description_variants(),
            'company_id': self.order_id.company_id,
            'product_packaging_id': self.product_packaging_id,
            'picking_type_id': self.order_id.picking_type_id.id or False,
        })
        return values

    @api.depends('product_uom_qty', 'discount', 'price_unit', 'tax_id')
    def _compute_amount(self):
        """
        Compute the amounts of the SO line.
        """
        for line in self:
            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            taxes = line.tax_id.compute_all(price, line.order_id.currency_id, line.product_uom_qty,
                                            product=line.product_id, partner=line.order_id.partner_shipping_id)
            line.update({
                'price_tax': sum(t.get('amount', 0.0) for t in taxes.get('taxes', [])),
                'price_total': taxes['total_included'],
                'price_subtotal': taxes['total_excluded'],
            })

    @api.onchange('product_uom', 'product_uom_qty')
    def product_uom_change(self):
        if not self.product_uom or not self.product_id:
            self.price_unit = 0.0
            return
        # if self.order_id.pricelist_id and self.order_id.partner_id:
        #     product = self.product_id.with_context(
        #         lang=self.order_id.partner_id.lang,
        #         partner=self.order_id.partner_id,
        #         quantity=self.product_uom_qty,
        #         date=self.order_id.date_order,
        #         pricelist=self.order_id.pricelist_id.id,
        #         uom=self.product_uom.id,
        #         fiscal_position=self.env.context.get('fiscal_position')
        #     )
        #     self.price_unit = product._get_tax_included_unit_price(
        #         self.company_id or self.order_id.company_id,
        #         self.order_id.currency_id,
        #         self.order_id.date_order,
        #         'sale',
        #         fiscal_position=self.order_id.fiscal_position_id,
        #         product_price_unit=self._get_display_price(product),
        #         product_currency=self.order_id.currency_id
        #     )


class ResCompanyRes(models.Model):
    _inherit = 'res.company'

    approve_users_ids = fields.Many2many('res.users', string="Approve Quotation",
                                         help="Select the users having right to approve quotation.")
    quotation_limit = fields.Float(string='Quotation Limit')
    po_margin = fields.Float(string='PO Margin')


class SaleApprovalSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    approve_users_ids = fields.Many2many('res.users', string="Approve Quotation",
                                         help="Select the users having right to approve quotation.",
                                         related='company_id.approve_users_ids', readonly=False)
    quotation_limit = fields.Float(related='company_id.quotation_limit', readonly=False)
    po_margin = fields.Float(related='company_id.po_margin', readonly=False)

    @api.model
    def get_values(self):
        res = super(SaleApprovalSettings, self).get_values()
        approve_users_ids = self.company_id.approve_users_ids
        if approve_users_ids:
            res.update({
                'approve_users_ids': [(6, 0, approve_users_ids.ids)],
            })

        return res

    def set_values(self):
        res = super(SaleApprovalSettings, self).set_values()
        self.company_id.approve_users_ids.ids
        return res


class kg_oki_sale_option(models.Model):
    _inherit = 'sale.order.option'

    origin_product_id = fields.Many2one('product.product')  # Not using
    original_product_id = fields.Many2one('sale.order.line')
