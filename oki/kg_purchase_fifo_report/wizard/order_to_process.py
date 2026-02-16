from odoo import models, fields, api, _


class OrderToProcessFIFO(models.TransientModel):
    _name = "order.to.process.fifo"
    _description = "Order to Process (FIFO) Report"

    customer_name = fields.Char(string="Customer")
    so_ref_number = fields.Char(string="SO Ref")
    sale_order_id = fields.Many2one('sale.order')
    ordered_quantity = fields.Float(string="Ordered Quantity")
    product_name = fields.Many2one('product.product', string="Product")  # Changed to Many2one
    on_hand_quantity = fields.Float(string="On Hand Quantity")
    ordered_quantity_fifo = fields.Float(string="Ordered Stock ")
    required_quantity = fields.Float(string="Required Quantity")
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company.id)


    def load_order_to_process_fifo(self):
        sale_lines = self.env['sale.order.line'].search([
            ('order_id.state', 'in', ['sale', 'approved']),
            ('company_id', '=', self.env.company.id)], order="id asc")
        
        domain_list = []
        products = list(set(sale_lines.mapped('product_id')))
        for product in products:
            s_line = sale_lines.filtered(lambda x: x.product_id == product)
            hand_qty = 0
            lots = self.env['stock.production.lot'].search([('product_id', '=', product.id),('product_qty','>',0)], order="id asc")
            for lot in lots:
                keep = self.env['po.lot.keep'].search([('lot_id', '=', lot.id)])
                used_qty = sum(keep.mapped('qty'))
                lot_remain = (lot.product_qty - used_qty) if (lot.product_qty - used_qty) > 0 else 0
                hand_qty += lot_remain
            for line in s_line:
                if (line.product_uom_qty - line.qty_delivered) > 0 and not line.order_id.is_po_created:
                    record = self.env['order.to.process.fifo'].create({
                        'customer_name': line.order_id.partner_id.name,
                        'so_ref_number': line.order_id.name,
                        'sale_order_id': line.order_id.id,
                        'product_name': product.id,
                        'ordered_quantity': line.product_uom_qty - line.qty_delivered,
                        'on_hand_quantity': hand_qty,
                        'required_quantity': (line.product_uom_qty - line.qty_delivered) - hand_qty if ((line.product_uom_qty - line.qty_delivered) - hand_qty)>0 else 0 ,
                    })
                    domain_list.append(record.id)
                    if (line.product_uom_qty - line.qty_delivered) > hand_qty:
                        hand_qty = 0
                    else:
                        # if already having requested qty then ohhand for next so should be remaining qty
                        hand_qty = hand_qty -(line.product_uom_qty - line.qty_delivered)
                #
                #
                #
                #
                # hand_qty = 0.00
                # product = line.product_id
                # ordered_qty = line.product_uom_qty
                #
                # stock_moves = self.env['stock.move'].search([
                #     ('product_id', '=', product.id),
                #     ('state', '=', 'assigned'),
                #     ('location_dest_id.usage', '=', 'customer'),
                #     ('company_id', '=', self.env.company.id), ('picking_id', 'in', line.order_id.picking_ids.ids)],
                #     order='date')
                #
                # pending_po_qty = sum(
                #     po_line.product_qty - po_line.qty_received
                #     for po_line in self.env['purchase.order.line'].search([
                #         ('product_id', '=', product.id),
                #         ('order_id.state', '=', 'purchase'),
                #         ('company_id', '=', self.env.company.id), ]))
                #
                # ordered_qty_fifo = pending_po_qty
                # for move in stock_moves:
                #     if move.move_line_ids:
                #         for mol in move.move_line_ids:
                #             lot_id = self.env['stock.production.lot'].search(
                #                 [('id', '=', mol.lot_id.id), ('product_id', '=', line.product_id.id)])
                #             prod_lot_list = prod_lot_list if isinstance(prod_lot_list, list) else []
                #
                #             if any(prod_lot['product_id'] == line.product_id.id and prod_lot['lot_id'] == lot_id.id for
                #                    prod_lot in prod_lot_list):
                #                 onhand_qty = onhand_qty - mol.product_uom_qty
                #             else:
                #                 onhand_qty = lot_id.product_qty
                #                 prod_lot_list.append({
                #                     'product_id': line.product_id.id,
                #                     'lot_id': lot_id.id
                #                 })
                #                 hand_qty+=onhand_qty
                #
                #             required_qty = max(0, ordered_qty - onhand_qty)
                #
                #             record = self.env['order.to.process.fifo'].create({
                #                 'customer_name': line.order_id.partner_id.name,
                #                 'so_ref_number': line.order_id.name,
                #                 'sale_order_id':line.order_id.id,
                #                 'product_name': product.id,
                #                 'ordered_quantity': ordered_qty,
                #                 'on_hand_quantity': onhand_qty,
                #                 'ordered_quantity_fifo': ordered_qty_fifo,
                #                 'required_quantity': required_qty,
                #             })
                #             domain_list.append(record.id)

        return {
            'name': _('Order to Process (FIFO) Report'),
            'view_type': 'form',
            'view_mode': 'tree',
            'domain': [('id', 'in', domain_list)],
            'res_model': 'order.to.process.fifo',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }

    def open_wizard(self):
        return {
            'name': _('Create Purchase Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'create.po.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_fifo_ids': [(6, 0, self.ids)]},
        }
