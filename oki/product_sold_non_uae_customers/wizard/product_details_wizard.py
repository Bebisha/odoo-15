# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from base64 import encodebytes
from datetime import date, datetime, timedelta
from io import BytesIO

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter
from odoo.exceptions import ValidationError


class ProductDetailsWizard(models.TransientModel):
    """ To Show Product Sold To Non UAE Customers """
    _name = 'product.details'
    _description = 'product.details'

    date_from = fields.Date(string='Date From', required=True)
    date_to = fields.Date(string='Date To', required=True,default=fields.Date.to_string(date.today()))
    part_no = fields.Char(string='Part NO')
    description = fields.Char(string="Description")
    qty = fields.Float(string='Quantity')
    cost_amt = fields.Float(string='Cost Amount')
    sale_amt = fields.Float(string='Sales Amount')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)

    @api.constrains('date_from', 'date_to')
    def validation_error(self):
        """ set validation error for date"""
        if (self.date_from and self.date_to) and self.date_from > self.date_to:
            raise ValidationError('Sorry, End Date Must be greater Than Start Date...')

    def action_print_xls(self):
        """ button action to print xlsx report of non UAE customers"""
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)
        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'None UAE Customers Sales'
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

    def generate_xlsx_report(self, workbook, data, objs=None):
        """ get non UAE Customers data to print xlsx report """
        uae_id = self.env.ref('base.ae').id
        query = ("""
                   WITH Sales_data AS (
                            SELECT
                                account_move.id AS id,
                                account_move.name AS invoice,
                                product_product.default_code AS part_no,
                                product_template.name AS description,
                                account_move_line.quantity,
                                SUM(account_move_line.price_subtotal) OVER (PARTITION BY product_template.name) AS sale_cost,
                                account_move.invoice_date AS date,
                                account_move.move_type
                            FROM
                                account_move_line
                            INNER JOIN
                                product_product ON account_move_line.product_id = product_product.id
                            INNER JOIN
                                product_template ON product_product.product_tmpl_id = product_template.id
                            INNER JOIN
                                account_move ON account_move_line.move_id = account_move.id
                            INNER JOIN
                                res_partner ON account_move.partner_id = res_partner.id
                            WHERE
                                account_move.state = 'posted'
                                AND account_move.move_type IN ('out_invoice', 'out_refund')
                                AND account_move.company_id = %s
                                AND account_move_line.exclude_from_invoice_tab = False
                                AND (res_partner.country_id IS NULL OR res_partner.country_id != %s)
                                AND product_template.name IS NOT NULL 
                                """ +
                                 (f"AND account_move.invoice_date >= '{self.date_from}'" if self.date_from else "") + \
                                 (f"AND account_move.invoice_date <= '{self.date_to}'" if self.date_to else "") + """
                                )
                            SELECT
                                MAX(id) AS id,
                                MAX(invoice) AS invoice,
                                MAX(part_no) AS part_no,
                                MAX(description) AS description,
                                SUM(CASE WHEN move_type = 'out_invoice' THEN quantity ELSE 0 END) - 
                                SUM(CASE WHEN move_type = 'out_refund' THEN quantity ELSE 0 END) AS net_quantity,
                                MAX(sale_cost) AS sale_cost
                            FROM
                                Sales_data
                            WHERE
                                1=1
                            GROUP BY
                                description
                            """)

        self.env.cr.execute(query, (self.company_id.id, uae_id))
        result = self.env.cr.dictfetchall()
        sheet = workbook.add_worksheet()
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '15px'})
        sub_head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '13px'})

        txt = workbook.add_format({'font_size': '10px', 'align': 'left'})
        amt = workbook.add_format({'font_size': '10px', 'align': 'right'})

        bold = workbook.add_format({'bold': True, 'font_size': '12px', 'align': 'center'})
        total = workbook.add_format({'bold': True, 'font_size': '10px', 'align': 'left'})
        amt_total = workbook.add_format({'bold': True, 'font_size': '10px', 'align': 'right'})

        sheet.set_column(0, 0, 15)
        sheet.set_column(1, 1, 50)
        sheet.set_column(2, 2, 9)
        sheet.set_column(3, 3, 10)
        sheet.set_column(4, 4, 10)
        sheet.set_row(0, 4, 15)
        sheet.set_row(0, 22)
        sheet.set_row(1, 20)
        sheet.set_row(2, 18)
        sheet.merge_range('A1:E1', self.company_id.name, head)
        sheet.merge_range('A2:E2',
                          'OKI Product wise Sales To Non UAE Countries', sub_head)
        sheet.merge_range('A3:E3', 'FROM: ' + str(self.date_from) + ' - ' + ' To: ' + str(
            self.date_to), bold)
        sheet.write('A4', 'Part No', bold)
        sheet.write('B4', 'Description', bold)
        sheet.write('C4', 'Quantity', bold)
        sheet.write('D4', 'Cost Amt.', bold)
        sheet.write('E4', 'Sales Amt.', bold)
        row = 4
        total_qty = []
        total_cost = []
        total_sale_cost = []
        for rec in result:
            account_move = self.env['account.move'].browse(rec['id'])
            if account_move.picking_id:
                for line in account_move.picking_id.move_line_ids_without_package:
                    if line.lot_id.rate:
                        cost = rec['net_quantity'] * line.lot_id.rate
                    else:
                        cost = 0
            else:
                cost = 0

            total_qty.append(rec['net_quantity'])
            total_cost.append(cost)
            total_sale_cost.append(rec['sale_cost'])
            sheet.write('A' + str(row + 1), rec['part_no'], txt)
            sheet.write('B' + str(row + 1), rec['description'], txt)
            sheet.write('C' + str(row + 1), rec['net_quantity'], amt)
            sheet.write('D' + str(row + 1), cost, amt)
            sheet.write('E' + str(row + 1), rec['sale_cost'], amt)
            row += 1
        sheet.write('B' + str(row + 2), 'Total', total)
        sheet.write('C' + str(row + 2), sum(total_qty), amt_total)
        sheet.write('D' + str(row + 2), sum(total_cost), amt_total)
        sheet.write('E' + str(row + 2), sum(total_sale_cost), amt_total)
        workbook.close()

    def action_view_report(self):
        uae_id = self.env.ref('base.ae').id
        query = ("""
                   WITH Sales_data AS (
                            SELECT
                                account_move.id AS id,
                                account_move.name AS invoice,
                                product_product.default_code AS part_no,
                                product_template.name AS description,
                                account_move_line.quantity,
                                SUM(account_move_line.price_subtotal) OVER (PARTITION BY product_template.name) AS sale_cost,
                                account_move.invoice_date AS date,
                                account_move.move_type
                            FROM
                                account_move_line
                            INNER JOIN
                                product_product ON account_move_line.product_id = product_product.id
                            INNER JOIN
                                product_template ON product_product.product_tmpl_id = product_template.id
                            INNER JOIN
                                account_move ON account_move_line.move_id = account_move.id
                            INNER JOIN
                                res_partner ON account_move.partner_id = res_partner.id
                            WHERE
                                account_move.state = 'posted'
                                AND account_move.move_type IN ('out_invoice', 'out_refund')
                                AND account_move.company_id = %s
                                AND account_move_line.exclude_from_invoice_tab = False
                                AND (res_partner.country_id IS NULL OR res_partner.country_id != %s)
                                AND product_template.name IS NOT NULL 
                                """ +
                 (f"AND account_move.invoice_date >= '{self.date_from}'" if self.date_from else "") + \
                 (f"AND account_move.invoice_date <= '{self.date_to}'" if self.date_to else "") + """
                                )
                            SELECT
                                MAX(id) AS id,
                                MAX(invoice) AS invoice,
                                MAX(part_no) AS part_no,
                                MAX(description) AS description,
                                SUM(CASE WHEN move_type = 'out_invoice' THEN quantity ELSE 0 END) - 
                                SUM(CASE WHEN move_type = 'out_refund' THEN quantity ELSE 0 END) AS net_quantity,
                                MAX(sale_cost) AS sale_cost
                            FROM
                                Sales_data
                            WHERE
                                1=1
                            GROUP BY
                                description
                            """)

        self.env.cr.execute(query, (self.company_id.id, uae_id))
        result = self.env.cr.dictfetchall()
        domain_list = []
        for rec in result:
            account_move = self.env['account.move'].browse(rec['id'])
            if account_move.picking_id:
                for line in account_move.picking_id.move_line_ids_without_package:
                    if line.lot_id.rate:
                        cost = rec['net_quantity'] * line.lot_id.rate
                    else:
                        cost = 0
            else:
                cost = 0
            record = self.env['product.details'].create({
                'part_no': rec['part_no'],
                'description': rec['description'],
                'date_from': self.date_from,
                'date_to': self.date_to,
                'qty': rec['net_quantity'],
                'cost_amt': cost,
                'sale_amt': rec['sale_cost'],
            })
            domain_list.append(record.id)

        return {
            'name': _('OKI Product wise Sales To Non UAE Countries'),
            'view_mode': 'tree,pivot',
            'res_model': 'product.details',
            'domain': [('id', 'in', domain_list)],
            'type': 'ir.actions.act_window',
            'target': 'main'
        }
