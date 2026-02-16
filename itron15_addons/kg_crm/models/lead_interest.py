from odoo import fields, models


class LeadInterest(models.Model):
    _name = "lead.interest"
    _description = "Lead Interest"

    name = fields.Char('Name',required=True)
