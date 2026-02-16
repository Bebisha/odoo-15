# -*- coding: utf-8 -*-
# from odoo import http


# class KgOkiRebate(http.Controller):
#     @http.route('/kg_oki_rebate/kg_oki_rebate', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_oki_rebate/kg_oki_rebate/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_oki_rebate.listing', {
#             'root': '/kg_oki_rebate/kg_oki_rebate',
#             'objects': http.request.env['kg_oki_rebate.kg_oki_rebate'].search([]),
#         })

#     @http.route('/kg_oki_rebate/kg_oki_rebate/objects/<model("kg_oki_rebate.kg_oki_rebate"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_oki_rebate.object', {
#             'object': obj
#         })
