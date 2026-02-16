# -*- coding: utf-8 -*-
# from odoo import http


# class KgOkiSale(http.Controller):
#     @http.route('/kg_oki_sale/kg_oki_sale', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_oki_sale/kg_oki_sale/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_oki_sale.listing', {
#             'root': '/kg_oki_sale/kg_oki_sale',
#             'objects': http.request.env['kg_oki_sale.kg_oki_sale'].search([]),
#         })

#     @http.route('/kg_oki_sale/kg_oki_sale/objects/<model("kg_oki_sale.kg_oki_sale"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_oki_sale.object', {
#             'object': obj
#         })
