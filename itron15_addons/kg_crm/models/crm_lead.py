from datetime import datetime
from odoo.exceptions import UserError,ValidationError

from odoo import fields, models, api


class Lead(models.Model):
    _inherit = 'crm.lead'

    activity_1_id = fields.Many2one('kg.activity', 'Activity')
    date_1 = fields.Date('Date By')
    activity_2_id = fields.Many2one('kg.activity', 'Activity')
    date_2 = fields.Date('Date By')
    activity_3_id = fields.Many2one('kg.activity', 'Activity')
    date_3 = fields.Date('Date By')
    activity_4_id = fields.Many2one('kg.activity', 'Activity')
    date_4 = fields.Date('Date By')
    activity_5_id = fields.Many2one('kg.activity', 'Activity')
    date_5 = fields.Date('Date By')

    deal_milestone_ids = fields.One2many('kg.deal.milestone', 'lead_id')

    date_added = fields.Datetime('Date Added', default=lambda self: fields.Datetime.now())

    demo_by = fields.Date('Demo By')
    proposed_by = fields.Date('Proposed By')
    closure_by = fields.Date('Closure By')
    quarter_by = fields.Selection([('q1', 'Q1'), ('q2', 'Q2'), ('q3', 'Q3'), ('q4', 'Q4')], default='q1',
                                  string='Quarter By')
    tag_id = fields.Many2one('crm.tag', 'Status')

    @api.model
    def year_selection(self):
        year = 2010
        year_list = []
        while year != 3000:
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    year = fields.Selection(year_selection, string="Year", default=str(datetime.now().year))

    qualification_disqualification = fields.Many2many('kg.qualifications', string='Qualification/Disqualification')

    demo_who_id = fields.Many2one('res.users', string='Who?')
    proposed_who_id = fields.Many2one('res.users', string='Who?')
    closure_who_id = fields.Many2one('res.users', string='Who?')
    quarter_who_id = fields.Many2one('res.users', string='Who?')

    dm = fields.Char('Decision Maker')
    contact_dm = fields.Char('Contact')
    key_instructor = fields.Char('Key Instructor')
    key_influencer = fields.Char('Key Influencer')
    contact_key_instructor = fields.Char('Contact')
    gate_keeper = fields.Char('Gate Keeper')
    contact_gate_keeper = fields.Char('Contact')

    pain_points = fields.Text('Pain Points')
    modules = fields.Many2many('crm.modules', string='Modules')
    direct = fields.Boolean("Direct", copy=False)
    partner_ref = fields.Char("Partner/Reference", copy=False)
    next_action = fields.Char("Next Action", copy=False)
    next_action_date = fields.Date("Next Action Date")
    given_demo = fields.Boolean("Demo Given")
    sent_proposal = fields.Boolean("Sent Proposal")
    estimation_count = fields.Integer(string='Estimations', compute='_compute_estimation_count')
    kg_crm_estimation_ids = fields.One2many('kg.crm.estimation', 'lead_id', string='Estimations')
    lead_interest_id = fields.Many2one('lead.interest', 'Lead Interest', ondelete='cascade', copy=False)
    gate_keeper_id = fields.Many2one('res.partner', 'Gate Keeper')
    is_qualified = fields.Boolean('Qualified', copy=False)

    @api.depends('kg_crm_estimation_ids')
    def _compute_estimation_count(self):
        for lead in self:
            lead.estimation_count = self.env['kg.crm.estimation'].search_count([('lead_id', '=', lead.id)])

    def action_view_estimations(self):
        self.ensure_one()
        return {
            'name': ('Estimations'),
            'view_type': 'form',
            'view_mode': 'tree,form',
            'res_model': 'kg.crm.estimation',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'domain': [('lead_id', '=', self.id)],
        }

    def update_step_no(self):
        count = 0
        for rec in self.deal_milestone_ids.sorted(key=lambda r: r.id):
            count += 1
            rec.name = 'Step ' + str(count)

    def create_estimation(self):
        self.ensure_one()
        estimation = self.env['kg.crm.estimation'].create({
            'name': self.name,
            'customer_id': self.partner_id.id,
            'lead_id': self.id,
        })

        for module in self.modules:
            self.env['kg.crm.estimation.line'].create({
                'estimation_id': estimation.id,
                'item_id': module.product_id.id,
            })

        return {
            'name': 'Create Estimation',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'kg.crm.estimation',
            'res_id': estimation.id,
            'type': 'ir.actions.act_window',
            'target': 'new',
        }

    def write(self, vals):
        result = super(Lead, self).write(vals)
        if 'stage_id' in vals:
            stage = self.env['crm.stage'].browse(vals['stage_id'])
            if stage.is_qualified:
                if self.expected_revenue == 0:
                    raise UserError('Please add the budget or expected revenue !')
                elif not self.lead_interest_id:
                    raise UserError('Lead interest is missing !')
                elif not self.gate_keeper_id:
                    raise UserError('Update Gate Keeper info !')
                elif not self.source_id:
                    raise UserError('Update the Lead Source !')
                elif not self.date_deadline:
                    raise UserError('Update expected closing date !')
                self.is_qualified = True
            if stage.is_need_qualified and not self.is_qualified:
                raise ValidationError('The lead must be qualified first.')
        return result


class KgQualifications(models.Model):
    _name = 'kg.qualifications'

    name = fields.Char('Name')


class KGCRMStage(models.Model):
    _inherit = "crm.stage"

    is_qualified = fields.Boolean('Qualified', copy=False)
    is_discovery = fields.Boolean('Discovery', copy=False)
    is_need_qualified = fields.Boolean('IS Need Qualified', copy=False)
