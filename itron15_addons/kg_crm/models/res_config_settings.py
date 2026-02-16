from ast import literal_eval

from odoo import models,fields,api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    per_weak_cost = fields.Float(string="Per Weak Cost")

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('kg_crm.per_weak_cost', self.per_weak_cost)
        return res

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()

        with_user = self.env['ir.config_parameter'].sudo()
        per_weak_cost = with_user.get_param('kg_crm.per_weak_cost')
        res.update(per_weak_cost=per_weak_cost)
        return res
