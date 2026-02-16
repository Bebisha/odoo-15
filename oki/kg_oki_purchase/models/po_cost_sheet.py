from odoo import models, fields, api, _
from odoo.exceptions import UserError,ValidationError
from datetime import date

class SequenceMixin(models.AbstractModel):
    """Mechanism used to have an editable sequence number.

    Be careful of how you use this regarding the prefixes. More info in the
    docstring of _get_last_sequence.
    """

    _inherit = 'sequence.mixin'

    @api.constrains(lambda self: (self._sequence_field, self._sequence_date_field))
    def _constrains_date_sequence(self):
        # Make it possible to bypass the constraint to allow edition of already messed up documents.
        # /!\ Do not use this to completely disable the constraint as it will make this mixin unreliable.
        constraint_date = fields.Date.to_date(self.env['ir.config_parameter'].sudo().get_param(
            'sequence.mixin.constraint_start_date',
            '1970-01-01'
        ))
        for record in self:
            if self.env['ir.model']._get(record._name).display_name != "Journal Entry":
                date = fields.Date.to_date(record[record._sequence_date_field])
                sequence = record[record._sequence_field]
                if sequence and date and date > constraint_date:
                    format_values = record._get_sequence_format_param(sequence)[1]
                    if (
                        format_values['year'] and format_values['year'] != date.year % 10**len(str(format_values['year']))
                        or format_values['month'] and format_values['month'] != date.month
                    ):
                        format_values['year'] = date.year
                        format_values['month'] = date.month
                        raise ValidationError(_(
                            "The %(date_field)s (%(date)s) doesn't match the sequence number of the related %(model)s (%(sequence)s)\n"
                            "You will need to clear the %(model)s's %(sequence_field)s to proceed.\n"
                            "In doing so, you might want to resequence your entries in order to maintain a continuous date-based sequence.",
                            date=format_date(self.env, date),
                            sequence=sequence,
                            date_field=record._fields[record._sequence_date_field]._description_string(self.env),
                            sequence_field=record._fields[record._sequence_field]._description_string(self.env),
                            model=self.env['ir.model']._get(record._name).display_name,
                        ))


