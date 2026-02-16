import time
from odoo.tools import float_is_zero
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_repr
import xlsxwriter
from io import BytesIO

try:
	from base64 import encodebytes
except ImportError:
	from base64 import encodestring as encodebytes


class SalesWizard(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'git.report.wizard'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date(default=fields.Date.to_string(date.today()))
    report_type = fields.Selection([('summary','Summary'),('detailed','Detailed')],default='summary')
    currency_id = fields.Many2one('res.currency', string="Currency",default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id, string='Company')
    state = fields.Selection([('open','Open'),('done','Closed'),('both','Both')],default='done')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_xlsx(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            # 'output_type': self.read()[0]['output_type'][0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'GIT Listing'
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()
        filename += '%2Exlsx'

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        bold = workbook.add_format({'bold': True})
        cs_grp_gs = workbook.add_format({'border': 1, 'color': 'red', 'align': 'center'})
        text_bold = workbook.add_format({'border': 1, 'bg_color': '#ddd4f3', 'align': 'left', 'bold': True})
        git_sheet = workbook.add_worksheet("GIT LISTING")
        row = 0
        if self.state == 'open':
            state = ['open', 'boe']
        elif self.state == 'both':
            state = ['open','done']
        else:
            state = ['done']
        if self.report_type == 'summary':
            git_sheet.write(row, 5, 'GIT LISTING-Summary', cs_grp_gs)
            row += 1
            git_sheet.write(row, 0, self.company_id.name, bold)
            row += 1
            git_sheet.write(row, 1, '', bold)
            git_sheet.write(row, 2, 'Date from: ' + str(self.date_from)+"- Date To: "+str(self.date_to), bold)
            row += 1
            git_sheet.write(row, 0, 'SN', bold)
            git_sheet.write(row, 1, 'GIT Doc No', bold)
            git_sheet.write(row, 2, 'Container Title', bold)
            # git_sheet.write(row, 3, 'LCL/FCL', bold)
            git_sheet.write(row, 3, 'Eta Date', bold)
            git_sheet.write(row, 4, 'State', bold)
            git_sheet.write(row, 5, 'Value', bold)
            shipment = self.env['shipment.advice'].search(
                [('arrival_date', '<=', self.date_to), ('arrival_date', '>=', self.date_from), ('state', 'in', state)])
            i=1
            for ship in shipment:
                value = 0
                for line in ship.shipment_lines:
                    value += (line.received_packaging_qty) * line.purchase_line_id.price_unit
                if ship.state == 'open':
                    state = 'Open'
                elif ship.state == 'done':
                    state = 'Closed'
                elif ship.state == 'boe':
                    state = 'BOE'
                row += 1
                git_sheet.write(row, 0, i, bold)
                i+=1
                git_sheet.write(row, 1, ship.name, bold)
                git_sheet.write(row, 2, ship.container_load, bold)
                # git_sheet.write(row, 3, ship.container_title, bold)
                git_sheet.write(row, 3, ship.arrival_date, bold)
                git_sheet.write(row, 4, state, bold)
                git_sheet.write(row, 5, value, bold)
        else:
            git_sheet.write(row, 5, 'GIT LISTING-Detailed', cs_grp_gs)
            row += 1
            git_sheet.write(row, 0, self.company_id.name, bold)
            row += 1
            git_sheet.write(row, 1, '', bold)
            git_sheet.write(row, 2, 'Date from: ' + str(self.date_from) + "- Date To: " + str(self.date_to), bold)
            row += 1
            col = 0
            git_sheet.write(row, col, 'SN', bold)
            col+=1
            git_sheet.write(row, col, 'GIT Doc No', bold)
            col += 1
            git_sheet.write(row, col, 'Container Title', bold)
            col += 1
            git_sheet.write(row, col, 'Supplier Name', bold)
            col += 1
            git_sheet.write(row, col, 'LCL/FCL', bold)
            col += 1
            git_sheet.write(row, col, 'ETA', bold)
            col += 1
            git_sheet.write(row, col, 'Part No', bold)
            col += 1
            git_sheet.write(row, col, 'Item Name ', bold)
            col += 1
            git_sheet.write(row, col, 'Lpo no', bold)
            col += 1
            git_sheet.write(row, col, 'LPO Qty', bold)
            col += 1
            git_sheet.write(row, col, 'Price', bold)
            col += 1
            git_sheet.write(row, col, 'GIT Qty ', bold)
            col += 1
            git_sheet.write(row, col, 'GRV QtY', bold)
            col += 1
            git_sheet.write(row, col, 'Blnc Qty ', bold)
            col += 1
            shipment = self.env['shipment.advice.line'].search(
                [('shipment_id.arrival_date', '<=', self.date_to), ('shipment_id.arrival_date', '>=', self.date_from ),
                 ('shipment_id.state', 'in', state)])
            i=1
            for ship in shipment:
                row += 1
                col=1
                git_sheet.write(row, 0, i, bold)
                i += 1
                git_sheet.write(row, col, ship.shipment_id.name, bold)
                col += 1
                git_sheet.write(row, col, ship.shipment_id.container_title, bold)
                col += 1
                git_sheet.write(row, col, ship.vendor_id.name, bold)
                col += 1
                git_sheet.write(row, col, ship.shipment_id.container_load, bold)
                col += 1
                git_sheet.write(row, col, ship.arrival_date_shipment, bold)
                col += 1
                git_sheet.write(row, col, ship.product_id.default_code, bold)
                col += 1
                git_sheet.write(row, col, ship.product_id.name, bold)
                col += 1
                git_sheet.write(row, col, ship.purchase_id.name, bold)
                col += 1
                git_sheet.write(row, col, ship.open_packaging_qty, bold)
                col += 1
                git_sheet.write(row, col, (ship.received_packaging_qty)*ship.purchase_line_id.price_unit, bold)
                col += 1
                git_sheet.write(row, col, ship.shipped_packaging_qty, bold)
                col += 1
                git_sheet.write(row, col, ship.received_packaging_qty, bold)
                col += 1
                git_sheet.write(row, col, (ship.shipped_packaging_qty - ship.received_packaging_qty), bold)
                col += 1


    def _print_report(self, data):
        res = {}
        data = {
            'model': 'git.report.wizard',
            'form': self.read()[0]
        }
        return self.env.ref('git_listing.action_git_report_statement').with_context(landscape=True).report_action(self, data=data)

