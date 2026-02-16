from odoo import models, fields, _
from odoo import tools
from datetime import date


class SupplierRebate(models.TransientModel):
    _name = "purchase.outstanding"
    po_date = fields.Date()
    po_order_no = fields.Char()
    partner_ref = fields.Char()
    partner_id = fields.Many2one('res.partner', string="Supplier")
    part_no = fields.Char()
    product_id = fields.Char()
    qty_ordered = fields.Float()
    qty_delved = fields.Float()
    balance = fields.Float()
    price = fields.Float()
    route = fields.Selection([('air', 'Air'), ('ocean', 'Ocean'), ('direct', 'Direct')], string="Route")
    amount = fields.Char()
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    amount_in_currency = fields.Monetary(string="Amount(AED)")

    def load_purchase_outstanding(self):
        po_line = self.env['purchase.order.line'].search(
            [('order_id.state', 'in', ['purchase', 'done']), ('ignored_remaining', '=', False),
             ('company_id', '=', self.env.company.id)])
        domian_list = []
        for line in po_line:
            balance_qty = line.product_qty - line.qty_received
            if balance_qty > 0:
                company_currency = self.env.company.currency_id
                amount = line.price_unit * (line.product_qty - line.qty_received)
                amount_in_currency = (line.currency_id._convert(line.price_unit, company_currency,
                                        self.env.company, fields.Date.today()))* (line.product_qty - line.qty_received)
                formatted_amount = f"{line.order_id.currency_id.symbol} {amount:.2f}"
                record = self.env['purchase.outstanding'].create(
                    {'po_date': line.order_id.date_order, 'po_order_no': line.order_id.name,
                     'partner_ref': line.partner_ref,
                     'route': line.order_id.route,
                     'partner_id': line.order_id.partner_id.id, 'part_no': line.product_id.default_code,
                     'product_id': line.product_id.product_tmpl_id.name, 'qty_ordered': line.product_qty,
                     'qty_delved': line.qty_received,
                     'balance': line.product_qty - line.qty_received, 'price': line.price_unit,
                     'amount': formatted_amount,
                     'amount_in_currency':amount_in_currency,
                     })
                domian_list.append(record.id)
        return {
            'name': _('Purchase Outstanding Report'),
            'view_type': 'form',
            'view_mode': 'tree',
            'domain': [('id', 'in', domian_list)],
            'context': {'search_default_po_order': 1},
            'res_model': 'purchase.outstanding',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }
