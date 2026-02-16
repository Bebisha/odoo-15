# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import xlsxwriter
from io import BytesIO
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class QuickSearch(models.TransientModel):
    _name = 'quick.search'
    _description = 'Qick search wizard'

    @api.depends('cost', 'margin')
    def compute_sale_price(self):
        for data in self:
            if data.cost != 0 and data.margin != 0:
                data.sale_price = data.cost + ((data.margin * data.cost) / 100)
            else:
                data.sale_price = data.cost

    @api.model
    def company_wise_get_customer(self):
        llc = []
        fze = []
        if self.env.company.company_wise == 'llc':
            llc = self.env['res.partner'].search(
                ['|', ('company_id.company_wise', '=', 'llc'), ('company_id', '=', False),
                 ('customer_rank', '!=', 0)]).ids
            return llc
        if self.env.company.company_wise == 'fze':
            fze = self.env['res.partner'].search(
                ['|', ('company_id.company_wise', '=', 'fze'), ('company_id', '=', False),
                 ('customer_rank', '!=', 0)]).ids
            return fze

    def company_wise_get_supplier(self):
        llc = []
        fze = []
        if self.env.company.company_wise == 'llc':
            llc = self.env['res.partner'].search(
                ['|', ('company_id.company_wise', '=', 'llc'), ('company_id', '=', False),
                 ('supplier_rank', '!=', 0)]).ids
            return llc
        if self.env.company.company_wise == 'fze':
            fze = self.env['res.partner'].search(
                ['|', ('company_id.company_wise', '=', 'fze'), ('company_id', '=', False),
                 ('supplier_rank', '!=', 0)]).ids
            return fze

    company_wise_cus = fields.Many2many('res.partner', 'res_partner_rel', string="Company Wise Customer",
                                        default=company_wise_get_customer)
    company_wise_sup = fields.Many2many('res.partner', 'res_sup_rel', string="Company Wise Supplier",
                                        default=company_wise_get_supplier)

    product_id = fields.Many2one('product.product')
    customer_id = fields.Many2one('res.partner')
    supplier_id = fields.Many2one('res.partner')

    search_line_ids = fields.One2many('quick.search.line', 'search_id')
    search_purchase_line_ids = fields.One2many('quick.search.purchase.line', 'search_id')
    search_inv_line_ids = fields.One2many('quick.search.inv.line', 'search_id')
    search_git_line_ids = fields.One2many('quick.search.git_line', 'search_id')
    search_lot_line_ids = fields.One2many('quick.search.lot.line', 'search_id')
    data_status = fields.Boolean()
    onhand_qty = fields.Float(string="On Hand Qty")
    cost = fields.Float(string="Cost", related='product_id.standard_price')
    margin = fields.Float(string="Margin(%)")
    sale_price = fields.Float(string="Sale Price", compute=compute_sale_price)
    is_purchase = fields.Boolean(default=False)
    fze_onhand_qty = fields.Float(string='OKI ME On hand', readonly=True, store=True)
    llc_onhand_qty = fields.Float(string='LLC On Hand Qty', readonly=True, store=True)
    third_party = fields.Float(string='RHS On Hand Qty', readonly=True, store=True)

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    order_qty = fields.Float(string="Ordered Qty")
    total_reserve_qty = fields.Float(string="Reserve Qty")

    @api.onchange('product_id', 'customer_id', 'supplier_id','is_purchase')
    def onchange_product_id(self):
            if not self.supplier_id:
                purchase_data = self.env['purchase.order.line'].search(
                    [('order_id.state', 'in', ('purchase', 'done')),('ignored_remaining', '=', False), ('product_id', '=', self.product_id.id),
                     ])
            else:
                purchase_data = self.env['purchase.order.line'].search(
                    [('order_id.state', 'in', ('purchase', 'done')),('ignored_remaining', '=', False), ('product_id', '=', self.product_id.id),

                     ('order_id.partner_id', '=', self.supplier_id.id)])
            self.order_qty = sum(purchase_data.mapped('product_qty')) - sum(purchase_data.mapped('qty_received'))
            print("here--->")
            if not self.customer_id:
                all_sale_data = self.env['sale.order.line'].search(
                    [('product_id', '=', self.product_id.id),('ignored_remaining', '=', False), ('order_id.state', 'in', ('sale', 'done', 'approved'))])

                llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id
                # sale_data = all_sale_data.filtered(lambda x: x.order_id.partner_id != llc_partner)
                sale_data = all_sale_data
                print("sale_data--->1", sale_data)
            else:
                all_sale_data = self.env['sale.order.line'].search(
                    [('product_id', '=', self.product_id.id),('ignored_remaining', '=', False), ('order_id.state', 'in', ('sale', 'done', 'approved')),
                     ('order_id.partner_id', '=', self.customer_id.id)])
                llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id
                # sale_data = all_sale_data.filtered(lambda x: x.order_id.partner_id != llc_partner)
                sale_data = all_sale_data
                print("sale_data--->",sale_data)
            self.total_reserve_qty = sum(sale_data.mapped('product_uom_qty')) - sum(sale_data.mapped('qty_delivered'))


    @api.onchange('product_id', 'customer_id', 'supplier_id','is_purchase')
    def onchange_product_customer(self):
        lot_vals = []
        if self.product_id:
            # llc onhand
            llc = self.env['res.company'].search([('company_wise', '=', 'llc')])
            llc_warehouse = self.env['stock.warehouse'].sudo().search([('company_id', '=', llc.id)])
            llc_qty = 0
            for ware in llc_warehouse:
                llc_qty += self.product_id.sudo().with_context(
                    location=ware.lot_stock_id.id).qty_available
            self.llc_onhand_qty = llc_qty
            # self.order_id.llc_onhand_qty = product_id.sudo().with_context(location=llc_warehouse.lot_stock_id.id).qty_available

            # fze onhand
            fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
            fze_warehouse = self.env['stock.warehouse'].sudo().search(
                [('is_third_party', '=', False), ('company_id', '=', fze.id)])
            fze_qty = 0
            thrd_qty = 0
            for ware in fze_warehouse:
                fze_locations = self.env['stock.location'].sudo().search([('is_third_party', '=', False),('usage','=','internal'),('warehouse_id','=',ware.id)])
                for loc in fze_locations:
                    fze_qty += self.product_id.sudo().with_context(
                        location=loc.id).qty_available
                third_locations = self.env['stock.location'].sudo().search([('is_third_party', '=', True), ('usage', '=', 'internal'), ('warehouse_id', '=', ware.id)])
                for loc in third_locations:
                    thrd_qty += self.product_id.sudo().with_context(
                        location=loc.id).qty_available

            self.fze_onhand_qty = fze_qty

            # 3rd party onhand
            # fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
            # third_warehouse = self.env['stock.warehouse'].sudo().search(
            #     [('is_third_party', '=', True), ('company_id', '=', fze.id)])
            # thrd_qty = 0
            # for ware in third_warehouse:
            #     thrd_qty += self.product_id.sudo().with_context(
            #         location=ware.lot_stock_id.id).qty_available
            self.third_party = thrd_qty

            self.onhand_qty = fze_qty + thrd_qty + llc_qty

            self.get_search_details()
            if self.is_purchase:
                self.search_lot_line_ids = False
                domain = [('company_id', '=', self.env.company.id), ('product_id', '=', self.product_id.id)]
                if self.supplier_id:
                    domain.append(('vendor_id', '=', self.supplier_id.id))
                lot_id = self.env['stock.production.lot'].search(
                    domain)
                for vals in lot_id:
                    lines = (0, 0, {
                        'lot_number': vals.name,
                        'balance_qty': vals.product_qty,
                        'purchase_rate': vals.rate,
                        'landed_cost': vals.landed_cost,
                    })
                    lot_vals.append(lines)

                self.write({
                    'search_lot_line_ids': lot_vals
                })

    def print_xlsx(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            # 'output_type': self.read()[0]['output_type'][0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)
        c = self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Product Details'
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()
        filename += '%2Exlsx'
        # self.get_search_details()
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        bold = workbook.add_format({'bold': True})
        cs_grp_gs = workbook.add_format({'color': 'black', 'align': 'left'})
        text_bold = workbook.add_format({'align': 'center', 'bold': True})
        reorder_sheet = workbook.add_worksheet("Reserved Quantity")
        row = 0
        if self.product_id:
            reorder_sheet.write(row, 2, 'Product:' + str(self.product_id.name), text_bold)
        if self.customer_id:
            reorder_sheet.write(row, 7, 'Customer:' + str(self.customer_id.name), text_bold)
        if self.supplier_id:
            reorder_sheet.write(row, 7, 'Supplier:' + str(self.supplier_id.name), text_bold)
        row += 1
        reorder_sheet.set_column(row, 1, 10)
        reorder_sheet.set_column(row, 2, 15)
        reorder_sheet.set_column(row, 3, 15)
        reorder_sheet.set_column(row, 4, 20)
        reorder_sheet.set_column(row, 5, 17)
        reorder_sheet.set_column(row, 6, 17)
        reorder_sheet.set_column(row, 7, 17)
        reorder_sheet.set_column(row, 8, 17)
        reorder_sheet.set_column(row, 9, 17)
        if not self.is_purchase:
            reorder_sheet.write(row, 0, 'No', cs_grp_gs)
            reorder_sheet.write(row, 1, 'Order Date', cs_grp_gs)
            reorder_sheet.write(row, 2, 'Sale Qty', cs_grp_gs)
            reorder_sheet.write(row, 3, 'Deliver Qty', cs_grp_gs)
            reorder_sheet.write(row, 4, 'Invoiced Qty', cs_grp_gs)
            reorder_sheet.write(row, 5, 'Balance Qty', cs_grp_gs)
            reorder_sheet.write(row, 6, 'Customer', cs_grp_gs)
            reorder_sheet.write(row, 7, 'Sale Order', cs_grp_gs)
            reorder_sheet.write(row, 8, 'Unit Price', cs_grp_gs)
            reorder_sheet.write(row, 9, 'Total', cs_grp_gs)
            row += 1
            i = 1
            for line in self.search_line_ids:
                reorder_sheet.write(row, 0, i, cs_grp_gs)
                reorder_sheet.write(row, 1, line.date_order if line.date_order else '', cs_grp_gs)
                reorder_sheet.write(row, 2, line.sale_qty, cs_grp_gs)
                reorder_sheet.write(row, 3, line.dlvr_qty, cs_grp_gs)
                reorder_sheet.write(row, 4, line.inv_qty, cs_grp_gs)
                reorder_sheet.write(row, 5, line.blnc_qty, cs_grp_gs)
                reorder_sheet.write(row, 6, line.customer_id.name if line.customer_id else '', cs_grp_gs)
                reorder_sheet.write(row, 7, line.sale_order if line.sale_order else '', cs_grp_gs)
                reorder_sheet.write(row, 8, line.sale_price, cs_grp_gs)
                reorder_sheet.write(row, 9, line.total, cs_grp_gs)
                i += 1
                row += 1
        else:
            reorder_sheet.write(row, 0, 'No', cs_grp_gs)
            reorder_sheet.write(row, 1, 'Order Date', cs_grp_gs)
            reorder_sheet.write(row, 2, 'Purchase Qty', cs_grp_gs)
            reorder_sheet.write(row, 3, 'Received Qty', cs_grp_gs)
            reorder_sheet.write(row, 4, 'Billed Qty', cs_grp_gs)
            reorder_sheet.write(row, 5, 'Balance Qty', cs_grp_gs)
            reorder_sheet.write(row, 6, 'Purchase Order', cs_grp_gs)
            reorder_sheet.write(row, 7, 'Vendor', cs_grp_gs)
            reorder_sheet.write(row, 8, 'Purchase Price', cs_grp_gs)
            reorder_sheet.write(row, 9, 'Total', cs_grp_gs)
            row += 1
            i = 1
            for line in self.search_purchase_line_ids:
                reorder_sheet.write(row, 0, i, cs_grp_gs)
                reorder_sheet.write(row, 1, line.date_order if line.date_order else '', cs_grp_gs)
                reorder_sheet.write(row, 2, line.purchase_qty, cs_grp_gs)
                reorder_sheet.write(row, 3, line.rcv_qty, cs_grp_gs)
                reorder_sheet.write(row, 4, line.billed_qty, cs_grp_gs)
                reorder_sheet.write(row, 5, line.blnc_qty, cs_grp_gs)
                reorder_sheet.write(row, 6, line.purchase_order if line.purchase_order else '', cs_grp_gs)
                reorder_sheet.write(row, 7, line.vendor_id.name if line.vendor_id else '', cs_grp_gs)
                reorder_sheet.write(row, 8, line.purchase_price, cs_grp_gs)
                reorder_sheet.write(row, 9, line.total, cs_grp_gs)
                i += 1
                row += 1

    def get_search_details(self):
        self.search_line_ids = False
        self.search_git_line_ids = False
        self.data_status = False
        self.search_inv_line_ids = False
        self.search_purchase_line_ids = False
        company = self.env.company.id
        cr = self._cr
        if self.is_purchase:
            if not self.supplier_id:
                purchase_data = self.env['purchase.order.line'].search(
                    [('order_id.state', 'in', ('purchase', 'done')),('ignored_remaining', '=', False), ('product_id', '=', self.product_id.id),
                     ])
            else:
                purchase_data = self.env['purchase.order.line'].search(
                    [('order_id.state', 'in', ('purchase', 'done')),('ignored_remaining', '=', False), ('product_id', '=', self.product_id.id),

                     ('order_id.partner_id', '=', self.supplier_id.id)])

            details_list = []
            git_list = []
            for i in purchase_data:
                if i.product_qty != i.qty_received:
                    details_list.append((0, 0, {'total': (i.product_qty -i.qty_received) * i.price_unit,
                                                'purchase_order': i.order_id.name,
                                                'date_order': i.date_order, 'purchase_qty': i.product_qty ,
                                                'rcv_qty': i.qty_received, 'billed_qty': i.qty_invoiced,
                                                'search_id': self.id, 'purchase_price': i.price_unit,
                                                'blnc_qty':(i.product_qty -i.qty_received),
                                                'vendor_id': i.partner_id.id, 'currency_id': i.currency_id.id}))
                    # ordr_qty += i['po_qty']
                    # dlv += i['received_qty']
                # reserve += i['open_qty']
            # on_ordered = ordr_qty - dlv
            # lot = self.env['stock.production.lot'].search([('product_id', '=', self.product_id.id)])
            # for lt in lot:
            # 	quants = lt.quant_ids.filtered(lambda q: q.location_id.usage in ['internal', 'transit'])
            # 	reserve = sum(quants.mapped('reserved_quantity'))
            if len(details_list) == 0:
                self.data_status = True
            self.search_purchase_line_ids = details_list

        else:
            details_list = []
            ordr_qty = 0
            dlv = 0
            git_list = []
            reserve = 0
            llc_partner = self.env['res.company'].search([('company_wise', '=', 'llc')]).partner_id.id
            llc = self.env['res.company'].search([('company_wise', '=', 'llc')]).id
            fze = self.env['res.company'].search([('company_wise', '=', 'fze')]).id
            domain = [('order_id.state', 'in', ('sale','approved', 'done')),('ignored_remaining', '=', False), ('product_id', '=', self.product_id.id)]
            if self.customer_id:
                domain.append(('order_id.partner_id', '=', self.customer_id.id))
            # if self.env.company.id == llc:
            #     domain.append(('company_id', '=', llc))
            # else:
            #     domain.append(('company_id', '=', fze))
            all_confrm_orders = self.env['sale.order.line'].search(domain)
            # confrm_orders = all_confrm_orders.filtered(lambda x: x.order_id.partner_id != llc_partner)
            confrm_orders = all_confrm_orders
            for order in confrm_orders:
                if order.product_uom_qty != order.qty_delivered:
                    details_list.append((0, 0, {'customer_id': order.order_id.partner_id.id,
                                                'total': (
                                                                 order.product_uom_qty - order.qty_invoiced) * order.price_unit,
                                                'sale_order': order.order_id.name,
                                                'lpo': order.order_id.client_order_ref,
                                                'date_order': order.order_id.date_order,
                                                'sale_qty': order.product_uom_qty, 'search_id': self.id,
                                                'dlvr_qty': order.qty_delivered,
                                                'company':(order.order_id.company_id.company_wise).upper(),
                                                'inv_qty': order.qty_invoiced,
                                                'blnc_qty': order.product_uom_qty - order.qty_invoiced,
                                                'sale_price': order.price_unit, 'currency_id': order.currency_id.id}))
            if len(details_list) == 0:
                self.data_status = True
            self.search_line_ids = details_list
        if self.customer_id:
            domain = [('move_id.state', '=', 'posted'), ('partner_id', '=', self.customer_id.id),
                      ('move_id.move_type', '=', 'out_invoice'),('exclude_from_invoice_tab','=',False), ('move_id.company_id', '=', self.env.company.id)]
            if self.product_id:
                domain.append(('product_id', '=', self.product_id.id))
            mv_line = self.env['account.move.line'].search(domain)
            inv_list = []
            for line in mv_line:
                inv_list.append(
                    (0, 0, {'inv_date': line.move_id.invoice_date,
                            'inv_no': line.move_id.name,
                            'lpo': line.sale_line_ids[0].order_id.client_order_ref if line.sale_line_ids else '',
                            'inv_qty': line.quantity, 'unit_price': line.price_unit,
                            'total': line.quantity * line.price_unit,
                            'currency_id': line.currency_id}))
            self.search_inv_line_ids = inv_list

        domain = [('product_id', '=', self.product_id.id), ('shipment_id.state', 'in', ['open']),
                  ('company_id', '=', self.env.company.id)]
        if self.supplier_id:
            domain.append(('vendor_id', '=', self.supplier_id.id))
        shipments = self.env['shipment.advice.line'].search(domain)
        # git = list(set(shipments.mapped('shipment_id')))
        # print("git --->>",shipments)
        for shipment in shipments:
            # shp = shipments.filtered(lambda x: x.shipment_id == shipment)
            # total = sum(shp.mapped('shipped_packaging_qty'))
            # po_onordered = self.env['purchase.order.line'].search(
            #     [('product_id', '=', self.product_id.id), ('order_id.state', 'in', ['purchase', 'done'])])
            # on_ordered = sum(po_onordered.mapped('shipment_remaing_qty'))
            # lot = self.env['stock.production.lot'].search(
            #     [('shipment_advice', '=', shipment.id), ('product_id', '=', self.product_id.id)])
            # for lt in lot:
            git_list.append(
                (0, 0, {'git_no': shipment.shipment_id.name, 'arrival_date': shipment.shipment_id.arrival_date,
                        'create_date': shipment.shipment_id.create_date, 'git': shipment.shipped_packaging_qty,
                        'purchase_id': shipment.purchase_id.id,
                        'cost': shipment.purchase_line_id.price_unit}))
        self.search_git_line_ids = git_list
        return {
            'name': _('Search Result'),
            'view_type': 'form',
            'view_mode': 'form',
            'view_id': self.env.ref('kg_oki_quick_search.qiuck_search_form').id,
            'res_model': 'quick.search',
            'context': "{'type':'out_invoice'}",
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.id
        }


class QuickSearchLine(models.TransientModel):
    _name = 'quick.search.line'
    _description = 'Qick Search Line'

    search_id = fields.Many2one('quick.search')
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    sale_order = fields.Char()
    lpo = fields.Char(string="LPO")
    sale_qty = fields.Float()
    inv_qty = fields.Float()
    dlvr_qty = fields.Float()
    blnc_qty = fields.Float()
    company = fields.Char()
    sale_price = fields.Monetary()
    date_order = fields.Date()
    total = fields.Float()
    customer_id = fields.Many2one('res.partner')


class QuickSearchInvLine(models.TransientModel):
    _name = 'quick.search.inv.line'
    _description = 'Qick Search Line'

    search_id = fields.Many2one('quick.search')
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    inv_date = fields.Date()
    lpo = fields.Char(string="LPO")
    inv_qty = fields.Float()
    unit_price = fields.Float()
    total = fields.Float()
    inv_no = fields.Char()


class QuickSearchPurchaseLine(models.TransientModel):
    _name = 'quick.search.purchase.line'
    _description = 'Qick Search Line'

    search_id = fields.Many2one('quick.search')
    date_order = fields.Date()
    purchase_order = fields.Char()
    purchase_qty = fields.Float()
    billed_qty = fields.Float()
    rcv_qty = fields.Float()
    blnc_qty = fields.Float()
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    purchase_price = fields.Monetary()
    total = fields.Float()
    vendor_id = fields.Many2one('res.partner')


class QuickSearchGitLine(models.TransientModel):
    _name = 'quick.search.git_line'
    _description = 'Qick Search Line'

    @api.depends('cost', 'margin')
    def compute_sale_price(self):
        for data in self:
            if data.cost != 0 and data.margin != 0:
                data.sale_price = data.cost + ((data.margin * data.cost) / 100)
            else:
                data.sale_price = data.cost

    search_id = fields.Many2one('quick.search')
    purchase_id = fields.Many2one('purchase.order')
    git = fields.Float()
    onordered = fields.Float()
    reserved = fields.Float()
    git_no = fields.Char()
    arrival_date = fields.Date()
    create_date = fields.Date()
    cost = fields.Float(string="Cost", )
    margin = fields.Float(string="Margin(%)")
    sale_price = fields.Float(string="Sale Price", compute=compute_sale_price)


class QuickSearchLotLine(models.TransientModel):
    _name = 'quick.search.lot.line'
    _description = 'Qick Search Lot Line'

    @api.depends('landed_cost', 'margin')
    def compute_sale_price(self):
        for data in self:
            if data.landed_cost != 0 and data.margin != 0:
                data.sale_price = data.landed_cost + ((data.margin * data.landed_cost) / 100)
            else:
                data.sale_price = data.landed_cost

    search_id = fields.Many2one('quick.search')
    lot_number = fields.Char(string="GRN")
    # lot_number = fields.Many2one('stock.production.lot', string="Lot/Serial Number")
    balance_qty = fields.Float(string="Balance Quantity")
    purchase_rate = fields.Float(string="Purchase Rate")
    landed_cost = fields.Float(string="Landed Cost")
    margin = fields.Float(string="Margin(%)")
    sale_price = fields.Float(string="Sale Price", compute=compute_sale_price)
