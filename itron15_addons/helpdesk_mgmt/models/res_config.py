from odoo import fields, models, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    teams_id = fields.Many2one("helpdesk.ticket.team", 'Teams',
                               readonly=False, related="company_id.teams_id")



class ResCompany(models.Model):
    _inherit = 'res.company'

    teams_id = fields.Many2one("helpdesk.ticket.team", 'Teams')