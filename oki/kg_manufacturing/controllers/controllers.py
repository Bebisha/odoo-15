# -*- coding: utf-8 -*-
# from odoo import http


# class KgManufacturing(http.Controller):
#     @http.route('/kg_manufacturing/kg_manufacturing', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_manufacturing/kg_manufacturing/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_manufacturing.listing', {
#             'root': '/kg_manufacturing/kg_manufacturing',
#             'objects': http.request.env['kg_manufacturing.kg_manufacturing'].search([]),
#         })

#     @http.route('/kg_manufacturing/kg_manufacturing/objects/<model("kg_manufacturing.kg_manufacturing"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_manufacturing.object', {
#             'object': obj
#         })