class PoCostsheet(models.Model):
    _name = 'po.cost.sheet'
    _description = 'PO Cost Sheet'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    @api.model
    def get_default_not_confirm_boe(self):
        boe_id = self.env['bill.of.entry'].search([('is_done_cost_sheet', '=', False)])
        if boe_id:
            list = []
            for i in boe_id:
                list.append(i.id)
            return list

    @api.model
    def _default_picking_type(self):
        return self._get_picking_type(self.env.context.get('company_id') or self.env.company.id)

    @api.model
    def _get_picking_type(self, company_id):
        picking_type = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming'), ('warehouse_id.company_id', '=', company_id)])
        if not picking_type:
            picking_type = self.env['stock.picking.type'].search(
                [('code', '=', 'incoming'), ('warehouse_id', '=', False)])
        return picking_type[:1]

    @api.model
    def get_default_not_confirm_git(self):
        sipmnt_id = self.env['shipment.advice'].search([('is_done_cost_sheet', '=', False),('state','=','open')])
        if sipmnt_id:
            list = []
            for i in sipmnt_id:
                list.append(i.id)
            return list

    name = fields.Char(string='Name', default='New', readonly=True, copy=False)
    partner_id = fields.Many2one('res.partner', string="Vendor")
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company,
                                 readonly=True)
    boe_no = fields.Many2one('bill.of.entry', string='BoE No')
    # grn_ids = fields.Many2many('stock.picking', 'stock_picking_id', string="GRN", required=True)
    location_id = fields.Many2one('stock.warehouse', string="Warehouse")
    state = fields.Selection(
        [('draft', 'Draft'), ('confirmed', 'Confirmed'),('cancel','Cancel')],
        default='draft', readonly=True, track_visibility='onchange')
    cost_lines = fields.One2many('po.cost.sheet.line', 'cost_sheet', string="Cost Sheet Lines New")
    # po_cost_sheet_line_id = fields.Many2one('po.cost.sheet.line')
    supplier_lines = fields.One2many('cost.sheet.line', 'sup_cost_id', string="Service Suppliers")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    secondary_currency_id = fields.Many2one('res.currency', string="Secondary Currency")
    total_usd_amount = fields.Monetary(string="Total USD", store=True, compute='compute_totals',
                                       track_visibility='always')
    total_aed_amount = fields.Monetary(string="Total AED", store=True, compute='compute_totals',
                                       track_visibility='always')

    # grand_total = fields.Monetary(string="Total", store=True, compute='compute_totals',
    #                                    track_visibility='always')
    service_total = fields.Monetary(string="Total", store=True, compute='compute_service_totals',
                                    track_visibility='always')
    landed_cost_id = fields.Many2one('stock.landed.cost')
    landed_cost_ids = fields.Many2many('stock.landed.cost', 'landed_cost_ids')
    landed_cost_count = fields.Integer(compute='_compute_landed_cost_count')
    date = fields.Date(required=True, default=fields.Date.to_string(date.today()))

    not_confirm_boe = fields.Many2many('bill.of.entry', string="Not Confirm BOE", default=get_default_not_confirm_boe)
    not_confirm_git = fields.Many2many('shipment.advice','git_lines', string="Not Confirm git", default=get_default_not_confirm_git)
    git_ids = fields.Many2many('shipment.advice')
    picking_type_id = fields.Many2one('stock.picking.type', 'Deliver To',
                                      required=True, default=_default_picking_type,
                                      domain="['|', ('warehouse_id', '=', False), ('warehouse_id.company_id', '=', company_id)]",
                                      help="This will determine operation type of incoming shipment")

    spilt_cost_manually = fields.Boolean()
    po_boe_type = fields.Selection(
        [('internal', 'Internal Transfer'),
         ('import', 'Import'),
         ], string="IN BOE Type")

    po_boe_no = fields.Char('IN BOE No')

    def open_receipt_boe_stock(self):
        for rec in self:
            if rec.git_ids:
                pickings = self.env['stock.picking'].search([('shipment_id', '=', rec.git_ids[0].id)])
                return {
                    'name': 'BOE',
                    'type': 'ir.actions.act_window',
                    'res_model': 'boe.wizard',
                    'view_mode': 'form',
                    'context': {
                        'default_stock_ids': pickings.ids,
                        'default_cost_sheet_id': rec.id,
                        'default_picking_type_code': pickings.picking_type_id.code, },
                    'target': 'new',
                }

    def _compute_landed_cost_count(self):
        for rec in self:
            landed_ids = []
            if rec.landed_cost_id:
                landed_ids.append(rec.landed_cost_id.id)
            if rec.landed_cost_ids:
                landed_ids += rec.landed_cost_ids.ids
            landed_ids = list(set(landed_ids))
            rec.landed_cost_count = len(landed_ids)

    @api.constrains('boe_no')
    def check_boe_no(self):
        for x in self:
            if x.boe_no:
                boe_rec = self.env['po.cost.sheet'].search(
                    [('boe_no', '=', x.boe_no.id), ('id', '!=', x.id)])
                if boe_rec:
                    raise UserError(_('Exists ! BOE No must be unique !'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'cost.sheet.sequence') or 'New'
        result = super(PoCostsheet, self).create(vals)
        return result

    def action_confirm(self):
        # line_vals = []
        gnr_no = []
        if self.spilt_cost_manually and self.service_total != sum(self.cost_lines.mapped('landed_cost')):
            raise UserError(_("Item wise landed cost total and total service cost should be equal."))
        for line in self.cost_lines:
            gnr_no.append(line.grv_no.id)
            if line.grv_no.state == 'assigned':
                line.grv_no.state = 'draft'
                line.grv_no.picking_type_id = self.picking_type_id.id
                line.grv_no.location_dest_id = self.picking_type_id.default_location_dest_id.id
                line.grv_no._onchange_picking_type()
                for lin in line.grv_no.move_lines:
                    lin.location_dest_id = self.picking_type_id.default_location_dest_id.id
                    lin.picking_type_id = self.picking_type_id.id
                    for l in lin.move_line_nosuggest_ids:
                        l.location_dest_id = self.picking_type_id.default_location_dest_id.id
                        l.picking_type_id = self.picking_type_id.id
                line.grv_no.action_confirm()
                line.grv_no.action_assign()
                line.grv_no.button_validate()
                line.grv_no.create_bill()
        # for line in self.supplier_lines:
        # accounts_data = line.product_id.product_tmpl_id.get_product_accounts()
        # line_vals.append((0, 0, {
        #     'product_id': line.product_id.id,
        #     'name': line.product_id.name,
        #     'price_unit': line.amount if self.secondary_currency_id == False else self.secondary_currency_id.compute(
        #         line.amount, self.currency_id),
        #     'account_id': accounts_data['stock_input'].id,
        #     'split_method': line.product_id.split_method_landed_cost if line.product_id.split_method_landed_cost else 'equal',
        # }))
        # vendor bill
        vendor_journal_id = self.env.company.vendor_journal_id.id or False
        if not vendor_journal_id:
            raise UserError(_("Please configure the journal from the settings."))
        date = fields.Date.today()
        # invoice_line_list = []
        # line_vals = []
        invoice = self.env['account.move']
        for line in self.supplier_lines:
            line_vals = []
            accounts_data = line.product_id.product_tmpl_id.get_product_accounts()
            line_vals.append((0, 0, {
                'product_id': line.product_id.id,
                'name': line.product_id.name,
                'price_unit': line.amount if self.secondary_currency_id == False else self.secondary_currency_id.compute(
                    line.amount, self.currency_id),
                'account_id': accounts_data['stock_input'].id,
                'split_method': line.product_id.split_method_landed_cost if line.product_id.split_method_landed_cost else 'equal',
            }))
            invoice_line_list = []
            company_currency = self.env.company.currency_id
            vals = (0, 0, {
                'name': line.name,
                'product_id': line.product_id.id,
                'price_unit': line.amount,
                'account_id': self.env['account.account'].with_company(self.env.company).search([
                    ('id', '=', line.product_id.property_account_expense_id.id),
                    '|',
                    ('company_id', '=', self.env.company.id),
                    ('company_id', '=', False)
                ], limit=1).id or
                              self.env['account.account'].with_company(self.env.company).search([
                                  ('id', '=',
                                   line.product_id.categ_id.property_account_expense_categ_id.id),
                                  '|',
                                  ('company_id', '=', self.env.company.id),
                                  ('company_id', '=', False)
                              ], limit=1).id,
                # 'tax_ids': [(6, 0, [picking_id.company_id.account_purchase_tax_id.id])],
                'quantity': 1,
                'is_landed_costs_line': True,
                # 'product_uom_id': move_ids_without_package.purchase_line_id.product_uom,
            })
            print(vals, "line_valsline_valsline_vals")
            invoice_line_list.append(vals)
            invoice = self.env['account.move'].create({
                'move_type': 'in_invoice',
                'invoice_date': self.date if self.date else date,
                'invoice_origin': self.name + line.name,
                'partner_id': line.supplier_id.id,
                'currency_id': company_currency.id,
                'journal_id': int(vendor_journal_id),
                'ref': line.name,
                'invoice_line_ids': invoice_line_list
            })
            invoice.action_post()
            # if len(self.supplier_lines) > 0:
            landed = self.env['stock.landed.cost'].create(
                {'picking_ids': gnr_no, 'cost_lines': line_vals, 'vendor_bill_id': invoice.id,
                 'date': self.date if self.date else date})
            move_list = []
            for rec in self.cost_lines:
                move_id = rec.grv_no.move_ids_without_package.filtered(
                    lambda x: x.product_id.id == rec.product_id.id and x.quantity_done > 0)
                for mv in move_id:
                    move_list.append(mv.id)
            self.landed_cost_ids = [(4, landed.id)]
            landed.compute_landed_cost_sheet(move_list)
            landed.button_validate_sheet(move_list)
        self.state = 'confirmed'
        for line in self.git_ids:
            line.is_done_cost_sheet = True
            line.state = 'done'
        self.boe_no.is_done_cost_sheet = True
    # def action_confirm(self):
    #     line_vals = []
    #     gnr_no = []
    #     if self.spilt_cost_manually and  self.service_total != sum(self.cost_lines.mapped('landed_cost')):
    #         raise UserError(_("Item wise landed cost total and total service cost should be equal."))
    #     for line in self.cost_lines:
    #         gnr_no.append(line.grv_no.id)
    #         if line.grv_no.state == 'assigned':
    #             line.grv_no.state = 'draft'
    #             line.grv_no.picking_type_id = self.picking_type_id.id
    #             line.grv_no.location_dest_id = self.picking_type_id.default_location_dest_id.id
    #             line.grv_no._onchange_picking_type()
    #             for lin in line.grv_no.move_lines:
    #                 lin.location_dest_id = self.picking_type_id.default_location_dest_id.id
    #                 lin.picking_type_id = self.picking_type_id.id
    #                 for l in lin.move_line_nosuggest_ids:
    #                     l.location_dest_id = self.picking_type_id.default_location_dest_id.id
    #                     l.picking_type_id = self.picking_type_id.id
    #             line.grv_no.action_confirm()
    #             line.grv_no.action_assign()
    #             line.grv_no.button_validate()
    #             line.grv_no.create_bill()
    #     for line in self.supplier_lines:
    #         accounts_data = line.product_id.product_tmpl_id.get_product_accounts()
    #         line_vals.append((0, 0, {
    #             'product_id': line.product_id.id,
    #             'name': line.product_id.name,
    #             'price_unit': line.amount if self.secondary_currency_id == False else self.secondary_currency_id.compute(line.amount,self.currency_id),
    #             'account_id': accounts_data['stock_input'].id,
    #             'split_method': line.product_id.split_method_landed_cost if line.product_id.split_method_landed_cost else 'equal',
    #         }))
    #     # vendor bill
    #     vendor_journal_id = self.env.company.vendor_journal_id.id or False
    #     if not vendor_journal_id:
    #         raise UserError(_("Please configure the journal from the settings."))
    #     date = fields.Date.today()
    #     invoice_line_list = []
    #
    #
    #     invoice = self.env['account.move']
    #     for line in self.supplier_lines:
    #         company_currency = self.env.company.currency_id
    #         vals = (0, 0, {
    #             'name': line.name,
    #             'product_id':line.product_id.id,
    #             'price_unit': line.amount,
    #             'account_id': self.env['account.account'].with_company(self.env.company).search([
    #                 ('id', '=', line.product_id.property_account_expense_id.id),
    #                 '|',
    #                 ('company_id', '=', self.env.company.id),
    #                 ('company_id', '=', False)
    #             ], limit=1).id or
    #                           self.env['account.account'].with_company(self.env.company).search([
    #                               ('id', '=',
    #                                line.product_id.categ_id.property_account_expense_categ_id.id),
    #                               '|',
    #                               ('company_id', '=', self.env.company.id),
    #                               ('company_id', '=', False)
    #                           ], limit=1).id,
    #             # 'tax_ids': [(6, 0, [picking_id.company_id.account_purchase_tax_id.id])],
    #             'quantity': 1,
    #             'is_landed_costs_line':True,
    #             # 'product_uom_id': move_ids_without_package.purchase_line_id.product_uom,
    #         })
    #         invoice_line_list.append(vals)
    #         invoice = self.env['account.move'].create({
    #             'move_type': 'in_invoice',
    #             'invoice_date': self.date if self.date else date,
    #             'invoice_origin': self.name,
    #             'partner_id': line.supplier_id.id,
    #             'currency_id': company_currency.id,
    #             'journal_id': int(vendor_journal_id),
    #             'ref': line.name,
    #             'invoice_line_ids': invoice_line_list
    #         })
    #         invoice.action_post()
    #     landed = self.env['stock.landed.cost'].create({'picking_ids': gnr_no, 'cost_lines': line_vals,'vendor_bill_id':invoice.id,'date':self.date if self.date else date})
    #     move_list = []
    #     for rec in self.cost_lines:
    #         move_id = rec.grv_no.move_ids_without_package.filtered(
    #             lambda x: x.product_id.id == rec.product_id.id and x.quantity_done > 0)
    #         for mv in move_id:
    #             move_list.append(mv.id)
    #     self.landed_cost_id = landed.id
    #     landed.compute_landed_cost_sheet(move_list)
    #     landed.button_validate_sheet(move_list)
    #     self.state = 'confirmed'
    #     for line in self.git_ids:
    #         line.is_done_cost_sheet = True
    #         line.state = 'done'
    #     self.boe_no.is_done_cost_sheet = True

    def view_git(self):
        action = self.env.ref("kg_oki_purchase.shipment_advice_action").sudo().read()[0]
        action["domain"] = [('id', 'in', self.git_ids.ids)]
        return action

    def action_view_landed_cost(self):
        # landed_cost = self.env['stock.landed.cost'].search([('id', '=', self.landed_cost_id.id)])
        # result = self.env['ir.actions.act_window']._for_xml_id('stock_landed_costs.action_stock_landed_cost')
        # res = self.env.ref('stock_landed_costs.view_stock_landed_cost_form', False)
        # form_view = [(res and res.id or False, 'form')]
        # result['views'] = form_view
        # result['res_id'] = landed_cost.id
        landed_ids = []
        if self.landed_cost_id:
            landed_ids.append(self.landed_cost_id.id)
        if self.landed_cost_ids:
            landed_ids += self.landed_cost_ids.ids
        landed_ids = list(set(landed_ids))

        return {
            'type': 'ir.actions.act_window',
            'name': 'Landed Costs',
            'view_mode': 'tree,form',
            'res_model': 'stock.landed.cost',
            'domain': [('id', 'in', landed_ids)],
            'context': "{'create': False}"
        }
        return result

    def action_view_cancel(self):
        for rec in self:
            rec.state = 'cancel'
            for git in rec.git_ids:
                git.state = 'cancel'
                transfer = self.env['stock.picking'].search([('shipment_id', '=', git.id)])
                for trams in transfer:
                    trams.action_cancel()


    @api.onchange('git_ids')
    def _onchange_git(self):
        lines = []
        for git in  self.git_ids:
            transfer = self.env['stock.picking'].search([('shipment_id', '=', git._origin.id)])
            self.cost_lines = False
            for tr in transfer:
                for mv in tr.move_ids_without_package:
                    data = (0, 0, {'grv_no': tr.id, 'product_id': mv.product_id.id})
                    lines.append(data)
        self.cost_lines = lines
        for line in self.cost_lines:
            line.onchange_product_id()
            line._get_aed_amount()


    @api.onchange('boe_no')
    def _onchange_boe_no(self):
        if self.boe_no:
            transfer = self.env['stock.picking'].search([('boe_id', '=', self.boe_no.id)])
            self.cost_lines = False
            lines = []
            for tr in transfer:
                for mv in tr.move_ids_without_package:
                    data = (0, 0, {'grv_no': tr.id, 'product_id': mv.product_id.id})
                    lines.append(data)
            self.cost_lines = lines
            for line in self.cost_lines:
                line.onchange_product_id()
                line._get_aed_amount()

    @api.depends('supplier_lines.amount')
    def compute_service_totals(self):
        total_amount = 0
        for rec in self.supplier_lines:
            total_amount += rec.amount
        self.service_total = total_amount

    @api.depends('cost_lines.qty', 'cost_lines.usd_cost', 'cost_lines.aed_cost')
    def compute_totals(self):
        self.total_usd_amount = sum(self.cost_lines.mapped('usd_cost'))
        self.total_aed_amount = sum(self.cost_lines.mapped('aed_cost'))


class PoCostsheetline(models.Model):
    _name = 'po.cost.sheet.line'
    _description = 'PO Cost Sheet Line'

    # @api.depends('usd_cost')
    # def compute_currency(self):
    #     for i in self:
    #         usd_cur = self.env['res.currency'].search([('name', '=', 'USD')])
    #         print(usd_cur)
    #         aed = self.env['res.currency'].search([('name', '=', 'AED')])
    #         print(aed, "EDDD")
    #         aed_amount = usd_cur.compute(i.usd_cost, aed)
    #         print(aed_amount, "USDDDDDD")
    #         # i.aed_cost = aed_amount
    #         i.update({
    #             'aed_price': aed_amount,
    #         })

    # po_cost_sheet_line_id = fields.Many2one('po.cost.sheet')
    cost_sheet = fields.Many2one('po.cost.sheet', string='PO Cost Sheet Line')
    grv_no = fields.Many2one('stock.picking', string='GRV no')
    # domain="[('picking_type_id.code', '==', 'IN')]")
    part_no = fields.Char(string='Part No')
    product_id = fields.Many2one('product.product', string="Product")
    warehouse_id = fields.Many2one('stock.warehouse', string="WH")
    name = fields.Char(string="Description")
    qty = fields.Float(string="Quantity")
    usd_cost = fields.Monetary(string="USD Amount")
    usd_currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        compute="_get_aed_amount",
        store=False,
    )
    usd_org_cost = fields.Monetary(string="USD Amount",currency_field="usd_currency_id")
    aed_cost = fields.Float(string="AED Amount", compute='_get_aed_amount')
    aed_price = fields.Float(string='AED Price', store=True,
                             track_visibility='always', compute='_get_aed_amount')
    import_cost = fields.Float(string="Import Cost", compute='compute_import_cost')
    total_cost = fields.Float(string="Total Cost", compute='compute_total_cost')
    total_amount = fields.Float(string='Total Amount', compute='compute_total_amount')
    currency_id = fields.Many2one('res.currency', string="Convert to Currency")
    price = fields.Float(string='USD Price', store=True,
                            track_visibility='always', digits=(16, 3))
    total_usd_amount = fields.Monetary(string="Total USD", store=True,
                                       track_visibility='always')
    # currency_id = fields.Many2one('res.currency')
    boe_no = fields.Many2one('bill.of.entry', string='BoE No')
    landed_cost = fields.Float()


    @api.onchange('landed_cost')
    def onchange_landed_cost(self):
        for rec in self:
            if len(rec.cost_sheet.supplier_lines) == 0:
                raise ValidationError(_('Please Add Service supplier details first'))



    @api.onchange('product_id', 'qty')
    def onchange_product_id(self):
        package_ids = []
        for rec in self:
            if rec.product_id:
                # print("grv_no--->>>",rec.grv_no)
                rec.name = rec.product_id.name
                rec.part_no = rec.product_id.default_code
                move = rec.grv_no.move_ids_without_package.filtered(
                    lambda x: x.product_id.id == rec.product_id.id and x.quantity_done > 0)
                for vals in move:
                    rec.qty = vals.quantity_done
                purchase = self.env['purchase.order'].search([])
                po_id = self.env['purchase.order']
                for po in purchase:
                    if rec.grv_no.id in po.picking_ids.ids:
                        po_id = po
                if len(po_id) > 0:
                    rec.currency_id = po_id.currency_id.id
                else:
                    aed = self.env['res.currency'].search([('name', '=', 'AED')])
                    rec.currency_id = aed.id
                price = 0
                line = po_id.order_line.filtered(lambda x: x.product_id.id == rec.product_id.id)
                for vals in line:
                    rec.price = vals.price_unit
                    rec.usd_cost = vals.price_unit * rec.qty
                # for l in po_id.order_line:
                #     po_price = l.filtered(lambda line: line.product_id.id == i.product_id.id)
                #     print(po_price, ">>>>>>>>>>>>>>>>>>>")
                #     price += po_price.price_unit
                # print(price)
                # rec.price = price * 3.68

    # @api.onchange('qty')
    # def onchange_qty(self):
    #     for i in self:
    #         i.usd_cost = i.price * i.qty
    #         print(i.usd_cost, "TOtalllll")
    #         i.aed_cost = i.aed_price * i.qty

    # @api.onchange('cost_sheet.partner_id')
    # def _onchange_partner_id(self):
    #     if self.cost_sheet.partner_id:
    #         transfer = self.env['stock.picking'].search([('partner_id.id', '=', self.cost_sheet.partner_id.id)])
    #         print(transfer, "TRAAAAAA1")
    #         return {
    #             'domain': {
    #                 'grv_no': [('id', 'in', transfer.ids)]
    #             }
    #         }

    @api.onchange('grv_no')
    def _onchange_grv_no(self):
        if self.grv_no:
            for i in self:
                i.product_id = False
                i.part_no = False
                i.name = False
                print(i)
                po_lines = self.env['stock.move'].search(
                    [('picking_id.state', 'in', ('assigned', 'done')),
                     ('picking_id.id', '=', i.grv_no.id)])
                print(po_lines, "LAAAAAAAAAAAAAAA")
                a = po_lines.product_id
                print(a)
                print(i.grv_no)
                return {
                    'domain': {
                        'product_id': [('id', 'in', a.ids)]
                    }
                }
        # else:
        #     self.env['stock.picking'].search([('state','=','done'),('picking_type_code','=','incoming'),])

    @api.depends('usd_cost', 'price', 'currency_id', 'product_id')
    def _get_aed_amount(self):
        for rec in self:
            usd = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)
            rec.usd_currency_id = usd.id
            if rec.currency_id.name == 'AED':
                usd = self.env['res.currency'].search([('name', '=', 'USD')])
                rec.aed_price = rec.price
                rec.aed_cost = rec.usd_cost
                rec.usd_org_cost = rec.currency_id.compute(rec.price, usd)
            else:
                aed = self.env['res.currency'].search([('name', '=', 'AED')])
                rec.aed_price = rec.currency_id.compute(rec.price, aed)
                rec.aed_cost = rec.qty * rec.aed_price
                rec.usd_org_cost = rec.price

    @api.depends('cost_sheet.total_aed_amount', 'cost_sheet.total_usd_amount', 'cost_sheet.service_total')
    def compute_import_cost(self):
        for i in self:
            total_aed = i.cost_sheet.total_aed_amount if i.cost_sheet.total_aed_amount else 0
            total_usd = i.cost_sheet.total_usd_amount if i.cost_sheet.total_usd_amount else 0
            if total_usd > 0:
                total = (total_aed + i.cost_sheet.service_total) / total_usd
                i.import_cost = total
            else:
                i.import_cost = 0

    @api.depends('import_cost', 'price')
    def compute_total_cost(self):
        for i in self:
            import_amt = i.import_cost
            usd_price = i.price
            if import_amt > 0:
                i.total_cost = import_amt * usd_price
            else:
                i.total_cost = 0

    @api.depends('total_cost', 'qty')
    def compute_total_amount(self):
        for i in self:
            total_cost = i.total_cost
            qty = i.qty
            if total_cost > 0:
                i.total_amount = total_cost * qty
            else:
                i.total_amount = 0


class CostsheetLine(models.Model):
    _name = 'cost.sheet.line'
    _description = 'Cost Sheet Line'

    sup_cost_id = fields.Many2one('po.cost.sheet', string="ID")
    supplier_id = fields.Many2one('res.partner', string='Supplier')
    product_id = fields.Many2one('product.product', string="Product")
    name = fields.Char(string="Description")
    amount = fields.Float(string="Amount")

    @api.onchange('product_id')
    def onchange_product_id(self):
        if self.product_id:
            for rec in self:
                # rec.name = rec.product_id.name
                # print("rec.product_id.standard_price-->>>", rec.product_id.standard_price)
                rec.amount = rec.product_id.standard_price
