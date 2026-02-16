
from odoo import models, fields, api

class AccountReportInh(models.Model):
    _inherit = "account.report"

    main_filter_hierarchy = fields.Selection(
        string="Account Main Groups",
        selection=[('by_default', "Enabled by Default"), ('optional', "Optional"), ('never', "Never")],
        compute=lambda x: x._compute_report_option_filter('main_filter_hierarchy', 'optional'), readonly=False, store=True, depends=['root_report_id', 'section_main_report_ids'],
    )