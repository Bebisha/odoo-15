# -*- coding: utf-8 -*-
# from odoo import http


# class KgOkiQuickSearch(http.Controller):
#     @http.route('/kg_oki_quick_search/kg_oki_quick_search', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_oki_quick_search/kg_oki_quick_search/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_oki_quick_search.listing', {
#             'root': '/kg_oki_quick_search/kg_oki_quick_search',
#             'objects': http.request.env['kg_oki_quick_search.kg_oki_quick_search'].search([]),
#         })

#     @http.route('/kg_oki_quick_search/kg_oki_quick_search/objects/<model("kg_oki_quick_search.kg_oki_quick_search"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_oki_quick_search.object', {
#             'object': obj
#         })
