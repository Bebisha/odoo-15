import time
from odoo import api, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, float_repr, image_data_uri
from datetime import datetime,date
from dateutil.relativedelta import relativedelta


class ReportAgingSalesman(models.AbstractModel):
    _name = 'report.kg_salepersonwise_aging.salesmanwise_report'
    _description = 'Aging Report'

    def _get_salemanwise_data(self,date_from,date_end,data, period_length,sales_person,company_id,is_detailed):
        periods = {}
        # start = datetime.strptime(date_from, "%Y-%m-%d")
        start = datetime.strptime(date_end, "%Y-%m-%d").date()
        for i in range(5)[::-1]:
            stop = start - relativedelta(days=period_length)
            period_name = str((5-(i+1)) * period_length + 1) + '-' + str((5-i) * period_length)
            period_stop = (start - relativedelta(days=1)).strftime('%Y-%m-%d')
            if i == 0:
                period_name = '+' + str(4 * period_length)
            periods[str(i)] = {
                'name': period_name,
                'stop': period_stop,
                'start': (i!=0 and stop.strftime('%Y-%m-%d') or False),
            }
            # start = stop
            start = stop - relativedelta(days=1)
        data.update(periods)
        # print("periods---->",periods)
        if not sales_person:
            sales_persons = self.env['res.users'].search([('share','=',False)]).ids
        else:
            sales_persons = [sales_person[0]]
        due_list = []
        if is_detailed:
            partners = self.env['res.partner'].search([])
            for sales_person in sales_persons:
                sale_person_wise_dtls = {}
                person_name = self.env['res.users'].search([('id', '=', sales_person)])
                total_person_due = 0.0
                partner_list =[]
                s_tot=[0,0,0,0,0,0]
                for partner in partners:
                    customer_wise =[]
                    customer_wise_ch = []
                    customer_wise.append(partner.name)
                    customer_tot = 0
                    for i in range(5):
                        domain = [('state', '=', 'posted'), ('move_type', '=', 'out_invoice'), ('company_id', '=', company_id),
                                  ('payment_state', 'not in', ['paid', 'in_payment']), ('invoice_user_id', '=', sales_person), ('partner_id', '=', partner.id)]
                        if periods[str(i)]['start'] and periods[str(i)]['stop']:
                            domain.append(('invoice_date_due','>=',periods[str(i)]['start']))
                            domain.append(('invoice_date_due','<=',periods[str(i)]['stop']))
                        elif periods[str(i)]['start']:
                            domain.append(('invoice_date_due', '>=', periods[str(i)]['start']))
                        else:
                            domain.append(('invoice_date_due', '<=', periods[str(i)]['stop']))
                        account_move = self.env['account.move'].search(domain)
                        due_total = sum(account_move.mapped('amount_residual_signed'))
                        customer_wise.insert(1, due_total)
                        customer_wise_ch.insert(1, due_total)
                        customer_tot += due_total
                        s_tot[i+1] = s_tot[i+1]+due_total
                    customer_wise.append(customer_tot)
                    customer_wise_ch.append(customer_tot)
                    amount_flag = 0
                    for el in customer_wise_ch:
                        if el != 0:
                            amount_flag = 1
                    if amount_flag ==1:
                        partner_list.append(customer_wise)
                print("s_tot--->>>",s_tot)
                sale_person_wise_dtls['salesperson'] = [person_name.partner_id.name,s_tot[5],s_tot[4],s_tot[3],s_tot[2],s_tot[1],s_tot[0]]
                sale_person_wise_dtls['partner_dtls'] = partner_list
                # sale_person_wise_dtls.append(total_person_due)
                due_list.append(sale_person_wise_dtls)
        else:
            for sales_person in sales_persons:
                sale_person_wise_dtls = []
                person_name = self.env['res.users'].search([('id', '=', sales_person)])
                sale_person_wise_dtls.append(person_name.partner_id.name)
                total_person_due = 0.0
                for i in range(5):
                    domain = [('state', '=', 'posted'), ('move_type', '=', 'out_invoice'), ('company_id', '=', company_id),
                              ('payment_state', 'not in', ['paid', 'in_payment']), ('invoice_user_id', '=', sales_person)]
                    if periods[str(i)]['start'] and periods[str(i)]['stop']:
                        domain.append(('invoice_date_due','>=',periods[str(i)]['start']))
                        domain.append(('invoice_date_due','<=',periods[str(i)]['stop']))
                    elif periods[str(i)]['start']:
                        domain.append(('invoice_date_due', '>=', periods[str(i)]['start']))
                    else:
                        domain.append(('invoice_date_due', '<=', periods[str(i)]['stop']))
                    account_move = self.env['account.move'].search(domain)
                    due_total = sum(account_move.mapped('amount_residual_signed'))
                    sale_person_wise_dtls.insert(1,due_total)
                    total_person_due += due_total
                sale_person_wise_dtls.append(total_person_due)
                due_list.append(sale_person_wise_dtls)

        return data,due_list


    @api.model
    def _get_report_values(self, docids, data=None):
        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))
        total = []
        model = self.env.context.get('active_model')
        company_id = data['form'].get('company_id')
        date_from = data['form'].get('date_from', time.strftime('%Y-%m-%d'))
        date_end = data['form'].get('date_end', time.strftime('%Y-%m-%d'))
        date_start = data['form'].get('date_start', time.strftime('%Y-%m-%d'))
        period_length =data['form'].get('period_length')
        sales_person = data['form'].get('sales_person')
        is_detailed = data['form'].get('is_detailed')
        docs = self.env[model].browse(self.env.context.get('active_id'))
        data1 ={}
        data1,due_list = self._get_salemanwise_data(date_from,date_end,data['form'],period_length,sales_person,company_id[0],is_detailed)

        browsed_currency_id = data['form'].get('currency_id')
        currency_id = self.env['res.currency'].browse(browsed_currency_id[0])
        browsed_company = self.env['res.company'].browse(company_id[0])
        return {
            'doc_ids': self.ids,
            'doc_model': model,
            'data1': data1,
            'due_list':due_list,
            'is_detailed':is_detailed,
            'docs': docs,
            'currency_id': currency_id,
            'company_id': browsed_company.name,
            'logo': image_data_uri(browsed_company.logo),
            'company_details': browsed_company.company_details,
            'as_on':date_end,
        }