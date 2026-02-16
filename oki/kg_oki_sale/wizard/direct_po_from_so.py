from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class SalefromPurchase(models.TransientModel):
    _name = "sale.po.creation"
    _description = "PO from SO"

    @api.model
    def get_default_sale_orders(self):
        # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)             
        return self.env['sale.order'].browse(self._context.get('active_ids', [])).ids

    so_ids = fields.Many2many('sale.order', default=get_default_sale_orders)
    vendor_id = fields.Many2one('res.partner', required=True)
    line_ids = fields.One2many('sale.po.creation.line', 'so_po_id')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string='Company')

    def create_draft_po(self):
        sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        vals = self._prepare_po_vals()
        for order in sale_orders:
            if order.po_created:
                raise ValidationError(_(
                    "Purchase order already created from the sale order %(sale_order)s .",
                    sale_order=order.name,
                ))
        po = self.env['purchase.order'].sudo().create(vals)
        po.button_get_products()
        po.sale_ids = self.so_ids.ids
        for so in sale_orders:
            so.po_created = True
            so.po_ref = po.id
            so.po_reference = po.name
        return {
            'name': _('PO'),
            'view_mode': 'form',
            'res_model': 'purchase.order',
            'view_id': self.sudo().env.ref('purchase.purchase_order_form').id,
            'type': 'ir.actions.act_window',
            'res_id': po.id,
        }

    def _prepare_po_vals(self):
        print('hggggggggg')
        sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        so_name = []
        for so in sale_orders:
            so_name.append(so.name)
        origin = ','.join(so_name)
        po_lines = []
        print(po_lines, 'po_lines')
        for rec in self.line_ids:
            po_lines.append(
                (0, 0, {'product_id': rec.product_id.id, 'name': rec.product_id.name, 'product_qty': rec.quantity,
                        'price_unit': rec.purchase_rate}))
        if len(po_lines) == 0:
            raise ValidationError(_("No product list found for purchase order creation"))

        company = self.env['res.company'].search([('company_wise', '=', 'fze')])
        po_vals = {
            'partner_id': self.vendor_id.id,
            'company_id': company.id if company else False,
            'order_line': po_lines,
            # 'sale_ids': [(6, 0, self.so_ids.ids)],
            # self.env['sale.order'].browse(self._context.get('active_ids', [])).ids,
            'origin': origin,

        }
        print("PO vals", po_vals)

        return po_vals

    @api.onchange('so_ids')
    def so_onchange(self):
        sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        pr_list = []
        append_list = []
        self.line_ids = False
        po_margin = self.company_id.po_margin
        for order in sale_orders:
            for line in order.order_line:
                standard_price = line.product_id.product_tmpl_id.standard_price
                if po_margin > 0:
                    standard_price = standard_price + (standard_price * po_margin / 100)
                pr_list.append(
                    {'purchase_rate': standard_price,
                     'qty': line.product_uom_qty,
                     'product_id': line.product_id.id})
        sort_list = sorted(pr_list, key=lambda d: d['product_id'])
        product_id = sort_list[0]['product_id']
        init = 0
        qty = 0
        pr_list = []
        if len(sort_list) > 0:
            while (init < len(sort_list)):
                if sort_list[init]['product_id'] == product_id:
                    qty += sort_list[init]['qty']
                else:
                    pr_list.append({'qty': qty, 'product_id': sort_list[init - 1]['product_id'],
                                    'purchase_rate': sort_list[init - 1]['purchase_rate']})
                    product_id = sort_list[init]['product_id']
                    qty = sort_list[init]['qty']
                init += 1
            pr_list.append({'qty': qty, 'product_id': sort_list[init - 1]['product_id'],
                            'purchase_rate': sort_list[init - 1]['purchase_rate']})
        for item in pr_list:
            append_list.append((0, 0, {'product_id': item['product_id'], 'quantity': item['qty'],
                                       'purchase_rate': item['purchase_rate']}))
        self.line_ids = append_list


class SaleFromPurchaseLine(models.TransientModel):
    _name = "sale.po.creation.line"

    so_po_id = fields.Many2one('sale.po.creation')
    product_id = fields.Many2one('product.product')
    quantity = fields.Float()
    purchase_rate = fields.Float()


