from odoo import models, fields,_
from odoo import tools
from datetime import date

class SupplierBoe(models.TransientModel):
    _name = "boe.supplier.record"

    boe_id = fields.Many2one('bill.of.entry')
    shipment_id = fields.Many2one('shipment.advice')
    product_id = fields.Many2one('product.product')
    lot_name = fields.Char()
    qty_done = fields.Float()
    qty_sold = fields.Float()
    expiry = fields.Date()
    remaining = fields.Float()
    purchase_id =fields.Many2one('purchase.order')
    purchase_date = fields.Date()
    route = fields.Selection([('air', 'Air'), ('ocean', 'Ocean'), ('direct', 'Direct')], string="Route",
                             )


    def load_boe_wise_tree(self):
        sup_reb =  self.env['boe.supplier.record'].search([])
        for el in sup_reb:
            el.unlink()
        view_list = []
        summary_line = self.env['shipment.summary.line'].search([('summary_id.shipment_id.state', 'in',['boe','done']),('summary_id.shipment_id.company_id', '=',self.env.company.id)])
        qty_sold = 0
        for line in summary_line:
            lot=self.env['stock.production.lot'].search([('name','=',line.lot_name),('product_id','=',line.product_id.id)],limit=1)
            if len(lot) == 1:
                sale_line = self.env['stock.move.line'].search(
                    [('lot_id', '=', lot.id), ('product_id', '=', line.product_id.id),('picking_id.state','=','done'),('picking_id.picking_type_code','=','outgoing')])
                qty_sold = sum(sale_line.mapped('qty_done'))
            view_id = self.env['boe.supplier.record'].create(
                {'boe_id': line.summary_id.shipment_id.bill_of_entry_id.id, 'shipment_id': line.summary_id.shipment_id.id,'product_id': line.product_id.id,
                 'lot_name': line.lot_name, 'qty_sold':qty_sold,'qty_done': line.qty_done, 'expiry': line.expiry_date,'purchase_id':lot.purchase_id.id if len(lot)==1 else False,'remaining':line.qty_done - qty_sold,'purchase_date':lot.purchase_id.date_order if len(lot)==1 else False,'route':lot.purchase_id.route if len(lot)==1 else False})
            view_list.append(view_id.id)
        return {
            'name': _('BOE Wise'),
            'view_type': 'form',
            'view_mode': 'tree,pivot',
            'pivot_view_id': [self.env.ref('kg_oki_purchase.view_boe_pivot').id],
            # 'view_id': self.env.ref('sales_reports.view_rebate_tree').id,
            'context':{'search_default_group_by_boe_id': 1},
            'res_model': 'boe.supplier.record',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }



