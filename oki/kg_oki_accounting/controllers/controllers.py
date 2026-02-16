# -*- coding: utf-8 -*-
# from odoo import http


# class KgOkiAccounting(http.Controller):
#     @http.route('/kg_oki_accounting/kg_oki_accounting', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_oki_accounting/kg_oki_accounting/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_oki_accounting.listing', {
#             'root': '/kg_oki_accounting/kg_oki_accounting',
#             'objects': http.request.env['kg_oki_accounting.kg_oki_accounting'].search([]),
#         })

#     @http.route('/kg_oki_accounting/kg_oki_accounting/objects/<model("kg_oki_accounting.kg_oki_accounting"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_oki_accounting.object', {
#             'object': obj
#         })
