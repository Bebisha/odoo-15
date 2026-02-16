from odoo import api, fields, models, _
from odoo.exceptions import UserError

from datetime import datetime


class BillOfEntry(models.Model):
    _name = 'bill.of.entry'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _sql_constraints = [
        ('name_uniq', 'CHECK(1=1)', 'Exists ! Bill No must be unique !'),
    ]
    _rec_name = 'complete_name'


    def name_get(self):
        result = []
        for rec in self:
            if rec.boe_seq != 'New':
                result.append((rec.id, '%s [%s]' % (rec.complete_name ,rec.boe_seq)))
            else:
                result.append((rec.id, '%s' % (rec.complete_name)))
        return result

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = args or []
        domain = []
        if name:
            domain = ['|', ('complete_name', operator, name), ('boe_seq', operator, name)]
        return self._search(domain + args, limit=limit)

    @api.constrains('name')
    def check_name(self):
        for x in self:
            if x.name:
                print("oooooooooooo", x.name)
                boe_rec = self.env['bill.of.entry'].search(
                    [('name', '=', x.name), ('id', '!=', x.id)])
                if boe_rec:
                    raise UserError(_('Exists ! Bill No must be unique !'))


    boe_seq = fields.Char(default=lambda self: _('New'), copy=False)
    name = fields.Char('Bill No', size=15, required=True, tracking=True)
    complete_name = fields.Char('Complete Name', compute='comp_name', store=True)
    picking_id = fields.Many2one('stock.picking', 'GRN', tracking=True)
    partner_id = fields.Many2one('res.partner', 'Supplier', tracking=True)
    grn_no = fields.Char('GRN No', tracking=True)
    grn_date = fields.Date('GRN Date', tracking=True)
    boe_type = fields.Selection([('local', 'Local'), ('import', 'Import'), ('b2b', 'Back to Back'),('fze_transfer', 'FZE Transfer'),('fze_transit', 'FZE Transit')],
                                'Bill of Entry Type',
                                default='local', required=True, tracking=True)
    deposit_ref = fields.Char('Deposit Ref', tracking=True)
    bl_awb_no = fields.Char('BL/AWB No', tracking=True)
    carriers_agent = fields.Char('Carriers Agent', tracking=True)
    point_of_shipment = fields.Char('Port of Shipment', tracking=True)
    port_of_discharge = fields.Char('Port of Discharge', tracking=True)
    vessel_fight_no = fields.Char('Vessel / Flight no', tracking=True)
    boe_weight = fields.Char('Kg / Lbs', tracking=True)
    boe_volume = fields.Float('Volume', tracking=True)
    packages = fields.Char('Packages', tracking=True)
    shipment = fields.Char('Shipment', tracking=True)
    port_expiry = fields.Date('Port Expiry', tracking=True)
    po_number = fields.Char('PO Number', required=True, tracking=True)
    boe_value = fields.Monetary('BE Value', required=True, tracking=True)
    ttl_containers = fields.Integer('Total Containers', tracking=True)
    boe_expiry = fields.Date('BE Expiry', tracking=True)
    arrival_date = fields.Date('Arrival Date', tracking=True)
    voyage_no = fields.Char('Voyage No', tracking=True)
    origin_country_id = fields.Many2many('res.country', 'boe_country_rel', 'boe_id', 'country_id', 'Country of Origin',
                                         required=True, tracking=True)
    currency_id = fields.Many2one('res.currency', 'Currency', required=True, tracking=True,
                                  default=lambda self: self.env.user.company_id.currency_id)
    remarks = fields.Text('Remarks')
    amount = fields.Monetary('Amount', tracking=True)
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirmed')], 'State', default='draft', tracking=True)
    company_id = fields.Many2one('res.company', 'Company', required=True, index=True,
                                 default=lambda self: self.env.company, tracking=True)
    carrier_name = fields.Char('Carriers Name')
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', domain="[('company_id', '=', company_id)]",
                                   tracking=True)
    do_number = fields.Char('DO Number', required=True, tracking=True)
    do_date = fields.Date('DO Date', required=True, tracking=True)
    be_date = fields.Date('BE Date', required=True, tracking=True)
    shipment_advice_id = fields.Many2one('shipment.advice', string="GIT No")

    is_done_cost_sheet = fields.Boolean(string="Is Done CS", default=False)

    @api.model
    def create(self,vals):
        if vals.get('boe_seq', 'New') == 'New':
            vals['boe_seq'] = self.env['ir.sequence'].next_by_code('bill.of.entry')
        if vals.get('shipment_advice_id'):
            shpmnt = self.env['shipment.advice'].search([('id','=',vals.get('shipment_advice_id'))])
            shpmnt.is_boe = True
            shpmnt.bill_of_entry_id = self.id
            shpmnt.state = 'boe'
        return super(BillOfEntry, self).create(vals)

    @api.depends('be_date', 'name')
    def comp_name(self):
        for rec in self:
            if rec.be_date:
                rec.complete_name = rec.name + '-' + str(rec.be_date)
            else:
                rec.complete_name = rec.name

    def confirm(self):
        self.state = 'confirm'
        self.shipment_advice_id.bill_of_entry_id = self.id
        self.shipment_advice_id.action_done()
        if self.shipment_advice_id:
            return {
                'name': 'GIT',
                'type': 'ir.actions.act_window',
                'res_model': 'shipment.advice',
                'views': [[self.env.ref('kg_oki_purchase.shipment_advice_form').id, 'form']],
                'res_id': self.shipment_advice_id.id,
                'target': 'main',
            }

    @api.onchange('picking_id')
    def onchange_picking_id(self):
        if self.picking_id:
            self.partner_id = self.picking_id.partner_id.id
            self.amount = self.picking_id.amount_total
            self.grn_date = self.picking_id.create_date
            self.arrival_date = self.picking_id.scheduled_date
            self.currency_id = self.picking_id.currency_id.id
        else:
            self.partner_id = False
            self.amount = False
            self.grn_date = False
            self.arrival_date = False
            self.currency_id = False


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'
    stock_boe_id = fields.Many2one('stock.bill.of.entry', 'BOE Stock')
    boe_id = fields.Many2one('bill.of.entry', 'BOE')

    # @api.onchange('lot_id')
    # def onchange_lot(self):
    #     if self.lot_id:
    #         self.boe_id = self.lot_id.boe_id and self.lot_id.boe_id.id
