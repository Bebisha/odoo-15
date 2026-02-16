from datetime import datetime, timedelta,date
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class KGBatchScreening(models.TransientModel):
    _name = 'batch.screening'
    _description = 'Batch Screening Report Wizard'

    date_start = fields.Date(string="Start date")
    date_end = fields.Date(string="End date",default=fields.Date.to_string(date.today()))
    partner_id = fields.Many2one('res.partner', 'Customer')
    contact_person = fields.Char('Contact Person')
    # address = fields.Text('Address')
    street = fields.Char()
    street2 = fields.Char()
    city = fields.Char()
    country_code = fields.Char()
    state_id = fields.Many2one('res.country.state', 'State')
    country_id = fields.Many2one('res.country', 'Country')
    email = fields.Char('Email')
    phone = fields.Char('Phone')
    bank_details = fields.Text('Bank Details')

    def action_view_tree(self):
        if self.date_start and self.date_end:
            domain_list = []
            seen_partners = set()
            sale_order = self.env['sale.order'].search(
                [('date_order', '<=', self.date_end), ('date_order', '>=', self.date_start),
                 ('state', 'in' ,['sale', 'approved'])])

            for order in sale_order:
                if order.partner_id.id not in seen_partners:
                    record = self.env['batch.screening'].create({
                        'partner_id': order.partner_id.id,
                        'contact_person': ', '.join(child.name for child in order.partner_id.child_ids if child.name),
                        'street':order.partner_id.street,
                        'street2':order.partner_id.street2,
                        'city':order.partner_id.city,
                        'state_id':order.partner_id.state_id.id,
                        'country_id':order.partner_id.country_id.id,
                        'country_code':order.partner_id.country_code,
                        # 'address': ', '.join(filter(None, [
                        #     order.partner_id.street,
                        #     order.partner_id.street2,
                        #     order.partner_id.city,
                        #     order.partner_id.state_id.name if order.partner_id.state_id else '',
                        #     order.partner_id.country_id.name if order.partner_id.country_id else '',
                        #     order.partner_id.zip,
                        # ])),
                        'email': order.partner_id.email,
                        'phone': order.partner_id.phone,
                        'bank_details': ', '.join([
                            f"{bank.acc_number or ''} (Bank: {bank.bank_id.name if bank.bank_id else ''}, IBAN: {bank.iban or ''})"
                            for bank in order.partner_id.bank_ids if bank.acc_number
                        ]),
                    })
                    seen_partners.add(order.partner_id.id)
                    domain_list.append(record.id)

            view_id = self.env.ref('sales_reports.batch_screening_tree_view_id').id
            return {
                'name': _('Batch Screening'),
                'view_mode': 'tree',
                'res_model': 'batch.screening',
                'domain': [('id', 'in', domain_list)],
                'view_id': view_id,
                'type': 'ir.actions.act_window',
                'target': 'main'
            }

