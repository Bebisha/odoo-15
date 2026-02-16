# -*- coding: utf-8 -*-

from werkzeug.utils import redirect
from odoo import http
from odoo.http import request

class KgProjectStatusMail(http.Controller):

    @http.route('/project_task_analysis/approve_task', type='http', auth='public')
    def approve_task(self, **kwargs):
        # try:
        record_id = int(kwargs.get('record_id'))
        record = request.env['project.resource.pool'].browse(record_id)
        print(record,'ooooooooooooooooooooo')
        record.sudo().button_approve()

        # Get base URL
        base_url = request.env['ir.config_parameter'].get_param('web.base.url')

        # Construct URL to redirect to the record form view
        redirect_url = "{}/web#id={}&view_type=form&model={}".format(base_url, record.id, record._name)

        # Redirect to the record form view URL
        return redirect(redirect_url)
        # except ValueError:
        #     return "Invalid record ID"
        # except AccessError as e:
        #     return str(e)

    @http.route('/project_task_analysis/discuss_task', type='http', auth='public')
    def discuss_task(self, **kwargs):
        # try:
        record_id = int(kwargs.get('record_id'))
        record = request.env['project.resource.pool'].browse(record_id)
        print(record, 'ooooooooooooooooooooo')
        record.sudo().button_discuss()

        # Get base URL
        base_url = request.env['ir.config_parameter'].get_param('web.base.url')

        # Construct URL to redirect to the record form view
        redirect_url = "{}/web#id={}&view_type=form&model={}".format(base_url, record.id, record._name)

        # Redirect to the record form view URL
        return redirect(redirect_url)
        # except ValueError:
        #     return "Invalid record ID"
        # except AccessError as e:
        #     return str(e)



