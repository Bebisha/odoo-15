from odoo import models, fields, api


class HrHoliday(models.Model):
    _inherit = "hr.leave"

    attach_ids = fields.Many2many(
        'ir.attachment', string="Attach File")

    timezone = fields.Char('Timezone')
    utc_time = fields.Char('UTC Time')

    @api.depends('leave_type_support_document', 'attachment_ids')
    def _compute_supported_attachment_ids(self):
        for holiday in self:
            holiday.supported_attachment_ids = holiday.attachment_ids + holiday.attach_ids
            holiday.supported_attachment_ids_count = len(holiday.attachment_ids.ids) + len(holiday.attach_ids)

    def _inverse_supported_attachment_ids(self):
        for holiday in self:
            holiday.attachment_ids = holiday.supported_attachment_ids

