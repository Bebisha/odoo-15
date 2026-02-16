from datetime import date, datetime

from dateutil.relativedelta import relativedelta

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from ast import literal_eval
from num2words import num2words
from odoo.addons.base.models.decimal_precision import dp
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.tools.misc import formatLang, get_lang, format_amount


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    route = fields.Selection([('air', 'Air'), ('ocean', 'Ocean'), ('direct', 'Direct')], string="Route",
                             default='ocean')
    attn = fields.Many2one(
        'res.partner',
        string="Attn",
        domain="[('parent_id', '=', partner_id) if partner_id else ('id', '=', False)]"
    )
    atten_id = fields.Many2one('res.partner', string="Attn", realted="attn.id")
    acknowledgement = fields.Char(string='Acknowledgement')
    reference = fields.Char(string='Reference No')
    approval_status = fields.Selection(
        [('waiting', 'Waiting'), ('rejected', 'Rejected'), ('approved', 'Approved'),
         ('po_manager_approve', 'Purchase Manager Approve'), ('so_manager_approve', 'Sale Manager Approve')],
        tracking=True, copy=False)
    is_direct = fields.Boolean(string="Is Direct")
    incoterm_id = fields.Many2one('account.incoterms', string="Incoterm")
    vendor_contact = fields.Many2one('res.partner', string='Vendor level contact person', change_default=True,
                                     tracking=True,
                                     domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    vendor_contacts = fields.Many2one('vendor.contact', string='Vendor level contact person',
                                      domain="[('parent_id', '=', partner_id)]")
    po_manager_ids = fields.Many2one('res.users')
    sale_manager_ids = fields.Many2one('res.users')
    gm_ids = fields.Many2one('res.users')
    amount_in_words = fields.Char(string="Amount in Words")
    instruction_id = fields.Many2one('rules.instruction', string='Instruction')
    sale_ids = fields.Many2many('sale.order', 'po_order_id', string='Sale Order')
    is_goods_in_transit = fields.Boolean(strong="Goods in Transit", store=True, default=False)
    goods_in_transit = fields.Many2one('shipment.advice', string='Goods In Transit')
    boe_id = fields.Many2one('bill.of.entry', string="Bill of Entry no")
    discount = fields.Float(string="Discount", compute='comp_amt', store=True)

    discount_type = fields.Selection([('percent', 'Percentage'), ('amount', 'Amount')], string='Discount type',
                                     readonly=True,
                                     states={'draft': [('readonly', False)], 'sent': [('readonly', False)]},
                                     default='percent')
    discount_rate = fields.Float('Discount Rate', digits=dp.get_precision('Account'),
                                 readonly=True, states={'draft': [('readonly', False)], 'sent': [('readonly', False)]})

    amount_untaxed = fields.Monetary(string='Untaxed Amount', store=True, readonly=True,
                                     compute='_amount_all_with_discount',
                                     tracking=True)
    amount_total = fields.Monetary(string='Total', store=True, readonly=True, compute='_amount_all_with_discount')
    amount_discount = fields.Monetary(string='Discount', store=True, readonly=True, compute='_amount_all_with_discount',
                                      digits=dp.get_precision('Account'), track_visibility='always')
    company_type = fields.Char(default=lambda self: self.env.company.company_wise)
    is_company = fields.Boolean(related="partner_id.is_partner_oki")

    state = fields.Selection([
        ('draft', 'PODC'),
        ('sent', 'PODC Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Purchase Order'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)

    sale_cust_id = fields.Many2many('res.partner')

    boe_type = fields.Selection(
        [('internal', 'Internal Transfer'),
         ('import', 'Import'),
         ], string="Bill Of Entry Type")

    boe_no = fields.Char('Bill Of Entry NO')
    ship_no = fields.Char('Shipping Doc NO')
    date_planned = fields.Date(
        string='Estimated Ship Time', index=True, copy=False, compute='_compute_date_planned', store=True,
        readonly=False,
        help="Delivery date promised by vendor. This date is used to determine expected arrival of products.")

    def _prepare_sale_order_data(self, name, partner, company, direct_delivery_address):
        """ Generate the Sales Order values from the PO
            :param name : the origin client reference
            :rtype name : string
            :param partner : the partner reprenseting the company
            :rtype partner : res.partner record
            :param company : the company of the created SO
            :rtype company : res.company record
            :param direct_delivery_address : the address of the SO
            :rtype direct_delivery_address : res.partner record
        """
        self.ensure_one()
        partner_addr = partner.sudo().address_get(['invoice', 'delivery', 'contact'])

        if partner.sale_type == 'local':
            picking = self.env['stock.picking.type'].sudo().search(
                [('delivery_type', '=', 'local'), ('company_id', '=', company.id),
                 ('code', '=', 'outgoing')])
            if len(picking) == 0:
                raise ValidationError(_('Please Configure picking type for local purchase order'))
            picking_type_id = picking[0]
        elif partner.sale_type == 'export':
            picking = self.env['stock.picking.type'].sudo().search(
                [('delivery_type', '=', 'export'), ('company_id', '=', company.id),
                 ('code', '=', 'outgoing')])
            if len(picking) == 0:
                raise ValidationError(_('Please Configure picking type for export purchase order'))
            picking_type_id = picking[0]
        warehouse = company.warehouse_id and company.warehouse_id.company_id.id == company.id and company.warehouse_id or False

        if not warehouse:
            raise UserError(
                _('Configure correct warehouse for company(%s) from Menu: Settings/Users/Companies', company.name))
        sub_cust = []
        for llc_cust in self.sale_cust_id:
            sub_cust.append(llc_cust.id)
        po = self.env['purchase.order'].sudo().search([('name','=',name),('company_id.company_wise','=','llc')])
        return {
            'name': self.env['ir.sequence'].sudo().next_by_code('sale.order') or '/',
            'company_id': company.id,
            'team_id': self.env['crm.team'].with_context(allowed_company_ids=company.ids)._get_default_team_id(
                domain=[('company_id', '=', company.id)]).id,
            'warehouse_id': warehouse.id,
            'client_order_ref': name,
            'po_ref': po.id,
            'po_reference':name,
            'llc_cust_id': self.sale_cust_id.ids,
            'picking_type_id': picking_type_id.id if len(picking_type_id) > 0 else False,
            'partner_id': partner.id,
            'pricelist_id': partner.property_product_pricelist.id,
            'partner_invoice_id': partner_addr['invoice'],
            'date_order': self.date_order,
            'fiscal_position_id': partner.property_account_position_id.id,
            'payment_term_id': partner.property_payment_term_id.id,
            'user_id': False,
            'auto_generated': True,
            'auto_purchase_order_id': self.id,
            'partner_shipping_id': direct_delivery_address or partner_addr['delivery'],
            'order_line': [],
        }

    # @api.onchange('partner_id')
    # def onchange_partner_id(self):
    #     vendor = self.env['vendor.contact'].search([('parent_id', '=', self.partner_id.id)])
    #     print("vendor---->>",vendor)
    #     return {'domain': {'vendor_contacts': [('id', 'in', vendor.ids)]}}

    def name_get(self):
        result = []
        for record in self:
            try:
                if self.env.context.get('show_vendor_name', False):
                    if record.partner_id:
                        result.append(
                            (record.id, record.name + "(" + record.partner_id.name + '-' + record.partner_ref + ")"))
                    else:
                        result.append((record.id, ''))
                else:
                    result = super().name_get()
            except:
                pass
        return result

    def get_ship_to_address(self):
        active_companies = self.env.companies
        compny_id = self.env.company.company_wise
        if compny_id == 'llc':
            addr = self.env['res.company'].search([('company_wise', '=', 'fze')])
            ship_to_address = addr.id
            print(ship_to_address)
            return ship_to_address

    def get_customer_ship_addr(self):
        active_companies = self.env.companies
        compny_id = self.env.company.company_wise
        if compny_id == 'llc':
            addr = self.env['res.company'].search([('company_wise', '=', 'fze')])
            customer_ship = addr.id
            return customer_ship

    customer_ship = fields.Many2one('res.partner', string='Customer', )
    ship_to_address = fields.Many2one('res.partner', string='Logistic Provider', default=lambda self: self.env.company.partner_id.id)
    kg_ship_to_address = fields.Many2one('ship.address')

    @api.onchange('customer_ship')
    def change_customer_ship(self):
        res = {}
        cmp_partners = self.env['res.company'].search([]).partner_id.ids
        res['domain'] = {'customer_ship': [('id', 'in', cmp_partners)]}
        return res

    @api.onchange('ship_to_address')
    def change_ship_to_address(self):
        res = {}
        shp_partners = self.env['res.partner'].search([('is_ship_to_partner', '=', True)]).ids
        print("shp_partners-->", shp_partners)
        res['domain'] = {'ship_to_address': [('id', 'in', shp_partners)]}
        return res

    @api.onchange('partner_id')
    def change_partner_id(self):
        if self.partner_id:
            # self.vendor_contacts = self.partner_id.vendor_contacts.id
            self.incoterm_id = self.partner_id.incoterm.id

    # @api.depends('order_line','discount_type', 'discount_rate',)
    # def comp_amt(self):
    # """This compute function is used when 'discount_type', 'discount_rate' is used in instead of lined discount"""
    #     for rec in self:
    #         if rec.discount_type == 'amount':
    #             rec.discount = rec.discount_rate
    #         else:
    #             discounted_rate = sum(order.price_subtotal for order in rec.order_line)
    #             amt = discounted_rate * (rec.discount_rate / 100)
    #             rec.discount = amt

    @api.depends('order_line', 'order_line.price_subtotal')
    def comp_amt(self):
        for rec in self:
            price_without_disc = sum(
                (order.product_qty * order.price_unit) - order.price_subtotal for order in rec.order_line)
            rec.discount = price_without_disc

    @api.depends('amount_total', 'order_line.price_total', 'currency_rate', 'discount')
    def _amount_all_with_discount(self):
        def compute_taxes(order_line):
            print(order_line)
            return order_line.taxes_id._origin.compute_all(**order_line._prepare_compute_all_values())

        for order in self:
            tax_total = 0
            account_move = self.env['account.move']
            tax_lines_data = account_move._prepare_tax_lines_data_for_totals_from_object(order.order_line,
                                                                                         compute_taxes)
            tax_totals = account_move._get_tax_totals(order.partner_id, tax_lines_data, order.amount_total,
                                                      order.amount_untaxed, order.currency_id)
            print("tax_totals---->>>", tax_totals)
            grp_subtotal = tax_totals.get("groups_by_subtotal")
            amount_list = grp_subtotal.get('Untaxed Amount')
            if amount_list and len(amount_list) > 0:
                for dict in amount_list:
                    tax_total += dict.get('tax_group_amount')
            amount_untaxed = amount_tax = amount_discount = 0.0
            for line in order.order_line:
                amount_untaxed += line.price_subtotal
            amount_discount = order.discount
            rounding_factor = order.currency_id.decimal_places
            amount_discount = round(amount_discount, rounding_factor)
            order.amount_untaxed = order.currency_id and order.currency_id.round(amount_untaxed) or 0
            order.amount_total = order.amount_untaxed + tax_total
            order.amount_discount = amount_discount

    def button_get_products(self):
        if self.sale_ids:
            vals = []
            for sale in self.sale_ids.order_line:
                vals.append((0, 0, {
                    'product_id': sale.product_id.id,
                    'name': sale.name,
                    'product_qty': sale.product_uom_qty,
                    'price_unit': sale.purchase_price,
                    'so_partner_id': sale.order_id.partner_id.id,
                    # '': sale.id,
                    # 'balance': sale.balance,
                    # 'uom_id': sale.uom_id.id,
                    # 'rate': sale.rate,
                    # 'amount': sale.amount,
                }))
                print(vals)
            self.order_line = False
            self.write({'order_line': vals})

    @api.onchange('sale_ids')
    def onchange_sale_ids(self):
        if self.sale_ids:
            vals = []
            for sale in self.sale_ids.order_line:
                vals.append((0, 0, {
                    'product_id': sale.product_id.id,
                    'name': sale.name,
                    'product_qty': sale.product_uom_qty,
                    'price_unit': sale.purchase_price,
                    'so_partner_id': sale.order_id.partner_id.id,
                    # '': sale.id,
                    # 'balance': sale.balance,
                    # 'uom_id': sale.uom_id.id,
                    # 'rate': sale.rate,
                    # 'amount': sale.amount,
                }))

            self.order_line = False
            self.write({'order_line': vals})
        else:
            self.order_line = False

    def _create_picking(self):
        """Should not allow purchase order creating picking as it will be created while confirming the shipment."""
        if self.company_id.company_wise == 'fze':
            return False
        else:
            res = super(PurchaseOrder, self)._create_picking()
            return res

    def button_confirm(self):
        total_amt = self.amount_total
        po_man = self.env['ir.config_parameter'].sudo().get_param('kg_oki_purchase.po_manager_ids', self.po_manager_ids)
        user = self.create_uid
        if self.approval_status == 'approved' or self.is_company:
            if self.partner_id.is_llc == False:
                if not self.partner_ref and self.company_id.company_wise == 'fze':
                    raise UserError(_("Vendor reference required for confirmation"))
            if self.company_id.company_wise == 'fze':
                self.is_goods_in_transit = True
            res = super(PurchaseOrder, self).button_confirm()
            return res
        elif not self.approval_status:
            # if total_amt >= 10000:
            coach_emails = ''
            po_list = literal_eval(po_man)
            po_user_list = self.env['res.users'].search([('id', 'in', po_list)])
            if len(po_user_list) == 0:
                raise UserError(_("Please configure purchase manager for approval"))
            if len(po_user_list) > 0:
                body = _(
                    '"Please approve the purchase order "%(name)s""',
                    name=self.name)
                for usr in po_user_list:
                    self.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=usr.id)
                coach_ems_lst = [notify_emp.email for notify_emp in
                                 po_user_list.filtered(lambda s: s.email)]
                coach_emails = ','.join(coach_ems_lst)
                mail_content = "Dear Team ,<br/>Please approve the purchase order :<b>" + self.name + "</b> .<br/>Thank you."
                mail = self.env['mail.mail'].sudo().create({
                    'subject': 'Purchase Approval Request',
                    'email_from': self.create_uid.email,
                    'email_to': coach_emails,
                    'body_html': mail_content,
                })
                mail.sudo().send()
                self.approval_status = 'waiting'
            self.approval_status = 'waiting'
        else:
            raise UserError(_('You can not confirm order until the Purchase Order is Approved.'))
        if self.approval_status != 'waiting':
            if self.partner_id.is_llc == False:
                if not self.partner_ref and self.company_id.company_wise == 'fze':
                    raise UserError(_("Vendor reference required for confirmation"))

    def action_reject(self):
        self.approval_status = 'rejected'
        mail_content = "Hello " + str(
            self.company_id.users.name) + str(
            "<br/><br/>" + "This is the mail that confirms the Sale Order is Rejected.<br/><br/><br/>Thank you")
        mail = self.env['mail.mail'].sudo().create({
            'subject': 'Sale Rejected Mail',
            'email_from': self.env.users.users_id.email,
            'email_to': self.company_id.users.users_id.email,
            'body_html': mail_content,
        })
        mail.sudo().send()

    def action_request(self):
        self.approval_status = 'waiting'

    def action_po_approve(self):
        po_man = self.env['ir.config_parameter'].sudo().get_param('kg_oki_purchase.po_manager_ids', self.po_manager_ids)
        po_list = literal_eval(po_man)
        po_user_list = self.env['res.users'].search([('id', 'in', po_list)])
        if self.env.user.id not in po_user_list.ids:
            raise UserError(_("You are not allowed to approve this purchase order"))
        usd = self.env['res.currency'].search([('name', '=', 'USD')])
        usd_total = self.currency_id.compute(self.amount_total, usd)
        if usd_total >= 10000:
            so_man = self.env['ir.config_parameter'].sudo().get_param('kg_oki_purchase.sale_manager_ids',
                                                                      self.sale_manager_ids)
            so_list = literal_eval(so_man)
            so_user_list = self.env['res.users'].search([('id', 'in', so_list)])
            if len(so_user_list) == 0:
                raise UserError(_("Please configure sales manager for approval"))
            body = _(
                '"Please approve the purchase order "%(name)s""',
                name=self.name)
            for usr in so_user_list:
                self.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=usr.id)
            coach_emails = ''
            coach_ems_lst = [notify_emp.email for notify_emp in
                             so_user_list.filtered(lambda s: s.email)]
            coach_emails = ','.join(coach_ems_lst)
            if self.approval_status == 'waiting':
                mail_content = "Hello Team" + "<br/>" + "Since this Purchase order <b>" + self.name + "</b> amount exceeded the limit, need approval from sales Manager.Please do the approval<br/>Thank You"
                mail = self.env['mail.mail'].sudo().create({
                    'subject': 'Sales Manager approval request',
                    'email_from': self.env.user.user_id.email,
                    'email_to': coach_emails,
                    'body_html': mail_content,
                })
                mail.sudo().send()
                self.approval_status = 'po_manager_approve'

        else:
            coach_emails = ''
            coach_ems_lst = [notify_emp.email for notify_emp in
                             po_user_list.filtered(lambda s: s.email)]
            coach_emails = ','.join(coach_ems_lst)
            coach_emails += ',' + self.user_id.email if self.user_id.email else ''
            mail_content = "Dear Team ,<br/>The purchase order:<b> " + self.name + "</b>is approved by " + self.env.user.partner_id.name + " .<br/>Thank you."
            mail = self.env['mail.mail'].sudo().create({
                'subject': 'Purchase Manager Approved',
                'email_from': self.create_uid.email,
                'email_to': coach_emails,
                'body_html': mail_content,
            })
            mail.sudo().send()
            body = _(
                '"Purchase manager:"%(name)s done the approval""',
                name=self.env.user.partner_id.name)
            self.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=self.user_id.id)
            self.approval_status = 'approved'

    def action_so_approve(self):
        so_man = self.env['ir.config_parameter'].sudo().get_param('kg_oki_purchase.sale_manager_ids',
                                                                  self.sale_manager_ids)
        so_list = literal_eval(so_man)
        so_user_list = self.env['res.users'].search([('id', 'in', so_list)])
        if self.env.user.id not in so_user_list.ids:
            raise UserError(_("You are not allowed to approve this purchase order"))
        usd = self.env['res.currency'].search([('name', '=', 'USD')])
        usd_total = self.currency_id.compute(self.amount_total, usd)
        if usd_total >= 50001:
            gm_man = self.env['ir.config_parameter'].sudo().get_param('kg_oki_purchase.gm_ids',
                                                                      self.gm_ids)
            gm_list = literal_eval(gm_man)
            gm_user_list = self.env['res.users'].search([('id', 'in', gm_list)])
            if len(gm_user_list) == 0:
                raise UserError(_("Please configure general manager for approval"))
            body = _(
                '"Please approve the purchase order "%(name)s""',
                name=self.name)
            for usr in gm_user_list:
                self.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=usr.id)
            coach_emails = ''
            coach_ems_lst = [notify_emp.email for notify_emp in
                             gm_user_list.filtered(lambda s: s.email)]
            coach_emails = ','.join(coach_ems_lst)
            if self.approval_status == 'po_manager_approve':
                mail_content = "Hello Team" + "<br/>" + "Since this Purchase order <b>" + self.name + "</b> amount exceeded the limit, need approval from General Manager.Please do the approval<br/>Thank You"
                mail = self.env['mail.mail'].sudo().create({
                    'subject': 'General Manager approval request',
                    'email_from': self.env.user.user_id.email,
                    'email_to': coach_emails,
                    'body_html': mail_content,
                })
                mail.sudo().send()
                self.approval_status = 'so_manager_approve'
        else:
            coach_emails = ''
            coach_ems_lst = [notify_emp.email for notify_emp in
                             so_user_list.filtered(lambda s: s.email)]
            coach_emails = ','.join(coach_ems_lst)
            coach_emails += ',' + self.user_id.email if self.user_id.email else ''
            mail_content = "Dear Team ,<br/>The purchase order:<b>" + self.name + "</b>is approved by " + self.env.user.partner_id.name + " .<br/>Thank you."
            mail = self.env['mail.mail'].sudo().create({
                'subject': 'Sales Manager Approved',
                'email_from': self.create_uid.email,
                'email_to': coach_emails,
                'body_html': mail_content,
            })
            body = _(
                '"Sales manager:"%(name)s done the approval""',
                name=self.env.user.partner_id.name)
            self.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=self.user_id.id)
            mail.sudo().send()
            self.approval_status = 'approved'

    def action_gm_approve(self):
        gm_man = self.env['ir.config_parameter'].sudo().get_param('kg_oki_purchase.gm_ids', self.gm_ids)
        gm_list = literal_eval(gm_man)
        gm_user_list = self.env['res.users'].search([('id', 'in', gm_list)])
        if self.env.user.id not in gm_user_list.ids:
            raise UserError(_("You are not allowed to approve this purchase order"))
        else:
            coach_emails = ''
            coach_ems_lst = [notify_emp.email for notify_emp in
                             gm_user_list.filtered(lambda s: s.email)]
            coach_emails = ','.join(coach_ems_lst)
            coach_emails += ',' + self.user_id.email if self.user_id.email else ''
            mail_content = "Dear Team ,<br/>The purchase order:<b>" + self.name + "</b>is approved by " + self.env.user.partner_id.name + " .<br/>Thank you."
            mail = self.env['mail.mail'].sudo().create({
                'subject': 'General Manager Approved',
                'email_from': self.create_uid.email,
                'email_to': coach_emails,
                'body_html': mail_content,
            })
            mail.sudo().send()
            body = _(
                '"General manager:"%(name)s done the approval""',
                name=self.env.user.partner_id.name)
            self.activity_schedule('kg_oki_sale.approve_notification', note=body, user_id=self.user_id.id)
            self.approval_status = 'approved'

    # TODO:Check if its needed-commented for default ship_to_address
    # @api.onchange('is_direct')
    # def onchange_is_direct(self):
    #     if self.is_direct == True:
    #         self.ship_to_address = self.partner_id.contact_address
    #     else:
    #         self.ship_to_address = False

    @api.onchange('tax_totals_json')
    def onchange_total_amount(self):
        # self.amount_in_words = False
        print(num2words(self.amount_total, to='currency'))
        self.amount_in_words = num2words(self.amount_total, to='currency')

    def action_view_git(self):
        if self.company_id.company_wise == 'fze':
            ctx = {'default_purchase_id': self.id}
            return {
                'name': 'Goods In Transit',
                'view_mode': 'tree,form',
                'res_model': 'goodsin.transit',
                'view_id': False,
                'type': 'ir.actions.act_window',
                'domain': [],
                'context': ctx,
            }
        else:
            raise ValidationError(_("You are not allowed to get Goods In Transit"))

    @api.model
    def _prepare_sale_order_line_data(self, line, company):
        """"overrided to include partner details"""
        """ Generate the Sales Order Line values from the PO line
            :param line : the origin Purchase Order Line
            :rtype line : purchase.order.line record
            :param company : the company of the created SO
            :rtype company : res.company record
        """
        # it may not affected because of parallel company relation
        price = line.price_unit or 0.0
        quantity = line.product_id and line.product_uom._compute_quantity(line.product_qty,
                                                                          line.product_id.uom_id) or line.product_qty
        price = line.product_id and line.product_uom._compute_price(price, line.product_id.uom_id) or price
        return {
            'name': line.name,
            'product_uom_qty': quantity,
            'product_id': line.product_id and line.product_id.id or False,
            'name': line.product_id.name,
            'product_uom': line.product_id and line.product_id.uom_id.id or line.product_uom.id,
            'price_unit': price,
            'customer_lead': line.product_id and line.product_id.sale_delay or 0.0,
            'company_id': company.id,
            'display_type': line.display_type,
            'so_partner_id': line.so_partner_id.id,
            'llc_cust_id': line.sale_cust_id.id
        }

    def _send_reminder_mail(self, send_single=False):
        print("inside------------>>>")
        """overrided to include internal notification"""
        if not self.user_has_groups('purchase.group_send_reminder'):
            return

        template = self.env.ref('purchase.email_template_edi_purchase_reminder', raise_if_not_found=False)
        if template:
            orders = self if send_single else self._get_orders_to_remind()
            for order in orders:
                date = order.date_planned
                if date and (send_single or (date - relativedelta(
                        days=order.reminder_date_before_receipt)).date() == datetime.today().date()):
                    template = self.env.ref('kg_oki_purchase.email_template_remainder_purchase_reminder',
                                            raise_if_not_found=False)
                    print("here-------------->>>>")
                    if template and order.user_id.email and self.id:
                        template.with_context(is_reminder=True).send_mail(
                            self.id,
                            force_send=True,
                            raise_exception=False,
                            email_values={'email_to': order.user_id.email, 'recipient_ids': []},
                            notif_layout="mail.mail_notification_paynow")
                    if send_single:
                        return order._send_reminder_open_composer(template.id)
                    else:
                        order.with_context(is_reminder=True).message_post_with_template(template.id,
                                                                                        email_layout_xmlid="mail.mail_notification_paynow",
                                                                                        composition_mode='comment')


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    shipment_adv_qty = fields.Float(string="Shipment Advise qty", compute='_compute_shipment_adv_qty')
    shipment_remaing_qty = fields.Float(string="Shipment Remaining qty", compute='_compute_shipment_adv_qty',
                                        readonly=True, force_save=True, store=True)
    so_partner_id = fields.Many2one('res.partner')
    brand_id = fields.Char(string='Brand')
    country_origin_id = fields.Many2one('res.country', string='Country of Origin')
    price_subtotal = fields.Float(compute='_compute_amount', string='Subtotal', store=True)
    is_complete_git = fields.Boolean(default=False, copy=False, string="Is Complete Git")

    partner_ref = fields.Char(related='order_id.partner_ref')
    sale_cust_id = fields.Many2one('res.partner')

    @api.onchange('product_uom', 'company_id')
    def _onchange_quantity(self):
        if not self.product_id or self.invoice_lines or not self.company_id:
            return
        params = {'order_id': self.order_id}
        seller = self.product_id._select_seller(
            partner_id=self.partner_id,
            quantity=self.product_qty,
            date=self.order_id.date_order and self.order_id.date_order.date(),
            uom_id=self.product_uom,
            params=params)

        if seller or not self.date_planned:
            self.date_planned = self._get_date_planned(seller).strftime(DEFAULT_SERVER_DATETIME_FORMAT)

        # If not seller, use the standard price. It needs a proper currency conversion.
        if not seller:
            po_line_uom = self.product_uom or self.product_id.uom_po_id
            price_unit = self.env['account.tax']._fix_tax_included_price_company(
                self.product_id.uom_id._compute_price(self.product_id.standard_price, po_line_uom),
                self.product_id.supplier_taxes_id,
                self.taxes_id,
                self.company_id,
            )
            if price_unit and self.order_id.currency_id and self.order_id.company_id.currency_id != self.order_id.currency_id:
                price_unit = self.order_id.company_id.currency_id._convert(
                    price_unit,
                    self.order_id.currency_id,
                    self.order_id.company_id,
                    self.date_order or fields.Date.today(),
                )
            self.price_unit = price_unit
            return

        price_unit = self.env['account.tax']._fix_tax_included_price_company(seller.price,
                                                                             self.product_id.supplier_taxes_id,
                                                                             self.taxes_id,
                                                                             self.company_id) if seller else 0.0
        if price_unit and seller and self.order_id.currency_id and seller.currency_id != self.order_id.currency_id:
            price_unit = seller.currency_id._convert(
                price_unit, self.order_id.currency_id, self.order_id.company_id, self.date_order or fields.Date.today())

        if seller and self.product_uom and seller.product_uom != self.product_uom:
            price_unit = seller.product_uom._compute_price(price_unit, self.product_uom)

        self.price_unit = price_unit

        default_names = []
        vendors = self.product_id._prepare_sellers({})
        for vendor in vendors:
            product_ctx = {'seller_id': vendor.id, 'lang': get_lang(self.env, self.partner_id.lang).code}
            default_names.append(self._get_product_purchase_description(self.product_id.with_context(product_ctx)))

        if (self.name in default_names or not self.name):
            product_ctx = {'seller_id': seller.id, 'lang': get_lang(self.env, self.partner_id.lang).code}
            self.name = self._get_product_purchase_description(self.product_id.with_context(product_ctx))

    @api.onchange('product_id')
    def product_id_change(self):
        vals = {}
        if self.product_id:
            vals['name'] = self.product_id.name
            vals['brand_id'] = self.product_id.brand_id.name
            vals['country_origin_id'] = self.product_id.country_of_origin.id
        self.update(vals)

    @api.depends('order_id.date_order')
    def get_date_details(self):
        for rec in self:
            date_issue = rec.order_id.date_order
            date_apr = rec.order_id.date_approve
            if date_issue:
                rec.po_issue_date = date_issue.date()
            else:
                rec.po_issue_date = False
            if date_apr:
                rec.po_date_approve = date_apr.date()
            else:
                rec.po_date_approve = False

    po_name = fields.Char(related='order_id.name')
    po_issue_date = fields.Date(compute=get_date_details)
    po_date_approve = fields.Date()
    # state = fields.Selection([
    #     ('draft', 'PODC'),
    #     ('sent', 'PODC Sent'),
    #     ('to approve', 'To Approve'),
    #     ('purchase', 'Purchase Order'),
    #     ('done', 'Locked'),
    #     ('cancel', 'Cancelled')
    # ],related='order_id.state', string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)
    ignored_remaining = fields.Boolean(defaul=False)

    def ignore_remaining(self):
        for rec in self:
            rec.ignored_remaining = True

    @api.depends('ignored_remaining', 'qty_received', 'product_qty', 'qty_received_manual')
    def _compute_shipment_adv_qty(self):
        for line in self:
            shipment_lines = self.env['shipment.advice.line'].search(
                [('purchase_line_id', '=', line.id), ('shipment_id.state', '!=', 'cancel')])
            print(shipment_lines)
            shipment_adv_qty = sum(shipment_lines.mapped('shipped_packaging_qty'))
            print('shipment_adv_qty', shipment_adv_qty)
            received_qty = sum(shipment_lines.mapped('received_packaging_qty'))
            print('received_qty', received_qty)
            if line.ignored_remaining:
                line.shipment_remaing_qty = 0

            else:
                line.shipment_remaing_qty = line.product_uom_qty - received_qty

            line.shipment_adv_qty = shipment_adv_qty
            print(line.shipment_adv_qty, ' line.shipment_adv_qty')

    # @api.depends('product_qty', 'price_unit', 'taxes_id', 'order_id.discount')
    # def _compute_amount(self):
    #     res = super(PurchaseOrderLine, self)._compute_amount()
    #     dis = self.order_id.discount
    #     print(dis, "Diss")
    #     for line in self:
    #         a = line.price_subtotal * dis
    #         print(a, "AAAAA")
    #         b = a / 100
    #         print(b, "BBBB")
    #         c = line.price_subtotal - b
    #         line.price_subtotal = c
    #     return res


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    po_order_id = fields.Many2one('purchase.order')
    so_boe_type = fields.Selection(
        [('internal', 'Internal Transfer'),
         ('import', 'Import'),
         ], string="Bill Of Entry Type")

    so_boe_no = fields.Char('Bill Of Entry NO')
    so_ship_no = fields.Char('Shipping Doc NO')


class ShippingAddress(models.Model):
    _name = 'shipping.address'

    name = fields.Char(string='Shipping Address')
