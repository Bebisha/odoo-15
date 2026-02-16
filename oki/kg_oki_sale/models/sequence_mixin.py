# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.tools.misc import format_date


class SequenceMixin(models.AbstractModel):
    _inherit = 'sequence.mixin'

    @api.constrains(lambda self: (self._sequence_field, self._sequence_date_field))
    def _constrains_date_sequence(self):
        # Make it possible to bypass the constraint to allow edition of already messed up documents.
        # /!\ Do not use this to completely disable the constraint as it will make this mixin unreliable.
        constraint_date = fields.Date.to_date(self.env['ir.config_parameter'].sudo().get_param(
            'sequence.mixin.constraint_start_date',
            '1970-01-01'
        ))
        stock_picking = []
        if self.env.context.get('active_model') == 'sale.order':
            stock_picking = self.env['sale.order'].browse(
                self.env.context.get('active_id')).picking_type_id.code != 'outgoing'
        if self.env.context.get('active_model') == 'stock.picking':
            active_model = self.env.context.get('active_model')
            active_id = self.env.context.get('active_id')
            stock_picking = self.env[active_model].browse(active_id).picking_type_code != 'outgoing'
        for record in self:
            date = fields.Date.to_date(record[record._sequence_date_field])
            sequence = record[record._sequence_field]
            if sequence and date and date > constraint_date:
                format_values = record._get_sequence_format_param(sequence)[1]
                if (
                        format_values['year'] and format_values['year'] != date.year % 10 ** len(
                    str(format_values['year']))
                        or format_values['month'] and format_values[
                    'month'] != date.month and stock_picking
                ):
                    raise ValidationError(_(
                        "The %(date_field)s (%(date)s) doesn't match the sequence number of the related %(model)s (%(sequence)s)\n"
                        "You will need to clear the %(model)s's %(sequence_field)s to proceed.\n"
                        "In doing so, you might want to resequence your entries in order to maintain a continuous date-based sequence.",
                        date=format_date(self.env, date),
                        sequence=sequence,
                        date_field=record._fields[record._sequence_date_field]._description_string(self.env),
                        sequence_field=record._fields[record._sequence_field]._description_string(self.env),
                        model=self.env['ir.model']._get(record._name).display_name,
                    ))


class StockValuation(models.Model):
    _inherit = 'stock.move'

    def _prepare_account_move_vals(self, credit_account_id, debit_account_id, journal_id, qty, description, svl_id,
                                   cost):
        res = super()._prepare_account_move_vals(credit_account_id, debit_account_id, journal_id, qty, description,
                                                 svl_id, cost)
        date = self._context.get('force_period_date', fields.Date.context_today(self))
        if self.picking_id:
            res.update({
                'date': self.picking_id.date_done.date() if self.picking_id.date_done else date
            })
        return res
