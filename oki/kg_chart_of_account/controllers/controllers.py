# -*- coding: utf-8 -*-
# from odoo import http


# class KgChartOfAccount(http.Controller):
#     @http.route('/kg_chart_of_account/kg_chart_of_account', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_chart_of_account/kg_chart_of_account/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_chart_of_account.listing', {
#             'root': '/kg_chart_of_account/kg_chart_of_account',
#             'objects': http.request.env['kg_chart_of_account.kg_chart_of_account'].search([]),
#         })

#     @http.route('/kg_chart_of_account/kg_chart_of_account/objects/<model("kg_chart_of_account.kg_chart_of_account"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_chart_of_account.object', {
#             'object': obj
#         })

