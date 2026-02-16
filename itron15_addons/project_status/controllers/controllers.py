# -*- coding: utf-8 -*-
# from odoo import http


# class ProjectStatus(http.Controller):
#     @http.route('/project_status/project_status/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/project_status/project_status/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('project_status.listing', {
#             'root': '/project_status/project_status',
#             'objects': http.request.env['project_status.project_status'].search([]),
#         })

#     @http.route('/project_status/project_status/objects/<model("project_status.project_status"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('project_status.object', {
#             'object': obj
#         })
