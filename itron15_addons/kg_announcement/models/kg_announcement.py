from datetime import date, datetime

from odoo import models, fields, api


class KgAnnouncement(models.Model):
    _name = 'kg.announcement'
    _description = "Announcement"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    user_id = fields.Many2one('res.users', default=lambda self: self.env.user)
    image_1920 = fields.Image()
    name = fields.Char("Title", required=True)
    description = fields.Text('Description')
    type_id = fields.Many2one("kg.announcement.type", required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True,
                                 default=lambda self: self.env.company)


class KgAnnouncementType(models.Model):
    _name = 'kg.announcement.type'
    _description = 'Event Type'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char("Type")
    icon = fields.Image()
