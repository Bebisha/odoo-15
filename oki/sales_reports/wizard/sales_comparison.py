from datetime import datetime, timedelta ,date
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_repr
import xlsxwriter
from io import BytesIO
import calendar

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class InventoryWizard(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'sales.comparison'
    _inherit = "account.common.report"
    _description = 'Report Wizard'

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    date_from = fields.Date()
    date_end = fields.Date(default=fields.Date.to_string(date.today()))
    is_compare = fields.Boolean(default=False, help="Compare with previous two years")
    is_detailed = fields.Boolean(default=False, help="Compare with day wise")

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
        report_name = 'Sales Comparison Report'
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
        cs_grp_gs = workbook.add_format({'color': 'black', 'align': 'center', 'bold': True})
        text_bold = workbook.add_format({'align': 'center', 'bold': True, 'border': 1})
        text_no_bold = workbook.add_format({'align': 'center', 'border': 1})
        sale_sheet = workbook.add_worksheet("SALES COMPARISON")
        row = 0
        col = 0

        if self.is_compare:
            if self.date_from.year != self.date_end.year:
                raise UserError('The start date and end date must be within the same year!')
            sale_sheet.write(row, 3, self.company_id.name, cs_grp_gs)
            row += 1
            m1 = calendar.month_name[self.date_from.month]
            m2 = calendar.month_name[self.date_end.month]
            sale_sheet.write(row, 3, 'SALES COMPARISON FROM: ' + str(m1) + "" + str(self.date_from.day) + " To " + str(
                m2) + "" + str(self.date_end.day), cs_grp_gs)
            c_yr = self.date_from.year
            start_1 = self.date_from.replace(year=c_yr - 1)
            end_1 = self.date_end.replace(year=c_yr - 1)
            start_2 = self.date_from.replace(year=c_yr - 2)
            end_2 = self.date_end.replace(year=c_yr - 2)
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', end_1),
                 ('move_id.invoice_date', '>=', start_1), ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price1 = 0.0
            sale_cost1 = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price1 += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost1 += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price1 -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost1 -= float(qty) * lot.landed_cost
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', self.date_end),
                 ('move_id.invoice_date', '>=', self.date_from),
                 ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price = 0.0
            sale_cost = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost -= float(qty) * lot.landed_cost
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', end_2),
                 ('move_id.invoice_date', '>=', start_2), ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price2 = 0.0
            sale_cost2 = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price2 += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost2 += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price2 -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost2 -= float(qty) * lot.landed_cost
            row += 2
            sale_sheet.write(row, 1, c_yr - 2, text_bold)
            sale_sheet.write(row, 2, c_yr - 2, text_bold)
            sale_sheet.write(row, 3, c_yr - 2, text_bold)
            sale_sheet.write(row, 4, c_yr - 2, text_bold)
            sale_sheet.write(row, 5, c_yr - 1, text_bold)
            sale_sheet.write(row, 6, c_yr - 1, text_bold)
            sale_sheet.write(row, 7, c_yr - 1, text_bold)
            sale_sheet.write(row, 8, c_yr - 1, text_bold)
            sale_sheet.write(row, 9, c_yr, text_bold)
            sale_sheet.write(row, 10, c_yr, text_bold)
            sale_sheet.write(row, 11, c_yr, text_bold)
            sale_sheet.write(row, 12, c_yr, text_bold)
            row += 1
            sale_sheet.write(row, 1, "Sales", text_bold)
            sale_sheet.write(row, 2, "Cost", text_bold)
            sale_sheet.write(row, 3, "Profit", text_bold)
            sale_sheet.write(row, 4, "Prft %", text_bold)
            sale_sheet.write(row, 5, "Sales", text_bold)
            sale_sheet.write(row, 6, "Cost", text_bold)
            sale_sheet.write(row, 7, "Profit", text_bold)
            sale_sheet.write(row, 8, "Prft %", text_bold)
            sale_sheet.write(row, 9, "Sales", text_bold)
            sale_sheet.write(row, 10, "Cost", text_bold)
            sale_sheet.write(row, 11, "Profit", text_bold)
            sale_sheet.write(row, 12, "Prft %", text_bold)
            row += 1

            sale_sheet.write(row, 1, sales_price2, text_bold)
            sale_sheet.write(row, 2, sale_cost2, text_bold)
            sale_sheet.write(row, 3, sales_price2 - sale_cost2, text_bold)
            sale_sheet.write(row, 4, ((sales_price2 - sale_cost2) / sale_cost2) * 100 if sale_cost2 != 0.0 else 0, text_bold)
            sale_sheet.write(row, 5, sales_price1, text_bold)
            sale_sheet.write(row, 6, sale_cost1, text_bold)
            sale_sheet.write(row, 7, sales_price1 - sale_cost1, text_bold)
            sale_sheet.write(row, 8, ((sales_price1 - sale_cost1) / sale_cost1) * 100 if sale_cost1 != 0.0 else 0, text_bold)
            sale_sheet.write(row, 9, sales_price, text_bold)
            sale_sheet.write(row, 10, sale_cost, text_bold)
            sale_sheet.write(row, 11, sales_price - sale_cost, text_bold)
            sale_sheet.write(row, 12, ((sales_price - sale_cost) / sale_cost) * 100 if sale_cost != 0.0 else 0,
                             text_bold)

        elif self.is_detailed:
            sale_sheet.set_column(1, 1, 15)

            if self.date_from.year != self.date_end.year:
                raise UserError('The start date and end date must be within the same year!')

            sale_sheet.merge_range(row, col, row, col + 6, self.company_id.name, cs_grp_gs)
            row += 1

            sale_sheet.merge_range(row, col, row, col + 6, 'Daily Sales: ' + str(
                datetime.strftime(self.date_from, "%d-%m-%Y")) + " To " + str(
                datetime.strftime(self.date_end, "%d-%m-%Y")), cs_grp_gs)
            row += 2

            sale_sheet.write(row, 1, "Date", text_bold)
            sale_sheet.write(row, 2, "Sales", text_bold)
            sale_sheet.write(row, 3, "Cost", text_bold)
            sale_sheet.write(row, 4, "Profit", text_bold)
            sale_sheet.write(row, 5, "Prft %", text_bold)
            row += 1

            total_sales_price = 0.0
            total_sale_cost = 0.0

            current_date = self.date_from
            while current_date <= self.date_end:
                daily_move_lines = self.env['account.move.line'].search(
                    [('move_id.company_id', '=', self.company_id.id),
                     ('exclude_from_invoice_tab', '=', False),
                     ('move_id.state', '=', 'posted'),
                     ('move_id.invoice_date', '=', current_date),
                     ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])]
                )

                daily_sales_price = 0.0
                daily_sale_cost = 0.0
                for line in daily_move_lines:
                    if line.move_id.move_type == 'out_invoice':
                        daily_sales_price += line.quantity * line.price_unit
                        res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                        for rs in res:
                            lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                            qty = rs['quantity'].replace(",", "")
                            daily_sale_cost += float(qty) * lot.landed_cost
                    elif line.move_id.move_type == 'out_refund':
                        daily_sales_price -= line.quantity * line.price_unit
                        res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                        for rs in res:
                            lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                            qty = rs['quantity'].replace(",", "")
                            daily_sale_cost -= float(qty) * lot.landed_cost

                if daily_sales_price != 0 or daily_sale_cost != 0:
                    total_sales_price += daily_sales_price
                    total_sale_cost += daily_sale_cost
                    sale_sheet.write(row, 1, current_date.strftime("%d-%m-%Y"), text_no_bold)
                    sale_sheet.write(row, 2, daily_sales_price, text_no_bold)
                    sale_sheet.write(row, 3, daily_sale_cost, text_no_bold)
                    sale_sheet.write(row, 4, daily_sales_price - daily_sale_cost, text_no_bold)
                    sale_sheet.write(row, 5, ((daily_sales_price - daily_sale_cost) / daily_sale_cost) * 100 if daily_sale_cost != 0.0 else 0,
                                     text_no_bold)

                    row += 1

                current_date += timedelta(days=1)

                if total_sales_price != 0 or total_sale_cost != 0:
                    sale_sheet.write(row, 1, 'Total', text_bold)
                    sale_sheet.write(row, 2, total_sales_price, text_bold)
                    sale_sheet.write(row, 3, total_sale_cost, text_bold)
                    sale_sheet.write(row, 4, total_sales_price - total_sale_cost, text_bold)
                    sale_sheet.write(row, 5, ((total_sales_price - total_sale_cost) / total_sale_cost) * 100 if total_sale_cost != 0.0 else 0,
                                     text_bold)


        else:
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', self.date_end),
                 ('move_id.invoice_date', '>=', self.date_from),
                 ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price = 0.0
            sale_cost = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost -= float(qty) * lot.landed_cost
            sale_sheet.write(row, 3, self.company_id.name, cs_grp_gs)
            row += 1
            sale_sheet.write(row, 3, 'SALES COMPARISON FROM: ' + str(
                datetime.strftime(self.date_from, "%d-%m-%Y")) + " To " + str(
                datetime.strftime(self.date_end, "%d-%m-%Y")), cs_grp_gs)
            row += 2
            sale_sheet.write(row, 1, "Sales", text_bold)
            sale_sheet.write(row, 2, "Cost", text_bold)
            sale_sheet.write(row, 3, "Profit", text_bold)
            sale_sheet.write(row, 4, "Prft %", text_bold)
            row += 1
            sale_sheet.write(row, 1, sales_price, text_bold)
            sale_sheet.write(row, 2, sale_cost, text_bold)
            sale_sheet.write(row, 3, sales_price - sale_cost, text_bold)
            sale_sheet.write(row, 4, ((sales_price - sale_cost) / sale_cost) * 100 if sale_cost != 0.0 else 0,
                             text_bold)

    def load_view(self):
        if self.is_compare:
            c_yr = self.date_from.year
            start_1 = self.date_from.replace(year=c_yr - 1)
            end_1 = self.date_end.replace(year=c_yr - 1)
            start_2 = self.date_from.replace(year=c_yr - 2)
            end_2 = self.date_end.replace(year=c_yr - 2)
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', end_1),
                 ('move_id.invoice_date', '>=', start_1), ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price1 = 0.0
            sale_cost1 = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price1 += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost1 += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price1 -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost1 -= float(qty) * lot.landed_cost
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', self.date_end),
                 ('move_id.invoice_date', '>=', self.date_from),
                 ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price = 0.0
            sale_cost = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost -= float(qty) * lot.landed_cost
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', end_2),
                 ('move_id.invoice_date', '>=', start_2), ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price2 = 0.0
            sale_cost2 = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price2 += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost2 += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price2 -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost2 -= float(qty) * lot.landed_cost

            compare_id = self.env['sales.comparison.view'].create({
                'sales_two_yrs_prior': sales_price2,
                'cost_two_yrs_prior': sale_cost2,
                'profit_two_yrs_prior': sales_price2 - sale_cost2,
                'profit_percentage_two_yrs_prior': ((sales_price2 - sale_cost2) / sale_cost2) * 100 if sale_cost2 != 0.0 else 0.00,

                'sales_prev': sales_price1,
                'cost_prev': sale_cost1,
                'profit_prev': sales_price1 - sale_cost1,
                'profit_percentage_prev': ((sales_price1 - sale_cost1) / sale_cost1) * 100 if sale_cost1 != 0.0 else 0.00,

                'sales_cur': sales_price,
                'cost_cur': sale_cost,
                'profit_cur': sales_price - sale_cost,
                'profit_percentage_cur': ((sales_price - sale_cost) / sale_cost) * 100 if sale_cost != 0.0 else 0.00
            })
            return {
                'type': 'ir.actions.act_window',
                'name': 'Sales Comparison',
                'domain': [('id', '=', compare_id.id)],
                'res_model': 'sales.comparison.view',
                'views': [[self.env.ref('sales_reports.sales_compare_years_view_tree').id, 'tree']],
                'target': 'main',
            }


        elif self.is_detailed:
            sale_tot = 0
            cost_tot = 0
            detailed_list = []
            current_date = self.date_from
            while current_date <= self.date_end:
                daily_sales_price = 0.0
                daily_sale_cost = 0.0

                daily_move_lines = self.env['account.move.line'].search(
                    [('move_id.company_id', '=', self.company_id.id),
                     ('exclude_from_invoice_tab', '=', False),
                     ('move_id.state', '=', 'posted'),
                     ('move_id.invoice_date', '=', current_date),
                     ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])]
                )

                for line in daily_move_lines:
                    if line.move_id.move_type == 'out_invoice':
                        daily_sales_price += line.quantity * line.price_unit
                        res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                        for rs in res:
                            lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                            qty = rs['quantity'].replace(",", "")
                            daily_sale_cost += float(qty) * lot.landed_cost
                    elif line.move_id.move_type == 'out_refund':
                        daily_sales_price -= line.quantity * line.price_unit
                        res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                        for rs in res:
                            lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                            qty = rs['quantity'].replace(",", "")
                            daily_sale_cost -= float(qty) * lot.landed_cost

                if daily_sales_price != 0 or daily_sale_cost != 0:
                    detailed_id = self.env['sales.comparison.view'].create({
                        'date': current_date,
                        'sales_price': daily_sales_price,
                        'cost': daily_sale_cost,
                        'profit': daily_sales_price - daily_sale_cost,
                        'profit_percentage': ((daily_sales_price - daily_sale_cost) / daily_sale_cost) * 100 if daily_sale_cost != 0.0 else 0
                    })
                    detailed_list.append(detailed_id.id)
                    sale_tot += daily_sales_price
                    cost_tot += daily_sale_cost

                current_date += timedelta(days=1)
            detailed_id = self.env['sales.comparison.view'].create({
                'date': False,
                'sales_price': sale_tot,
                'cost': cost_tot,
                'profit': sale_tot - cost_tot,
                'profit_percentage': ((sale_tot - cost_tot) / cost_tot) * 100 if cost_tot != 0.0 else 0,
                'is_total': True,
            })
            detailed_list.append(detailed_id.id)
            return {
                'type': 'ir.actions.act_window',
                'name': 'Daily Wise Sales Comparison',
                'domain': [('id', 'in', detailed_list)],
                'res_model': 'sales.comparison.view',
                'views': [[self.env.ref('sales_reports.sales_compare_detailed_view_tree').id, 'tree']],
                'target': 'main',
            }

        else:
            move_lines = self.env['account.move.line'].search(
                [('move_id.company_id', '=', self.company_id.id), ('exclude_from_invoice_tab', '=', False),
                 ('move_id.state', '=', 'posted'), ('move_id.invoice_date', '<=', self.date_end),
                 ('move_id.invoice_date', '>=', self.date_from),
                 ('move_id.move_type', 'in', ['out_refund', 'out_invoice'])])
            sales_price = 0.0
            sale_cost = 0.0
            for line in move_lines:
                if line.move_id.move_type == 'out_invoice':
                    sales_price += line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost += float(qty) * lot.landed_cost
                elif line.move_id.move_type == 'out_refund':
                    sales_price -= line.quantity * line.price_unit
                    res = line.move_id._get_invoiced_lot_values_by_product(line.product_id.id)
                    for rs in res:
                        lot = self.env['stock.production.lot'].browse(rs['lot_id'])
                        qty = rs['quantity'].replace(",", "")
                        sale_cost -= float(qty) * lot.landed_cost

            compare_view_id = self.env['sales.comparison.view'].create({
                'sales_price': sales_price,
                'cost': sale_cost,
                'profit': sales_price - sale_cost,
                'profit_percentage': ((sales_price - sale_cost) / sale_cost) * 100 if sale_cost != 0.0 else 0,
            })
            return {
                'type': 'ir.actions.act_window',
                'name': 'Sales Comparison',
                'domain': [('id', '=', compare_view_id.id)],
                'res_model': 'sales.comparison.view',
                'views': [[self.env.ref('sales_reports.sales_compare_view_tree').id, 'tree']],
                'target': 'main',
            }


class InventoryView(models.TransientModel):
    """Sales Statement wizard."""

    _name = 'inventory.flow.view'

    product_id = fields.Many2one("product.product")
    date_from = fields.Date()
    date_to = fields.Date(default=fields.Date.to_string(date.today()))
    ex_inventory = fields.Float(string='Expected Inventory')
    ex_inbound = fields.Float(string='Expected Inbound')
    ex_outbound = fields.Float(string='Expected Outbound')
    inventory_value = fields.Float()
