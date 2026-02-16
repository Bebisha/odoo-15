from odoo import models, fields, _,api
from odoo import tools
from datetime import date


class SupplierRebate(models.Model):
    _name = "supplier.rebate"

    # @api.model
    # def default_get(self, fields_list):
    #     res = super(SupplierRebate, self).default_get(fields_list)
    #     res['rebate_120_label'] = str(self.reb_per_1)+ " %"
    #     res['rebate_130_label'] = str(self.reb_per_2) + " %"
    #     return res

    reb_per_1 = fields.Char()
    reb_per_2 = fields.Char()
    name = fields.Char(string="")
    q1 = fields.Float(string="Q1")
    q2 = fields.Float(string="Q2")
    q3 = fields.Float(string="Q3")
    q4 = fields.Float(string="Q4")
    total = fields.Float(string="TOTAL")
    rebate_100 = fields.Float(string="REBATE 100% (1%)")
    rebate_120 = fields.Float()
    rebate_130 = fields.Float()

    partner_id = fields.Many2one('res.partner', 'Supplier', readonly=True)
    target = fields.Float(readonly=True)
    till_date_billing = fields.Float()
    balance = fields.Float()
    open_orders = fields.Float()
    rebate_per = fields.Float(string="Rebate Percentage")
    rebate_amount = fields.Float()
    achievement = fields.Float()

    # def load_supplier_tree(self):
    #     sup_reb = self.env['supplier.rebate'].search([])
    #     for el in sup_reb:
    #         el.unlink()
    #     supplier = self.env['res.partner'].search([('supplier_rank', '>', 0)])
    #     print(supplier)
    #     today = date.today()
    #     print(today)
    #     view_list = []
    #     for sup in supplier:
    #         rebate_conf = self.env['supplier.rebate.conf'].search(
    #             [('date_start', '<=', today), ('date_end', '>=', today), ('partner_id', '=', sup.id),
    #              ('state', '=', 'confirmed')], limit=1)
    #         git_total = 0
    #         rec_total = 0
    #         if len(rebate_conf) > 0:
    #             git = self.env['shipment.advice.line'].search(
    #                 [('vendor_id', '=', sup.id), ('shipment_id.arrival_date', '>=', rebate_conf.date_start),
    #                  ('shipment_id.arrival_date', '<', rebate_conf.date_end), ('state', '=', 'open')])
    #             for gi in git:
    #                 git_total += gi.shipped_packaging_qty * gi.purchase_line_id.price_unit
    #             receipt = self.env['stock.move'].search(
    #                 [('picking_id.picking_type_code', '=', 'incoming'), ('picking_id.partner_id', '=', sup.id),
    #                  ('picking_id.scheduled_date', '>=', rebate_conf.date_start),
    #                  ('picking_id.scheduled_date', '<', rebate_conf.date_end), ('state', '=', 'done')])
    #             for rec in receipt:
    #                 rec_total += rec.quantity_done * rec.purchase_line_id.price_unit
    #             target = rebate_conf.target
    #             till_date = git_total + rec_total
    #             print("till date--->",till_date)
    #             balance = target - till_date
    #             open = rec_total
    #             rebate_per = 0
    #             if till_date > 0.00:
    #                 rebate_line = self.env['supplier.rebate.conf.line'].search([('rebate_id', '=', rebate_conf.id)],
    #                                                                            order='achive_per desc')
    #                 rebate_amount = 0
    #                 rebate_ach = 0
    #                 for reb_line in rebate_line:
    #                     if till_date > reb_line.achive_amt:
    #                         rebate_per = reb_line.achive_per
    #                         rebate_amount = reb_line.rebate_amount
    #                         rebate_ach = reb_line.achive_amt
    #                         break;
    #                 total = till_date + open
    #
    #                 acheive = (total / rebate_ach if rebate_ach > 0 else 0) * 100
    #                 view_id = self.env['supplier.rebate'].create(
    #                     {'partner_id': sup.id, 'target': target, 'till_date_billing': till_date, 'balance': balance,
    #                      'open_orders': open, 'rebate_per': rebate_per, 'rebate_amount': rebate_amount,
    #                      'achievement': acheive})
    #                 view_list.append(view_id.id)
    #     return {
    #         'name': _('Supplier Performance Report'),
    #         'view_type': 'form',
    #         'view_mode': 'tree,pivot',
    #         'pivot_view_id': [self.env.ref('sales_reports.view_rebate_pivot').id],
    #         # 'view_id': self.env.ref('sales_reports.view_rebate_tree').id,
    #         'res_model': 'supplier.rebate',
    #         'type': 'ir.actions.act_window',
    #         'target': 'main'
    #     }
