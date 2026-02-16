import time
from odoo.tools import float_is_zero
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError

from odoo.exceptions import ValidationError
import xlsxwriter
from io import BytesIO

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class CostwiseWizard(models.TransientModel):
    """Rebate wizard."""

    _name = 'rebate.statement.wizard'
    _inherit = "account.common.report"
    _description = 'Statement Wizard'

    @api.model
    def year_selection(self):
        year = 2020  # replace 2000 with your a start year
        year_list = []
        while year != 2051:  # replace 2030 with your end year
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    def get_year(self):
        return str(datetime.now().year)

    year = fields.Selection(
        year_selection,
        string="Year",
        default=get_year,
    )
    date_from = fields.Date()
    date_end = fields.Date()
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    # currency_id =fields.Many2one('res.currency',default=lambda self: self.env.company)
    # target_view = fields.Selection([('view_form','View Form'),('excel','Excel')],default='view_form')
    customer_id = fields.Many2one('res.partner')
    rebate_id = fields.Many2one('rebate.conf')
    quarter = fields.Selection([('Q1', 'Q1'), ('Q2', 'Q2'), ('Q3', 'Q3'), ('Q4', 'Q4'),('annual','Annual')])
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.onchange('customer_id')
    def partneronchange(self):
        rebate_list = []
        res = {}
        if self.customer_id:
            rebate = self.env['rebate.conf'].search([('partner_id', '=', self.customer_id.id),('state','in',['confirmed','closed'])])
            for reb in rebate:
                rebate_list.append(reb.id)
            res['domain'] = {'rebate_id': [('id', 'in', rebate_list)]}
            self.rebate_id = False
        return res

    @api.onchange('rebate_id')
    def get_year(self):
        if self.rebate_id:
            self.year = str(self.rebate_id.date_start.year)

    @api.onchange('quarter', 'year')
    def get_start_end_year(self):
        if self.quarter and self.year:
            if self.quarter == 'Q1':
                date_start = '01-01-' + str(self.year)
                date_end = '31-03-' + str(self.year)
            elif self.quarter == 'Q2':
                date_start = '01-04-' + str(self.year)
                date_end = '30-06-' + str(self.year)
            elif self.quarter == 'Q3':
                date_start = '01-07-' + str(self.year)
                date_end = '30-09-' + str(self.year)
            elif self.quarter == 'Q4':
                date_start = '01-10-' + str(self.year)
                date_end = '31-12-' + str(self.year)
            elif self.quarter == 'annual':
                date_start = '01-01-' + str(self.year)
                date_end = '31-12-' + str(self.year)
            self.date_from = datetime.strptime(date_start, '%d-%m-%Y')
            self.date_end = datetime.strptime(date_end, '%d-%m-%Y')

    def get_each_quater(self,line,target,rebate_pe,brand,qtr,label):
        if qtr == "Q1":
            self.quarter = "Q1"
            self.get_start_end_year()
        elif qtr == "Q2":
            self.quarter = "Q2"
            self.get_start_end_year()
        elif qtr == "Q3":
            self.quarter = "Q3"
            self.get_start_end_year()
        elif qtr == "Q4":
            self.quarter = "Q4"
            self.get_start_end_year()
        if qtr == "An":
            self.quarter = "annual"
            self.get_start_end_year()
        sale_line = self.env['account.move.line'].search(
            [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
             ('move_id.move_type', '=', 'out_invoice'), ('product_id.brand_id', 'in', brand),
             ('move_id.partner_id', '=', self.customer_id.id), ('quantity', '>', 0),
             ('move_id.invoice_date', '<=', self.date_end), ('move_id.invoice_date', '>=', self.date_from),
             ('move_id.company_id', '=', self.env.company.id)])
        total_sale = 0
        for sale in sale_line:

            disc = (sale.price_unit * sale.quantity) * (sale.discount / 100)
            sale_total = (sale.price_unit * sale.quantity) - disc
            cost = sale.sale_line_ids[0].purchase_price if len(sale.sale_line_ids) > 0 else 0 * sale.quantity
            margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
            if line.min_margin < margin:
                total_sale += (sale.price_unit * sale.quantity) - disc
        # invoice return
        sale_line_rtn = self.env['account.move.line'].search(
            [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
             ('move_id.move_type', '=', 'out_refund'),
             ('product_id.brand_id', 'in', brand), ('move_id.partner_id', '=', self.customer_id.id),
             ('quantity', '>', 0), ('move_id.invoice_date', '<=', self.date_end),
             ('move_id.invoice_date', '>=', self.date_from), ('move_id.company_id', '=', self.env.company.id)])
        total_sale_rtn = 0
        for sale in sale_line_rtn:
            disc = abs(sale.price_unit * sale.quantity) * (sale.discount / 100)
            sale_total = abs(sale.price_unit * sale.quantity) - disc
            cost = sale.sale_line_ids[0].purchase_price if len(sale.sale_line_ids) > 0 else 0 * sale.quantity
            margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
            if line.min_margin < margin:
                total_sale_rtn += abs(sale.price_unit * sale.quantity) - disc
        total_sale = total_sale - total_sale_rtn
        if total_sale > target:
            rebate_per = rebate_pe
        else:
            rebate_per = 0
        if qtr == 'Q1':
            return {'q1_quarter': self.quarter, 'q1_target': target,
                 'q1_sale': total_sale, 'q1_sale_per': (total_sale / target if target != 0 else 0.00),
                 'q1_rebate_per': rebate_per, 'q1_difference': (target - total_sale), 'q1_rebate': rebate_per * total_sale}
        elif qtr == 'Q2':
            return {'q2_quarter': self.quarter, 'q2_target': target,
                 'q2_sale': total_sale, 'q2_sale_per': (total_sale / target if target != 0 else 0.00),
                 'q2_rebate_per': rebate_per, 'q2_difference': (target - total_sale), 'q2_rebate': rebate_per * total_sale}
        elif qtr == 'Q3':
            return {'q3_quarter': self.quarter, 'q3_target': target,
                 'q3_sale': total_sale, 'q3_sale_per': (total_sale / target if target != 0 else 0.00),
                 'q3_rebate_per': rebate_per, 'q3_difference': (target - total_sale), 'q3_rebate': rebate_per * total_sale}
        elif qtr == 'Q4':
            return {'q4_quarter': self.quarter, 'q4_target': target,
                 'q4_sale': total_sale, 'q4_sale_per': (total_sale / target if target != 0 else 0.00),
                 'q4_rebate_per': rebate_per, 'q4_difference': (target - total_sale), 'q4_rebate': rebate_per * total_sale}
        elif qtr == 'An':
            return {'partner_id': self.customer_id.id, 'name': label, 'quarter': self.quarter, 'target': target,
             'sale': total_sale, 'sale_per': (total_sale / target if target != 0 else 0.00),
             'rebate_per': rebate_per, 'difference': (target - total_sale), 'rebate': rebate_per * total_sale}

    def get_total_view(self,type):
        rebate_list = []
        res_list = []
        rebate_rprt = self.env['rebate.report.details'].search([])
        for rbt in rebate_rprt:
            rbt.unlink()
        for line in self.rebate_id.rebate_line_ids:
            res ={}
            name_list = []
            if line.brand_selection == 'equal_to':
                for br in line.brand_id:
                    name_list.append(br.name)
                lb = ','.join(name_list)
                label = lb + '-Brand  Products'
                brand = line.brand_id.ids
            else:
                brand = self.env['product.manufacturer'].search([('id', 'not in', line.brand_id.ids)]).ids
                for br in line.brand_id:
                    name_list.append(br.name)
                lb = ','.join(name_list)
                label = 'Non ' + lb + 'Brand Products'
            # for q1
            target = line.q1_total_amt
            rebate_pe = line.q1_rebate_per
            res.update(self.get_each_quater(line,target,rebate_pe,brand,'Q1',label))
            # for q2
            target = line.q2_total_amt
            rebate_pe = line.q2_rebate_per
            res.update(self.get_each_quater(line, target, rebate_pe, brand, 'Q2',label))
            # for q3
            target = line.q3_total_amt
            rebate_pe = line.q3_rebate_per
            res.update(self.get_each_quater(line, target, rebate_pe, brand, 'Q3',label))
            # for q4
            target = line.q4_total_amt
            rebate_pe = line.q4_rebate_per
            res.update(self.get_each_quater(line, target, rebate_pe, brand, 'Q4',label))
            # for Annual
            target = line.anl_total_amt
            rebate_pe = line.anl_rebate_per
            res.update(self.get_each_quater(line, target, rebate_pe, brand, 'An',label))
            rebate_view_id = self.env['rebate.report.details'].create(res)
            rebate_list.append(rebate_view_id.id)
            res_list.append(res)
        if type=='view':
            return rebate_list
        elif type=='excel':
            return res_list

    def get_view(self):
        if self.rebate_id:
            if (str(self.rebate_id.date_start.year)) != self.year:
                raise ValidationError(("The selected rebate not matching with the year %s") % self.year)
        if self.customer_id and self.rebate_id:
            if self.quarter == 'annual':
                rebate_list = self.get_total_view('view')
                action = self.env.ref('kg_rebate_report.action_rebate_report_annual').read()[0]
                action['domain'] = [('id', 'in', rebate_list)]
                return action
            rebate_list = []
            rebate_rprt = self.env['rebate.report.details'].search([])
            print(rebate_rprt,'rebate_rprt')
            for rbt in rebate_rprt:
                rbt.unlink()
            for line in self.rebate_id.rebate_line_ids:
                name_list = []
                if line.brand_selection == 'equal_to':
                    for br in line.brand_id:
                        name_list.append(br.name)
                    lb = ','.join(name_list)
                    label = lb + '-Brand  Products'
                    brand = line.brand_id.ids
                else:
                    brand = self.env['product.manufacturer'].search([('id', 'not in', line.brand_id.ids)]).ids
                    for br in line.brand_id:
                        name_list.append(br.name)
                    lb = ','.join(name_list)
                    label = 'Non ' + lb + 'Brand Products'
                if self.quarter == 'Q1':
                    target = line.q1_total_amt
                    rebate_pe = line.q1_rebate_per
                elif self.quarter == 'Q2':
                    target = line.q2_total_amt
                    rebate_pe = line.q2_rebate_per
                elif self.quarter == 'Q3':
                    target = line.q3_total_amt
                    rebate_pe = line.q3_rebate_per
                elif self.quarter == 'Q4':
                    target = line.q4_total_amt
                    rebate_pe = line.q4_rebate_per

                sale_line = self.env['account.move.line'].search(
                    [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                     ('move_id.move_type', '=', 'out_invoice'), ('product_id.brand_id', 'in', brand),
                     ('move_id.partner_id', '=', self.customer_id.id), ('quantity', '>', 0),
                     ('move_id.invoice_date', '<=', self.date_end), ('move_id.invoice_date', '>=', self.date_from),
                     ('move_id.company_id', '=', self.env.company.id)])
                print(sale_line,'pppppppppppppp')
                total_sale = 0
                for sale in sale_line:

                    disc = (sale.price_unit * sale.quantity) * (sale.discount / 100)
                    sale_total = (sale.price_unit * sale.quantity) - disc
                    cost = sale.sale_line_ids[0].purchase_price if len(sale.sale_line_ids) > 0 else 0 * sale.quantity
                    margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                    if line.min_margin < margin:
                        total_sale += (sale.price_unit * sale.quantity) - disc
                # invoice return
                sale_line_rtn = self.env['account.move.line'].search(
                    [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                     ('move_id.move_type', '=', 'out_refund'),
                     ('product_id.brand_id', 'in', brand), ('move_id.partner_id', '=', self.customer_id.id),
                     ('quantity', '>', 0), ('move_id.invoice_date', '<=', self.date_end),
                     ('move_id.invoice_date', '>=', self.date_from), ('move_id.company_id', '=', self.env.company.id)])
                total_sale_rtn = 0
                for sale in sale_line_rtn:
                    print(sale,'returnnnnnnnnnnn')
                    disc = abs(sale.price_unit * sale.quantity) * (sale.discount / 100)
                    sale_total = abs(sale.price_unit * sale.quantity) - disc
                    cost = sale.sale_line_ids[0].purchase_price if len(sale.sale_line_ids) > 0 else 0 * sale.quantity
                    margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                    if line.min_margin < margin:
                        total_sale_rtn += abs(sale.price_unit * sale.quantity) - disc
                total_sale = total_sale - total_sale_rtn
                if total_sale > target:
                    rebate_per = rebate_pe
                else:
                    rebate_per = 0
                rebate_view_id = self.env['rebate.report.details'].create(
                    {'partner_id': self.customer_id.id, 'name': label, 'quarter': self.quarter, 'target': target,
                     'sale': total_sale, 'sale_per': (total_sale / target if target != 0 else 0.00),
                     'rebate_per': rebate_per, 'difference': (target - total_sale), 'rebate': rebate_per * total_sale})
                rebate_list.append(rebate_view_id.id)
        else:
            rebate_list = []
            rebate_rprt = self.env['rebate.report.details'].search([])
            for rbt in rebate_rprt:
                rbt.unlink()
            partner = self.env['res.partner'].search([])
            tot_rebate_list = []
            for par in partner:
                rebate = self.env['rebate.conf'].search([('partner_id', '=', par.id), ('year', '=', self.year),('state','=','confirmed')],
                                                        limit=1)
                name_list = []
                if len(rebate) > 0:
                    if self.quarter == 'annual':
                        self.rebate_id = rebate.id
                        self.customer_id = par.id
                        rebate_list = self.get_total_view('view')
                        tot_rebate_list += rebate_list
                    else:
                        for line in rebate.rebate_line_ids:
                            if line.brand_selection == 'equal_to':
                                for br in line.brand_id:
                                    name_list.append(br.name)
                                lb = ','.join(name_list)
                                label = lb + '-Brand  Products'
                                brand = line.brand_id.ids
                            else:
                                brand = self.env['product.manufacturer'].search([('id', 'not in', line.brand_id.ids)]).ids
                                for br in line.brand_id:
                                    name_list.append(br.name)
                                lb = ','.join(name_list)
                                label = 'Non ' + lb + 'Brand Products'
                            if self.quarter == 'Q1':
                                target = line.q1_total_amt
                                rebate_pe = line.q1_rebate_per
                            elif self.quarter == 'Q2':
                                target = line.q2_total_amt
                                rebate_pe = line.q2_rebate_per
                            elif self.quarter == 'Q3':
                                target = line.q3_total_amt
                                rebate_pe = line.q3_rebate_per
                            elif self.quarter == 'Q4':
                                target = line.q4_total_amt
                                rebate_pe = line.q4_rebate_per
                            sale_line = self.env['account.move.line'].search(
                                [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                                 ('move_id.move_type', '=', 'out_invoice'), ('product_id.brand_id', 'in', brand),
                                 ('move_id.partner_id', '=', par.id),
                                 ('quantity', '>', 0), ('move_id.invoice_date', '<=', self.date_end),
                                 ('move_id.invoice_date', '>=', self.date_from),
                                 ('move_id.company_id', '=', self.env.company.id)])
                            total_sale = 0
                            for sale in sale_line:
                                disc = (sale.price_unit * sale.quantity) * (sale.discount / 100)
                                sale_total = (sale.price_unit * sale.quantity) - disc
                                cost = sale.sale_line_ids[0].purchase_price if len(
                                    sale.sale_line_ids) > 0 else 0 * sale.quantity
                                margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                                if line.min_margin < margin:
                                    total_sale += (sale.price_unit * sale.quantity) - disc
                            # invoice return
                            sale_line_rtn = self.env['account.move.line'].search(
                                [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                                 ('move_id.move_type', '=', 'out_refund'),
                                 ('product_id.brand_id', 'in', brand), ('move_id.partner_id', '=', self.customer_id.id),
                                 ('quantity', '>', 0), ('move_id.invoice_date', '<=', self.date_end),
                                 ('move_id.invoice_date', '>=', self.date_from),
                                 ('move_id.company_id', '=', self.env.company.id)])
                            total_sale_rtn = 0
                            for sale in sale_line_rtn:
                                disc = abs(sale.price_unit * sale.quantity) * (sale.discount / 100)
                                sale_total = abs(sale.price_unit * sale.quantity) - disc
                                cost = sale.sale_line_ids[0].purchase_price if len(
                                    sale.sale_line_ids) > 0 else 0 * sale.quantity
                                margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                                if line.min_margin < margin:
                                    total_sale_rtn += abs(sale.price_unit * sale.quantity) - disc
                            total_sale = total_sale - total_sale_rtn
                            if total_sale > target:
                                rebate_per = rebate_pe
                            else:
                                rebate_per = 0
                            rebate_view_id = self.env['rebate.report.details'].create(
                                {'partner_id': par.id, 'name': label, 'quarter': self.quarter,
                                 'target': target, 'sale': total_sale,
                                 'sale_per': (total_sale / target if target != 0 else 0.00),
                                 'rebate_per': rebate_per, 'difference': (target - total_sale),
                                 'rebate': rebate_per * total_sale})
                            rebate_list.append(rebate_view_id.id)
            if self.quarter == 'annual':
                action = self.env.ref('kg_rebate_report.action_rebate_report_annual').read()[0]
                action['domain'] = [('id', 'in', tot_rebate_list)]
                return action
        action = self.env.ref('kg_rebate_report.action_rebate_report').read()[0]
        action['domain'] = [('id', 'in', rebate_list)]
        return action

    def print_xlsx(self):
        if self.rebate_id:
            if (str(self.rebate_id.date_start.year)) != self.year:
                raise ValidationError(("The selected rebate not matching with the year %s") % self.year)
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
        report_name = 'Rebate'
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
        border_text_left = workbook.add_format({'border': 1, 'bg_color': '#afcaf3', 'align': 'left'})
        text_bold = workbook.add_format({'border': 1, 'bg_color': '#b5c910', 'align': 'left', 'bold': True})

        if self.customer_id and self.rebate_id:
            rebate_sheet = workbook.add_worksheet("REBATE")
            row = 0
            rebate_sheet.write(row, 8, str(self.quarter) + " REBATE PLAN AND ACHIEVEMENTS", text_bold)
            rebate_sheet.write(row, 9, '', text_bold)
            rebate_sheet.write(row, 10, '', text_bold)
            rebate_sheet.write(row, 11, '', text_bold)

            row += 1
            col = 0
            rebate_sheet.write(4, col, 'Customer Name', border_text_left)
            rebate_sheet.write(5, col, self.customer_id.name, bold)
            row = 3
            col += 1
            br_cl = 4
            for line in self.rebate_id.rebate_line_ids:
                name_list = []
                if line.brand_selection == 'equal_to':
                    for br in line.brand_id:
                        name_list.append(br.name)
                    lb = ','.join(name_list)
                    label = lb + '-Brand  Products'
                    brand = line.brand_id.ids
                else:
                    brand = self.env['product.manufacturer'].search([('id', 'not in', line.brand_id.ids)]).ids
                    for br in line.brand_id:
                        name_list.append(br.name)
                    lb = ','.join(name_list)
                    label = 'Non ' + lb + 'Brand Products'
                rebate_sheet.write(row, br_cl, label, bold)
                if self.quarter == 'annual':
                    target = line.anl_total_amt
                    rebate_pe = line.anl_rebate_per
                    br_cl += 6
                    row += 1
                    rebate_sheet.write(row, col, 'Target', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Sales', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Sales%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Rebate%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Difference', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Rebate', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q1 Target', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q1 Sales', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q1 Sales%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q1 Rebate%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q1 Difference', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q1 Rebate', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q2 Target', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q2 Sales', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q2 Sales%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q2 Rebate%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q2 Difference', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q2 Rebate', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q3 Target', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q3 Sales', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q3 Sales%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q3 Rebate%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q3 Difference', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q3 Rebate', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q4 Target', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q4 Sales', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q4 Sales%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q4 Rebate%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q4 Difference', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Q4 Rebate', border_text_left)
                    row += 1
                    col -= 30
                    rebate_list_data = self.get_total_view('excel')
                    for rebate_list in rebate_list_data:
                        rebate_sheet.write(row, col, self.customer_id.name, border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('target'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col,rebate_list.get('sale'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col,rebate_list.get('sale_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col,rebate_list.get('rebate_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col,rebate_list.get('difference'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col,rebate_list.get('rebate'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q1_target'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q1_sale'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q1_sale_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q1_rebate_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q1_difference'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q1_rebate'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q2_target'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q2_sale'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q2_sale_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q2_rebate_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q2_difference'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q2_rebate'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q3_target'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q3_sale'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q3_sale_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q3_rebate_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q3_difference'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q3_rebate'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q4_target'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q4_sale'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q4_sale_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q4_rebate_per'), border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, rebate_list.get('q4_difference'), border_text_left)
                        row += 1
                        rebate_sheet.write(row, col, rebate_list.get('q4_rebate'), border_text_left)
                        col += 1
                        col -= 30

                else:
                    br_cl += 6
                    row += 1
                    rebate_sheet.write(row, col, 'Target' + self.quarter, border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Sales' + self.quarter, border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Sales%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Rebate%', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Difference', border_text_left)
                    col += 1
                    rebate_sheet.write(row, col, 'Rebate', border_text_left)
                    col += 1
                    row += 1
                    col -= 6
                    if self.quarter == 'Q1':
                        target = line.q1_total_amt
                        rebate_pe = line.q1_rebate_per
                    elif self.quarter == 'Q2':
                        target = line.q2_total_amt
                        rebate_pe = line.q2_rebate_per
                    elif self.quarter == 'Q3':
                        target = line.q3_total_amt
                        rebate_pe = line.q3_rebate_per
                    elif self.quarter == 'Q4':
                        target = line.q4_total_amt
                        rebate_pe = line.q4_rebate_per
                    sale_line = self.env['account.move.line'].search(
                        [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                         ('move_id.move_type', '=', 'out_invoice'), ('product_id.brand_id', 'in', brand),
                         ('move_id.partner_id', '=', self.customer_id.id), ('quantity', '>', 0),
                         ('move_id.invoice_date', '<=', self.date_end), ('move_id.invoice_date', '>=', self.date_from),
                         ('move_id.company_id', '=', self.env.company.id)])
                    total_sale = 0
                    for sale in sale_line:
                        disc = (sale.price_unit * sale.quantity) * (sale.discount / 100)
                        sale_total = (sale.price_unit * sale.quantity) - disc
                        cost = sale.sale_line_ids[0].purchase_price if len(sale.sale_line_ids) > 0 else 0 * sale.quantity
                        margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                        if line.min_margin < margin:
                            total_sale += (sale.price_unit * sale.quantity) - disc
                    # invoice return
                    sale_line_rtn = self.env['account.move.line'].search(
                        [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                         ('move_id.move_type', '=', 'out_refund'),
                         ('product_id.brand_id', 'in', brand), ('move_id.partner_id', '=', self.customer_id.id),
                         ('quantity', '>', 0), ('move_id.invoice_date', '<=', self.date_end),
                         ('move_id.invoice_date', '>=', self.date_from), ('move_id.company_id', '=', self.env.company.id)])
                    total_sale_rtn = 0
                    for sale in sale_line_rtn:
                        disc = abs(sale.price_unit * sale.quantity) * (sale.discount / 100)
                        sale_total = abs(sale.price_unit * sale.quantity) - disc
                        cost = sale.sale_line_ids[0].purchase_price if len(sale.sale_line_ids) > 0 else 0 * sale.quantity
                        margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                        if line.min_margin < margin:
                            total_sale_rtn += abs(sale.price_unit * sale.quantity) - disc
                    total_sale = total_sale - total_sale_rtn
                    if total_sale > target:
                        rebate_per = rebate_pe
                    else:
                        rebate_per = 0
                    rebate_sheet.write(row, col, target, bold)
                    col += 1
                    rebate_sheet.write(row, col, total_sale, bold)
                    col += 1
                    rebate_sheet.write(row, col, total_sale / target if target != 0 else 0.00, bold)
                    col += 1
                    rebate_sheet.write(row, col, rebate_per, bold)
                    col += 1
                    rebate_sheet.write(row, col, target - total_sale, bold)
                    col += 1
                    rebate_sheet.write(row, col, rebate_per * total_sale, bold)
                    col += 2
                    row -= 2
        else:
            partner = self.env['res.partner'].search([])
            for par in partner:
                rebate = self.env['rebate.conf'].search([('partner_id', '=', par.id), ('year', '=', self.year)],
                                                        limit=1)
                if len(rebate) > 0:
                    rebate_sheet = workbook.add_worksheet("REBATE-" + par.name)
                    row = 0
                    rebate_sheet.write(row, 8, str(self.quarter) + " REBATE PLAN AND ACHIEVEMENTS", text_bold)
                    rebate_sheet.write(row, 9, '', text_bold)
                    rebate_sheet.write(row, 10, '', text_bold)
                    rebate_sheet.write(row, 11, '', text_bold)

                    row += 1
                    col = 0
                    rebate_sheet.write(4, col, 'Customer Name', border_text_left)
                    rebate_sheet.write(5, col, par.name, bold)
                    row = 3
                    col += 1
                    br_cl = 4
                    name_list = []
                    for line in rebate.rebate_line_ids:
                        if line.brand_selection == 'equal_to':
                            for br in line.brand_id:
                                name_list.append(br.name)
                            lb = ','.join(name_list)
                            label = lb + '-Brand  Products'
                            brand = line.brand_id.ids
                        else:
                            brand = self.env['product.manufacturer'].search([('id', 'not in', line.brand_id.ids)]).ids
                            for br in line.brand_id:
                                name_list.append(br.name)
                            lb = ','.join(name_list)
                            label = 'Non ' + lb + 'Brand Products'
                        rebate_sheet.write(row, br_cl, label, bold)
                        br_cl += 6
                        row += 1
                        rebate_sheet.write(row, col, 'Target' + self.quarter, border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, 'Sales' + self.quarter, border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, 'Sales%', border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, 'Rebate%', border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, 'Difference', border_text_left)
                        col += 1
                        rebate_sheet.write(row, col, 'Rebate', border_text_left)
                        col += 1
                        row += 1
                        col -= 6
                        if self.quarter == 'Q1':
                            target = line.q1_total_amt
                            rebate_pe = line.q1_rebate_per
                        elif self.quarter == 'Q2':
                            target = line.q2_total_amt
                            rebate_pe = line.q2_rebate_per
                        elif self.quarter == 'Q3':
                            target = line.q3_total_amt
                            rebate_pe = line.q3_rebate_per
                        elif self.quarter == 'Q4':
                            target = line.q4_total_amt
                            rebate_pe = line.q4_rebate_per
                        sale_line = self.env['account.move.line'].search(
                            [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                             ('move_id.move_type', '=', 'out_invoice'), ('product_id.brand_id', 'in', brand),
                             ('move_id.partner_id', '=', par.id),
                             ('quantity', '>', 0), ('move_id.invoice_date', '<=', self.date_end),
                             ('move_id.invoice_date', '>=', self.date_from),
                             ('move_id.company_id', '=', self.env.company.id)])
                        total_sale = 0
                        for sale in sale_line:
                            disc = (sale.price_unit * sale.quantity) * (sale.discount / 100)
                            sale_total = (sale.price_unit * sale.quantity) - disc
                            cost = sale.sale_line_ids[0].purchase_price if len(
                                sale.sale_line_ids) > 0 else 0 * sale.quantity
                            margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                            if line.min_margin < margin:
                                total_sale += (sale.price_unit * sale.quantity) - disc
                        # invoice return
                        sale_line_rtn = self.env['account.move.line'].search(
                            [('exclude_from_invoice_tab', '=', False), ('move_id.state', '=', 'posted'),
                             ('move_id.move_type', '=', 'out_refund'),
                             ('product_id.brand_id', 'in', brand), ('move_id.partner_id', '=', self.customer_id.id),
                             ('quantity', '>', 0), ('move_id.invoice_date', '<=', self.date_end),
                             ('move_id.invoice_date', '>=', self.date_from),
                             ('move_id.company_id', '=', self.env.company.id)])
                        total_sale_rtn = 0
                        for sale in sale_line_rtn:
                            disc = abs(sale.price_unit * sale.quantity) * (sale.discount / 100)
                            sale_total = abs(sale.price_unit * sale.quantity) - disc
                            cost = sale.sale_line_ids[0].purchase_price if len(
                                sale.sale_line_ids) > 0 else 0 * sale.quantity
                            margin = ((sale_total - cost) / sale_total if sale_total != 0 else 0.00) * 100
                            if line.min_margin < margin:
                                total_sale_rtn += abs(sale.price_unit * sale.quantity) - disc
                        total_sale = total_sale - total_sale_rtn
                        if total_sale > target:
                            rebate_per = rebate_pe
                        else:
                            rebate_per = 0
                        rebate_sheet.write(row, col, target, bold)
                        col += 1
                        rebate_sheet.write(row, col, total_sale, bold)
                        col += 1
                        rebate_sheet.write(row, col, total_sale / target if target != 0 else 0.00, bold)
                        col += 1
                        rebate_sheet.write(row, col, rebate_per, bold)
                        col += 1
                        rebate_sheet.write(row, col, target - total_sale, bold)
                        col += 1
                        rebate_sheet.write(row, col, rebate_per * total_sale, bold)
                        col += 2
                        row -= 2

    def _print_report(self, data):
        res = {}
        data = {
            'model': 'customer.vendor.statement.wizard',
            'form': self.read()[0]
        }
        print(data)
        return self.env.ref('kg_rebate_report.action_print_rebate_report').with_context(
            landscape=False).report_action(self, data=data)

class CostwiseWizardPo(models.TransientModel):
    """Rebate wizard."""

    _name = 'po.rebate.statement.wizard'

    vendor_id = fields.Many2one('res.partner')
    rebate_id = fields.Many2one('supplier.rebate.conf')

    @api.onchange('vendor_id')
    def vendoronchange(self):
        rebate_list = []
        res = {}
        if self.vendor_id:
            rebate = self.env['supplier.rebate.conf'].search([('partner_id', '=', self.vendor_id.id),('state','in',['confirmed','closed'])])
            for reb in rebate:
                rebate_list.append(reb.id)
            res['domain'] = {'rebate_id': [('id', 'in', rebate_list)]}
            self.rebate_id = False
        print("res------>",res)
        return res

    def get_billing(self,start_date,end_date):
        moves = self.env['account.move'].search([
            ('move_type', '=', 'in_invoice'),
            ('state', '=', 'posted'),
            ('partner_id', '=', self.vendor_id.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])
        rt_moves = self.env['account.move'].search([
            ('move_type', '=', 'in_refund'),
            ('state', '=', 'posted'),
            ('partner_id', '=', self.vendor_id.id),
            ('invoice_date', '>=', start_date),
            ('invoice_date', '<=', end_date)
        ])
        return sum(moves.mapped('amount_untaxed')) - sum(rt_moves.mapped('amount_untaxed'))

    def get_open_orders(self,start_date,end_date):
        open_order = self.env['purchase.order.line'].search(
            [('partner_id', '=', self.vendor_id.id),
             ('order_id.state', 'not in', ['draft', 'cancel']),
             ('order_id.date_order', '>=', start_date), ('order_id.date_order', '<=', end_date)] )
        open_po = open_order.filtered(lambda x: x.product_qty != x.qty_received and x.ignored_remaining == False)
        open_orders = 0
        for po in open_po:
            open_orders += (po.product_qty - po.qty_received) * po.currency_id._convert(po.price_unit, self.env.company.currency_id,
                                                                                        self.env.company,
                                                                                        fields.Date.today())
        return open_orders

    def get_view(self):
        # rebate = self.env['supplier.rebate.conf'].search([('partner_id','=',self.vendor_id.id),('state','=','confirmed')],limit=1)
        rebate = self.rebate_id
        if rebate:
            rebate_ids = []
            # entry for target
            rebate_entry = self.env['supplier.rebate'].create({'name':"TARGET",'q1':rebate.q1_target,'q2':rebate.q2_target,
                    'q3':rebate.q3_target,'q4':rebate.q4_target,'total':rebate.target,'rebate_100':rebate.achive_amt,'rebate_120':rebate.achive_amt_120,'rebate_130':rebate.achive_amt_130})
            rebate_ids.append(rebate_entry.id)
            # Till date billing
            q1 = self.get_billing(datetime.strptime('01-01-' + str(rebate.year), '%d-%m-%Y'),
                             datetime.strptime('31-03-' + str(rebate.year), '%d-%m-%Y'))
            q2 = self.get_billing(datetime.strptime('01-04-' + str(rebate.year), '%d-%m-%Y'),datetime.strptime('30-06-' + str(rebate.year), '%d-%m-%Y'))
            q3 = self.get_billing(datetime.strptime('01-07-' + str(rebate.year), '%d-%m-%Y'),datetime.strptime('30-09-' + str(rebate.year), '%d-%m-%Y'))
            q4 = self.get_billing(datetime.strptime('01-10-' + str(rebate.year), '%d-%m-%Y'),datetime.strptime('31-12-' + str(rebate.year), '%d-%m-%Y'))
            rebate_entry =  self.env['supplier.rebate'].create({'name': "TILL DATE BILLING", 'q1': q1, 'q2': q2,
                                                'q3': q3, 'q4': q4, 'total': q1+q2+q3+q4})
            rebate_ids.append(rebate_entry.id)
            # balance entry
            rebate_entry = self.env['supplier.rebate'].create({'name': "BALANCE", 'q1': rebate.q1_target -q1, 'q2':rebate.q2_target- q2,
                                                               'q3': rebate.q3_target-q3, 'q4': rebate.q4_target - q4, 'total':rebate.target - (q1 + q2 + q3 + q4)})
            rebate_ids.append(rebate_entry.id)
            view_id = self.env.ref('kg_rebate_report.view_rebate_tree_po').id
            # open_orders
            q1_open = self.get_open_orders(datetime.strptime('01-01-' + str(rebate.year), '%d-%m-%Y'),
                                  datetime.strptime('31-03-' + str(rebate.year), '%d-%m-%Y'))
            q2_open = self.get_open_orders(datetime.strptime('01-04-' + str(rebate.year), '%d-%m-%Y'),
                                  datetime.strptime('30-06-' + str(rebate.year), '%d-%m-%Y'))
            q3_open = self.get_open_orders(datetime.strptime('01-07-' + str(rebate.year), '%d-%m-%Y'),
                                  datetime.strptime('30-09-' + str(rebate.year), '%d-%m-%Y'))
            q4_open = self.get_open_orders(datetime.strptime('01-10-' + str(rebate.year), '%d-%m-%Y'),
                                  datetime.strptime('31-12-' + str(rebate.year), '%d-%m-%Y'))
            rebate_entry = self.env['supplier.rebate'].create({'reb_per_1':str(self.rebate_id.achive_per_120),'reb_per_2':str(self.rebate_id.achive_per_130),'name': "OPEN ORDERS", 'q1': q1_open, 'q2': q2_open,
                                                               'q3': q3_open, 'q4': q4_open, 'total': q1_open + q2_open + q3_open + q4_open})
            rebate_ids.append(rebate_entry.id)
            total = (q1+q2+q3+q4)+(q1_open + q2_open + q3_open + q4_open)
            rebate_entry = self.env['supplier.rebate'].create({'reb_per_1':str(self.rebate_id.achive_per_120),'reb_per_2':str(self.rebate_id.achive_per_130),'name': "ACHIEVEMENT(TDBILLING + OPENORDERS)", 'q1': q1+q1_open, 'q2': q2+q2_open,
                                                               'q3': q3+q3_open, 'q4': q4+q4_open,
                                                               'total':total, 'rebate_100':total,'rebate_120':total,'rebate_130':total})
            rebate_ids.append(rebate_entry.id)
            rebate_entry = self.env['supplier.rebate'].create(
                {'reb_per_1':str(self.rebate_id.achive_per_120),'reb_per_2':str(self.rebate_id.achive_per_130),'name': "% OF ACHIEVEMENT", 'q1': (q1/rebate.q1_target)*100 if rebate.q1_target else 0, 'q2':  (q2/rebate.q2_target)*100  if rebate.q2_target else 0,
                 'q3':  (q3/rebate.q3_target)*100  if rebate.q3_target else 0, 'q4': (q4/rebate.q4_target)*100  if rebate.q4_target else 0,
                 'total': total, 'rebate_100': (total/rebate.achive_amt)*100 if rebate.achive_amt else 0, 'rebate_120': (total/rebate.achive_amt_120)*100 if rebate.achive_amt_120 else 0, 'rebate_130': (total/rebate.achive_amt_130)*100 if rebate.achive_amt_130 else 0})
            rebate_ids.append(rebate_entry.id)

            return {
                'name': _('Vendor Rebate'),
                'view_mode': 'tree',
                'res_model': 'supplier.rebate',
                'domain': [('id', 'in', rebate_ids)],
                'view_id': view_id,
                'type': 'ir.actions.act_window',
                'target': 'main'
            }

            print('jjjjjjjjjjj')