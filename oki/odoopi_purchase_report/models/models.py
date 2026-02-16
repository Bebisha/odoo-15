# -*- coding: utf-8 -*-

from odoo import models, fields, api, _

status = [
    'draft', 'sent', 'to approve', 'purchase', 'done', 'cancel'
]


class Dashboard(models.Model):
    _name = 'dashboard.purchase'

    user_id = fields.Many2one('res.users')
    name = fields.Char(related='user_id.name')
    image_128 = fields.Binary(related='user_id.image_128')

    purchase_request_no = fields.Integer()
    purchase_request_amount = fields.Float()

    purchase_order_no = fields.Integer()
    purchase_order_amount = fields.Float()

    purchase_invoiced_no = fields.Integer()
    purchase_invoiced_amount = fields.Float()

    purchase_locked_no = fields.Integer()
    purchase_locked_amount = fields.Float()

    purchase_canceled_no = fields.Integer()
    purchase_canceled_amount = fields.Float()

    purchase_direct_no = fields.Integer()
    purchase_direct_amount = fields.Float()

    purchase_ocean_no = fields.Integer()
    purchase_ocean_amount = fields.Float()

    purchase_air_no = fields.Integer()
    purchase_air_amount = fields.Float()

    git_purchase_no = fields.Integer()
    git_purchase_amount = fields.Float()

    pending_purchase_no = fields.Integer()
    pending_purchase_amount = fields.Float()

    partner_purchase_no = fields.Integer()

    def get_purchase_no(self, state, user_id):
        data = self.env['purchase.order'].search(
            [('state', 'in', state), ('invoice_status', 'not in', ['invoiced']), ('user_id', '=', user_id)])
        return len(data)

    def get_purchase_amount(self, state, user_id):
        data = self.env['purchase.order'].search(
            [('invoice_status', 'not in', ['invoiced']), ('state', 'in', state), ('user_id', '=', user_id)])
        return sum([val.amount_total for val in data])

    def get_purchase_invoiced_no(self, state, user_id):
        data = self.env['purchase.order'].search(
            [('state', 'in', state), ('invoice_status', 'in', ['invoiced']), ('user_id', '=', user_id)])
        return len(data)

    def get_purchase_invoiced_amount(self, state, user_id):
        data = self.env['purchase.order'].search(
            [('invoice_status', 'in', ['invoiced']), ('state', 'in', state), ('user_id', '=', user_id)])
        return sum([val.amount_total for val in data])

    def get_partner_no(self, user_id):
        data = self.env['purchase.order'].search([('user_id', '=', user_id)])
        # print(len(list(dict.fromkeys([val.partner_id for val in data]))), '///////// partner')
        return len(list(dict.fromkeys([val.partner_id for val in data])))

    def get_purchase_direct_no(self,user_id):
        data = self.env['purchase.order'].search(
            [('state', '!=', 'draft'), ('user_id', '=', user_id), ('route', '=', 'direct')])
        return len(data)

    def get_purchase_direct_amount(self,user_id):
        data = self.env['purchase.order'].search(
            [('state', '!=', 'draft'), ('user_id', '=', user_id), ('route', '=', 'direct')])
        return sum([val.amount_total for val in data])

    def get_purchase_ocean_no(self,user_id):
        data = self.env['purchase.order'].search(
            [('state', '!=', 'draft'), ('user_id', '=', user_id), ('route', '=', 'ocean')])
        print("data----------->>",data)
        return len(data)

    def get_purchase_ocean_amount(self,user_id):
        data = self.env['purchase.order'].search(
            [('state', '!=', 'draft'), ('user_id', '=', user_id), ('route', '=', 'ocean')])
        return sum([val.amount_total for val in data])

    def get_purchase_air_no(self,user_id):
        data = self.env['purchase.order'].search(
            [('state', '!=', 'draft'), ('user_id', '=',user_id), ('route', '=', 'air')])
        return len(data)


    def get_purchase_air_amount(self,user_id):
        data = self.env['purchase.order'].search(
            [('state', '!=', 'draft'), ('user_id', '=', user_id), ('route', '=', 'air')])
        return sum([val.amount_total for val in data])

    def get_git_purchase_amount(self,user_id):
        git_line = self.env['shipment.advice.line'].search([('shipment_id.user_id','=',user_id)])
        purchase_ids = git_line.mapped("purchase_id")
        return sum([val.amount_total for val in purchase_ids])

    def get_git_purchase_no(self,user_id):
        git_line = self.env['shipment.advice.line'].search([('shipment_id.user_id','=',user_id)])
        purchase_ids = git_line.mapped("purchase_id")
        return len(purchase_ids)

    def get_pending_purchase_amount(self,user_id):
        git_line = self.env['shipment.advice.line'].search([('shipment_id.user_id','=',user_id)])
        purchase_ids = git_line.mapped("purchase_id")
        p_id = self.env['purchase.order'].search([('id', 'not in', purchase_ids.ids),('user_id','=',user_id)])
        return sum([val.amount_total for val in p_id])

    def get_pending_purchase_no(self,user_id):
        git_line = self.env['shipment.advice.line'].search([('shipment_id.user_id','=',user_id)])
        purchase_ids = git_line.mapped("purchase_id")
        p_id = self.env['purchase.order'].search([('id','not in',purchase_ids.ids),('user_id','=',user_id)])
        print("pid------------->>",p_id)
        print("iser__id-------->>",user_id)
        return len(p_id)

    # --------------view action --------------- #

    def partner_purchase_view(self):
        data = self.env['purchase.order'].search([('user_id', '=', self.user_id.id)])
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.partner_id.id for val in data])],
                "res_model": "res.partner",
                "name": _('Partner %s') % self.user_id.name,
            }

    def order_purchase_invoiced_view(self):
        data = self.env['purchase.order'].search(
            [('invoice_status', 'in', ['invoiced']), ('state', 'in', [status[3]]), ('user_id', '=', self.user_id.id)])
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Invoiced Purchase User (%s)') % self.user_id.name,
            }

    def git_purchase_view(self):
        git_line = self.env['shipment.advice.line'].search([('shipment_id.user_id','=',self.user_id.id)])
        purchase_ids = git_line.mapped("purchase_id")
        if purchase_ids:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', purchase_ids.ids)],
                "res_model": "purchase.order",
                "name": _('Invoiced Purchase User (%s)') % self.user_id.name,
            }

    def pending_purchase_view(self):
        git_line = self.env['shipment.advice.line'].search([('shipment_id.user_id','=',self.user_id.id)])
        purchase_ids = git_line.mapped("purchase_id")
        purchase = self.env['purchase.order'].search(
            [('id','not in',purchase_ids.ids),
             ('user_id', '=', self.user_id.id)])
        print("purchase_ids--->>",purchase)
        if purchase_ids:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'not in', purchase.ids)],
                "res_model": "purchase.order",
                "name": _('Invoiced Purchase User (%s)') % self.user_id.name,
            }

    def order_purchase_view(self):
        data = self.env['purchase.order'].search(
            [('invoice_status', 'not in', ['invoiced']), ('state', 'in', [status[3]]),
             ('user_id', '=', self.user_id.id)])
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Ordered Purchase User (%s)') % self.user_id.name,
            }

    def lock_purchase_view(self):
        data = self.env['purchase.order'].search([('state', 'in', [status[4]]), ('user_id', '=', self.user_id.id)])
        print("data---------------->>>11",data)
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Locked  Purchase User (%s)') % self.user_id.name,
            }

    def direct_purchase_view(self):
        data = self.env['purchase.order'].search([('state', '!=', 'draft'), ('user_id', '=', self.user_id.id),('route', '=', 'direct')])
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Locked  Purchase User (%s)') % self.user_id.name,
            }

    def ocean_purchase_view(self):
        data = self.env['purchase.order'].search([('state', '!=', 'draft'), ('user_id', '=', self.user_id.id),('route', '=', 'ocean')])
        print("data----------->>>",data)
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Locked  Purchase User (%s)') % self.user_id.name,
            }
    def air_purchase_view(self):
        data = self.env['purchase.order'].search([('state', '!=', 'draft'), ('user_id', '=', self.user_id.id),('route', '=', 'air')])
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Locked  Purchase User (%s)') % self.user_id.name,
            }

    def cancel_purchase_view(self):
        data = self.env['purchase.order'].search([('state', 'in', [status[5]]), ('user_id', '=', self.user_id.id)])
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Canceled  Purchase User (%s)') % self.user_id.name,
            }

    def request_purchase_view(self):
        data = self.env['purchase.order'].search(
            [('state', 'in', [status[0], status[1], status[2]]), ('user_id', '=', self.user_id.id)])
        if data:
            return {
                "type": "ir.actions.act_window",
                "view_mode": "kanban,tree,form",
                "context": {'create': False},
                "domain": [('id', 'in', [val.id for val in data])],
                "res_model": "purchase.order",
                "name": _('Requested  Purchase User (%s)') % self.user_id.name,
            }

    # --------------view action --------------- #

    def data_dashboard_purchase(self):
        print('////////////')
        users = []
        for val in self.env['purchase.order'].search([]):
            if val.user_id:
                users.append(val.user_id.id)
        users = list(dict.fromkeys(users))
        print(users)
        if users:
            for user in users:
                dashboard = self.env['dashboard.purchase'].search([('user_id', '=', user)])
                if dashboard:
                    print("if------------>>>")
                    # [
                    #     'draft', 'sent', 'to approve', 'purchase', 'done', 'cancel'
                    # ]
                    dashboard.write(
                        {
                            'purchase_request_no': self.get_purchase_no([status[0], status[1], status[2]], user),
                            'purchase_request_amount': self.get_purchase_amount([status[0], status[1], status[2]],
                                                                                user),
                            'purchase_order_no': self.get_purchase_no([status[3]], user),
                            'purchase_order_amount': self.get_purchase_amount([status[3]], user),
                            'purchase_invoiced_no': self.get_purchase_invoiced_no([status[3]], user),
                            'purchase_invoiced_amount': self.get_purchase_invoiced_amount([status[3]], user),
                            'purchase_locked_no': self.get_purchase_no([status[4]], user),
                            'purchase_locked_amount': self.get_purchase_amount([status[4]], user),
                            'purchase_canceled_no': self.get_purchase_no([status[5]], user),
                            'purchase_canceled_amount': self.get_purchase_amount([status[5]], user),
                            'purchase_direct_no':self.get_purchase_direct_no( user),
                            'purchase_direct_amount': self.get_purchase_direct_amount(user),
                            'purchase_ocean_no': self.get_purchase_ocean_no(user),
                            'purchase_ocean_amount':  self.get_purchase_ocean_amount(user),
                            'purchase_air_no':self.get_purchase_air_no(user) ,
                            'purchase_air_amount': self.get_purchase_air_amount(user) ,
                            'git_purchase_no': self.get_git_purchase_no(user),
                            'git_purchase_amount': self.get_git_purchase_amount(user),
                            'pending_purchase_no': self.get_pending_purchase_no(user),
                            'pending_purchase_amount': self.get_pending_purchase_amount(user),
                        }
                    )
                else:
                    print("else--------------->>")
                    self.env['dashboard.purchase'].create(
                        {
                            'user_id': user,
                            'purchase_request_no': self.get_purchase_no([status[0], status[1], status[2]], user),
                            'purchase_request_amount': self.get_purchase_amount([status[0], status[1], status[2]],
                                                                                user),
                            'purchase_order_no': self.get_purchase_no([status[3]], user),
                            'purchase_order_amount': self.get_purchase_amount([status[3]], user),
                            'purchase_invoiced_no': self.get_purchase_invoiced_no([status[3]], user),
                            'purchase_invoiced_amount': self.get_purchase_invoiced_amount([status[3]], user),
                            'purchase_locked_no': self.get_purchase_no([status[4]], user),
                            'purchase_locked_amount': self.get_purchase_amount([status[4]], user),
                            'purchase_canceled_no': self.get_purchase_no([status[5]], user),
                            'purchase_canceled_amount': self.get_purchase_amount([status[5]], user),
                            'partner_purchase_no': self.get_partner_no(user),
                            'purchase_direct_no': self.get_purchase_direct_no(user),
                            'purchase_direct_amount': self.get_purchase_direct_amount(user),
                            'purchase_ocean_no': self.get_purchase_ocean_no(user),
                            'purchase_ocean_amount': self.get_purchase_ocean_amount(user),
                            'purchase_air_no': self.get_purchase_air_no(user),
                            'purchase_air_amount': self.get_purchase_air_amount(user),
                            'git_purchase_no': self.get_git_purchase_no(user),
                            'git_purchase_amount': self.get_git_purchase_amount(user),
                            'pending_purchase_no': self.get_pending_purchase_no(user),
                            'pending_purchase_amount': self.get_pending_purchase_amount(user),
                        }
                    )

        return {
            "type": "ir.actions.act_window",
            "view_mode": "kanban,search,graph",
            # "context": {'search_default_type_expenses': 'sheet'},
            "res_model": self._name,
            "name": _('Purchase Dashboard'),
        }
