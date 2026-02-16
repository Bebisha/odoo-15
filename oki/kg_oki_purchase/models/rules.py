from odoo import models, fields, api, _
from ast import literal_eval


class RulesInstruction(models.Model):
    _name = 'rules.instruction'
    _description = "Rules and Instructions"

    name = fields.Char(string="Name", default="Instructions")
    rules = fields.Html(String="Rules and Instructions")


class PurchaseOrderConfiguring(models.TransientModel):
    _inherit = 'res.config.settings'

    po_manager_ids = fields.Many2many('res.users', 'po_manager_rels', string='Purchase Manager')
    sale_manager_ids = fields.Many2many('res.users', 'sale_manager_rels', string='Sales Manager')
    gm_ids = fields.Many2many('res.users', 'general_manager_rels', string="GM")

    # po_manager_id= fields.Many2many('res.partner', string='Partner')

    def set_values(self):
        res = super(PurchaseOrderConfiguring, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('kg_oki_purchase.po_manager_ids', self.po_manager_ids.ids)
        self.env['ir.config_parameter'].sudo().set_param('kg_oki_purchase.sale_manager_ids', self.sale_manager_ids.ids)
        self.env['ir.config_parameter'].sudo().set_param('kg_oki_purchase.gm_ids', self.gm_ids.ids)
        return res

    # def get_values(self):
    #     res = super(PurchaseOrderConfiguring, self).get_values()
    #     with_user = self.env['ir.config_parameter'].sudo()
    #     res.update(
    #     with_user.get_param('kg_oki_purchase.po_manager_ids') or False)
    #     res.update(with_user.get_param('kg_oki_purchase.sale_manager_ids') or False,)
    #     res.update(with_user.get_param('kg_oki_purchase.gm_ids') or False)
    #     return res

    def get_values(self):
        sup = super(PurchaseOrderConfiguring, self).get_values()
        with_user = self.env['ir.config_parameter'].sudo()
        po_partner = with_user.get_param('kg_oki_purchase.po_manager_ids')
        print(po_partner)
        sale_partner = with_user.get_param('kg_oki_purchase.sale_manager_ids')
        gm_partner = with_user.get_param('kg_oki_purchase.gm_ids')
        sup.update(po_manager_ids=[(6, 0, literal_eval(po_partner))] if po_partner else [],
                   sale_manager_ids=[(6, 0, literal_eval(sale_partner))] if sale_partner else [],
                   gm_ids=[(6, 0, literal_eval(gm_partner))]if gm_partner else [] )
        return sup
