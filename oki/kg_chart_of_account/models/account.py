# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.osv import expression


# class AccountGroup(models.Model):
#     _name = "main.group"
#     _description = 'Account Group'
#
#     name = fields.Char(required=True, translate=True)
#     company_id = fields.Many2one('res.company', required=True, readonly=True, default=lambda self: self.env.company)
#     sub_group_ids = fields.One2many('account.group','main_group_id')


class ChartOfGroup(models.Model):
    _inherit = 'account.group'

    @api.depends('name', 'parent_id.complete_name')
    def _compute_complete_name(self):
        for category in self:
            if category.parent_id:
                category.complete_name = '%s / %s' % (category.name, category.parent_id.complete_name)
            else:
                category.complete_name = category.name
    complete_name = fields.Char(
        'Complete Name', compute='_compute_complete_name', recursive=True,
        store=True)

    @api.depends('code_prefix_start', 'code_prefix_end')
    def _compute_display_name(self):
        for group in self:
            name = ''
            prefix = group.code_prefix_start and str(group.code_prefix_start)
            print(prefix, 'prefix')
            if prefix and group.code_prefix_end != group.code_prefix_start:
                prefix += '-' + str(group.code_prefix_end)
            # print('aaaa')
            if prefix:
                name = (prefix and (prefix + ' ') or '') + group.name
            # print(name, 'aaaaaaa')
            group.display_name = name


    parent_id = fields.Many2one('account.group', index=True, ondelete='cascade', check_company=True)

    @api.constrains('code_prefix_start', 'code_prefix_end')
    def _constraint_prefix_overlap(self):
        for rec in self:
            self.env['account.group'].flush()
            query = """
                        SELECT other.id FROM account_group this
                        JOIN account_group other
                          ON char_length(other.code_prefix_start) = char_length(this.code_prefix_start)
                         AND other.id != this.id
                         AND other.company_id = this.company_id
                         AND (
                            other.code_prefix_start <= this.code_prefix_start AND this.code_prefix_start <= other.code_prefix_end
                            OR
                            other.code_prefix_start >= this.code_prefix_start AND this.code_prefix_end >= other.code_prefix_start
                        )
                        WHERE this.parent_id != other.id and this.id IN %(ids)s
                    """
            self.env.cr.execute(query, {'ids': tuple(self.ids)})
            res = self.env.cr.fetchall()
            if res:
                raise ValidationError(_('Account Groups with the same granularity can\'t overlap'))
            if rec.parent_id:
                if rec.code_prefix_start < rec.parent_id.code_prefix_start or rec.code_prefix_end > rec.parent_id.code_prefix_end:
                    raise ValidationError(_('Code should be in between parent groups code'))


class ChartOfAccount(models.Model):
    _inherit = 'account.account'

    def name_get(self):
        return [(rec.id, "%s-%s/%s" % (rec.code,rec.name, rec.group_id.complete_name) if rec.group_id else "%s" % (rec.name)) for rec in self]


    def _compute_complete_name(self):
        for account in self:
            if account.group_id:
                account.complete_name = account.name + '/' + account.group_id.complete_name
            else:
                account.complete_name = account.name

    parent_id = fields.Many2one('account.group', index=True, ondelete='cascade', check_company=True)
    complete_name = fields.Char(
        'Complete Name', compute='_compute_complete_name', recursive=True,
        store=True)

    # comment this below  field while importing data
    # comment the view also  while importing data--> account_account_inherit
    group_id = fields.Many2one('account.group',
                               help="Account prefixes can determine account groups.")

    @api.depends('code')
    def _compute_account_group(self):
        pass

    @api.onchange('group_id')
    def onnchnge_code(self):
        start = int(self.group_id.code_prefix_start)
        end = int(self.group_id.code_prefix_end)
        child_groups = self.env['account.group'].search([('parent_id', '=', self.group_id.id)])

        child_group_ranges = []

        for child_group in child_groups:
            child_start = int(child_group.code_prefix_start)
            child_end = int(child_group.code_prefix_end)
            child_group_ranges.append((child_start, child_end))

        for rec in range(start, end + 1):
            is_within_range = False

            for child_start, child_end in child_group_ranges:
                if child_start <= rec <= child_end:
                    is_within_range = True
                    break

            if not is_within_range:
                account = self.search([('code', '=', rec)])
                if not account:
                    if rec != 0:
                        self.code = rec
                        break

        if not self.id and self.group_id and not self.code:
            raise ValidationError('There is no CODE Available for this Group')
# -----------------------------------------------------------------------------------------------UPTO THIS

    # enable this function while importing data
    # @api.depends('code')
    # def _compute_account_group(self):
    #     if self.ids:
    #         grp = self.env['account.group'].search(
    #             [('code_prefix_end', '>=', self.code), ('code_prefix_start', '<=', self.code)], order='id desc',
    #             limit=1)
    #         self.group_id = grp.id
    #     else:
    #         self.group_id = False

    @api.depends('code')
    def _compute_display_name(self):
        for account in self:
            if self._context.get('get_complete_name') and account.group_id:
                account.display_name = f"{account.name} / {account.group_id.complete_name}"
            else:
                account.display_name = f"{account.name}"

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
        if not name and self._context.get('partner_id') and self._context.get('move_type'):
            return self._order_accounts_by_frequency_for_partner(
                self.env.company.id, self._context.get('partner_id'), self._context.get('move_type'))
        domain = domain or []
        if name:
            if operator in ('=', '!='):
                print("if--------->>")
                if '/' in name:
                    name_domain = ['|', '|', ('group_id.complete_name', '=', name.split('/')[1]),
                                   ('code', '=', name.split(' ')[0]), ('name', operator, name)]
                else:
                    name_domain = ['|', ('code', '=', name.split(' ')[0]), ('name', operator, name)]

            else:
                print("elsr---------->>")
                name_domain = ['|', '|', ('group_id.complete_name', 'ilike', name,),
                               ('code', '=ilike', name.split(' ')[0] + '%'), ('name', operator, name)]
                print("name domain--->>", name_domain)

            if operator in expression.NEGATIVE_TERM_OPERATORS:
                name_domain = ['&', '!'] + name_domain[1:]
            domain = expression.AND([name_domain, domain])
        return self._search(domain, limit=limit, order=order)

# class AccountMoveLine(models.Model):
#     _inherit = 'account.move.line'
#
#     group_id = fields.Many2one("account.group")
