from odoo import models, fields, api
import xlsxwriter
from io import BytesIO
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class ReservedQtyWizard(models.TransientModel):
    _name = 'reserved.qty.wizard'

    sale_ref = fields.Char(store=True, string='Sale Order Reference')
    customer_id = fields.Many2one('res.partner', store=True, string='Customer')
    qty = fields.Float(string='Balance Qty')
    line_id = fields.Many2one('kg.reserved.qty')
    date = fields.Date(string='Date')
    customer_po_number = fields.Char(string="Customer PO Number")
    unit_price = fields.Float(string="Unit Price")
    total = fields.Float(string="Total")
    qty_ordered = fields.Float(string="Qty Ordered")
    qty_dlvr = fields.Float(string="Qty Delivered")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)


class KGReservedQtyWizard(models.TransientModel):
    _name = 'kg.reserved.qty'

    reserved_qty = fields.One2many('reserved.qty.wizard',
                                   'line_id',
                                   string='Reserved Qty',
                                   )
    product_id = fields.Many2one('product.product', string="Product")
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
        c = self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Reserved Quantity'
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
        cs_grp_gs = workbook.add_format({'color': 'black', 'align': 'left'})
        text_bold = workbook.add_format({'align': 'center', 'bold': True})
        reorder_sheet = workbook.add_worksheet("Reserved Quantity")
        row = 0
        reorder_sheet.write(row, 2, 'Product:' + str(self.product_id.name), text_bold)
        row += 1
        reorder_sheet.set_column(row, 1, 10)
        reorder_sheet.set_column(row, 2, 15)
        reorder_sheet.set_column(row, 3, 15)
        reorder_sheet.set_column(row, 4, 20)
        reorder_sheet.set_column(row, 5, 17)
        reorder_sheet.set_column(row, 6, 17)
        reorder_sheet.set_column(row, 7, 17)
        reorder_sheet.set_column(row, 8, 17)
        reorder_sheet.set_column(row, 9, 17)
        reorder_sheet.write(row, 0, 'No', cs_grp_gs)
        reorder_sheet.write(row, 1, 'Date', cs_grp_gs)
        reorder_sheet.write(row, 2, 'Order Number', cs_grp_gs)
        reorder_sheet.write(row, 3, 'Customer PO Number', cs_grp_gs)
        reorder_sheet.write(row, 4, 'Customer', cs_grp_gs)
        reorder_sheet.write(row, 5, 'Unit Price', cs_grp_gs)
        reorder_sheet.write(row, 6, 'Qty Ordered', cs_grp_gs)
        reorder_sheet.write(row, 7, 'Qty Delivered', cs_grp_gs)
        reorder_sheet.write(row, 8, 'Balance Qty', cs_grp_gs)
        reorder_sheet.write(row, 9, 'Total', cs_grp_gs)
        row += 1
        i = 1
        for line in self.reserved_qty:
            reorder_sheet.write(row, 0, i, cs_grp_gs)
            reorder_sheet.write(row, 1, line.date, cs_grp_gs)
            reorder_sheet.write(row, 2, line.sale_ref, cs_grp_gs)
            reorder_sheet.write(row, 3, line.customer_po_number if line.customer_po_number else '', cs_grp_gs)
            reorder_sheet.write(row, 4, line.customer_id.name, cs_grp_gs)
            reorder_sheet.write(row, 5, line.unit_price, cs_grp_gs)
            reorder_sheet.write(row, 6, line.qty_ordered, cs_grp_gs)
            reorder_sheet.write(row, 7, line.qty_dlvr, cs_grp_gs)
            reorder_sheet.write(row, 8, line.qty, cs_grp_gs)
            reorder_sheet.write(row, 9, line.total, cs_grp_gs)
            i += 1
            row += 1
