# -*- coding: utf-8 -*-
# from odoo import http


# class KgOkiCrm(http.Controller):
#     @http.route('/kg_oki_crm/kg_oki_crm', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_oki_crm/kg_oki_crm/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_oki_crm.listing', {
#             'root': '/kg_oki_crm/kg_oki_crm',
#             'objects': http.request.env['kg_oki_crm.kg_oki_crm'].search([]),
#         })

#     @http.route('/kg_oki_crm/kg_oki_crm/objects/<model("kg_oki_crm.kg_oki_crm"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_oki_crm.object', {
#             'object': obj
#         })