class SalefromPurchaseFZE(models.TransientModel):
    _name = "sale.fzepo.creation"
    _description = "PO from SO"

    @api.model
    def get_default_sale_orders(self):
        # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        return self.env['sale.order'].browse(self._context.get('active_ids', [])).ids

    so_ids = fields.Many2many('sale.order', default=get_default_sale_orders)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string='Company')
    line_ids = fields.One2many('sale.fzepo.creation.line', 'po_fze_id', string='Lines')

    def create_draft_po(self):
        company = self.env.company
        if company.company_wise != 'llc':
            raise ValidationError(_("Only LLC Can create Purchase order.", ))
        sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        vals = self._prepare_po_vals()
        for order in sale_orders:
            if order.po_created:
                raise ValidationError(_(
                    "Purchase order already created from the sale order %(sale_order)s .",
                    sale_order=order.name,
                ))
        po = self.env['purchase.order'].sudo().create(vals)
        po.sale_ids = self.so_ids.ids
        for so in sale_orders:
            so.po_created = True
            so.create_fze = False
            so.po_ref = po.id
            so.po_reference = po.name
        return {
            'name': _('PO'),
            'view_mode': 'form',
            'res_model': 'purchase.order',
            'view_id': self.env.ref('purchase.purchase_order_form').id,
            'type': 'ir.actions.act_window',
            'res_id': po.id,
        }

    def _prepare_po_vals(self):
        print("ooooooooooo")
        sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        so_name = []
        for so in sale_orders:
            so_name.append(so.name)
        origin = ','.join(so_name)
        po_lines = []
        print('po_lines', po_lines)
        # for sale in sale_orders.order_line:
        #     po_lines.append((0, 0, {
        #         'so_partner_id': sale.order_id.partner_id.id,
        #         'product_id': sale.product_id.id,
        #         'name': sale.name,
        #         'product_qty': sale.product_uom_qty,
        #         'price_unit': sale.purchase_price,
        #
        #     }))
        for rec in self.line_ids:
            po_lines.append((0, 0, {
                'product_id': rec.product_id.id,
                'name': rec.product_id.name,
                'product_qty': rec.quantity,
                'price_unit': rec.purchase_rate,
                'sale_cust_id': rec.partner_id.id,
                'so_partner_id': rec.partner_id.id,
            }))
        # for rec in self.line_ids:
        #     # po_lines.append((0, 0, {'product_id':rec.product_id.id,'product_qty':rec.quantity,'price_unit':rec.purchase_rate}))
        #     po_lines.append((0, 0, {'product_id': rec.product_id.id, 'product_qty': rec.quantity,
        #                             'price_unit': rec.product_id.purchase_rate}))
        if len(po_lines) == 0:
            raise ValidationError(_("No product list found for purchase order creation"))

        company = self.env['res.company'].search([('company_wise', '=', 'llc')])
        fze = self.env['res.company'].search([('company_wise', '=', 'fze')])
        po_vals = {
            'partner_id': fze.partner_id.id,
            'company_id': company.id if company else False,
            'sale_ids': [(6, 0, self.so_ids.ids)],
            'order_line': po_lines,
            'sale_cust_id': sale_orders.partner_id.ids,
            # self.env['sale.order'].browse(self._context.get('active_ids', [])).ids,
            'origin': origin,

        }

        return po_vals

    @api.onchange('so_ids')
    def onchange_so_ids(self):
        """ onchange so_id to load the line_ids with fetched datas """
        sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        append_list = []
        po_margin = self.company_id.po_margin
        for order in sale_orders:
            for line in order.order_line:
                standard_price = line.price_unit
                if po_margin > 0:
                    standard_price = (standard_price - (standard_price * po_margin / 100)) * line.product_uom_qty
                append_list.append((0, 0, {
                    'product_id': line.product_id.id,
                    'quantity': line.product_uom_qty,
                    'purchase_rate': standard_price,
                    'partner_id': order.partner_id.id
                }))
        self.line_ids = append_list

    # @api.onchange('so_ids')
    # def onchange_so_ids(self):
    #     """ onchange so_id to load the line_ids with fetched datas """
    #     sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
    #     pr_list = []
    #     append_list = []
    #     self.line_ids = False
    #     po_margin = self.company_id.po_margin
    #     for order in sale_orders:
    #         for line in order.order_line:
    #             standard_price = line.product_id.product_tmpl_id.standard_price
    #             if po_margin > 0:
    #                 standard_price = standard_price + (standard_price * po_margin / 100)
    #             pr_list.append(
    #                 {'purchase_rate': standard_price,
    #                  'qty': line.product_uom_qty,
    #                  'product_id': line.product_id.id})
    #     sort_list = sorted(pr_list, key=lambda d: d['product_id'])
    #     product_id = sort_list[0]['product_id']
    #     init = 0
    #     qty = 0
    #     pr_list = []
    #     if len(sort_list) > 0:
    #         while (init < len(sort_list)):
    #             if sort_list[init]['product_id'] == product_id:
    #                 qty += sort_list[init]['qty']
    #             else:
    #                 pr_list.append({'qty': qty, 'product_id': sort_list[init - 1]['product_id'],
    #                                 'purchase_rate': sort_list[init - 1]['purchase_rate']})
    #                 product_id = sort_list[init]['product_id']
    #                 qty = sort_list[init]['qty']
    #             init += 1
    #         pr_list.append({'qty': qty, 'product_id': sort_list[init - 1]['product_id'],
    #                         'purchase_rate': sort_list[init - 1]['purchase_rate']})
    #     for item in pr_list:
    #         append_list.append((0, 0, {'product_id': item['product_id'], 'quantity': item['qty'],
    #                                    'purchase_rate': item['purchase_rate']}))
    #     self.line_ids = append_list


class SaleFromPurchaseFZELines(models.TransientModel):
    """ sale.fzepo.creation lines """
    _name = 'sale.fzepo.creation.line'
    _description = 'sale.fzepo.creation.line'

    po_fze_id = fields.Many2one('sale.fzepo.creation')
    product_id = fields.Many2one('product.product')
    quantity = fields.Float()
    purchase_rate = fields.Float()
    partner_id = fields.Many2one('res.partner')
