import base64
import datetime
import functools
import json
import logging
from datetime import date
from datetime import datetime
from odoo import http, _
from odoo.addons.kg_base_api.common import (valid_response, invalid_response, ROUTE_BASE, get_user)
from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.exceptions import UserError
from odoo.http import request

_logger = logging.getLogger(__name__)


def json_exception_handler(func):
    """Calls the given function by by-passing the error and convert it to a
        json/http response type(dedicated to only json type requests.)"""

    @functools.wraps(func)
    def wrap(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except (AccessError, MissingError) as e:
            return invalid_response('Access/Missing Error', e, 503, False)
        except (UserWarning, UserError) as e:
            return invalid_response('User Error/Warning', e, 503, False)
        # except Exception as e:
        #     if 'is not present in table' in str(e):
        #         return invalid_response('Invalid Argument',
        #                                 'One of the passed values(database ID) does not exist or has been deleted in the server.', 503,
        #                                 False)
        #     return invalid_response('Unknown Exception', e, 503, False)

    return wrap


def validate_json_token(func):
    @functools.wraps(func)
    def wrap(self, *args, **kwargs):
        """."""
        access_token = request.httprequest.headers.get("session_token")
        # data = json.loads(request.httprequest.data)
        # access_token = data.get("session_token")
        if not access_token:
            return invalid_response("Token Not Found",
                                    "missing access token(session_token) in request header", 401, is_http=False)
        access_token_payload = (
            request.env["api.access_token"].sudo().search([("token", "=", access_token)], order="id DESC", limit=1)
        )

        if access_token_payload.find_one_or_create_token(user_id=access_token_payload.user_id.id) != access_token:
            return invalid_response("Token Expired", "token seems to have expired or invalid", 401, is_http=True)

        request.session.uid = access_token_payload.user_id.id
        request.uid = access_token_payload.user_id.id
        return func(self, *args, **kwargs)

    return wrap


class klystronPost(http.Controller):
    """
    This class includes all end-points need to be interacted with external APIs.
    """

    def conv_time_float(self, value):
        vals = value.split(':')
        t, hours = divmod(float(vals[0]), 24)
        t, minutes = divmod(float(vals[1]), 60)
        minutes = minutes / 60.0
        return hours + minutes

    @validate_json_token
    @json_exception_handler
    @http.route(ROUTE_BASE + 'create_timesheet', type="json", auth="public", methods=["POST"], csrf=False)
    def create_timesheet(self, **payload):
        data = json.loads(request.httprequest.data)
        print(data, 'data')
        user = data.get('user_id', False) or payload.get('user_id', False)
        print(user, 'user')
        user_id = get_user(user)
        print(user_id, 'user_id')

        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user_id.id)])
        print(employee.name, 'employee')
        if data.get('timesheet_id'):
            print('jhsfdhjk')
            timesheet = request.env['account.analytic.line'].sudo().browse(data.get('timesheet_id'))
            # print(timesheet,'timesheet')
            time = data.get('total_time')
            a, b, c = time.split(':')
            d = a + ':' + b
            z = self.conv_time_float(d)
            sheet_date = data.get('picked_date')
            print(sheet_date, 'sheet_date')
            sheet_date_obj = datetime.strptime(sheet_date, "%d-%m-%Y") if data.get('picked_date') else ''
            print(sheet_date_obj, 'sheet_date_obj')
            start = data.get('start_date_time')
            datetime_object = datetime.strptime(start, "%d-%m-%Y %H:%M:%S") if start else ''
            print('datetime_object', datetime_object)
            end = data.get('end_date_time')
            print('end', end)
            datetime_object_end = datetime.strptime(end, "%d-%m-%Y %H:%M:%S") if end else ''
            print(datetime_object_end, 'date_end')
            values = timesheet.update({
                'date': sheet_date_obj,
                'employee_id': employee.id or False,
                'name': data.get('task_description'),
                'project_id': data.get('project_id'),
                'task_id': data.get('task_id'),
                'date_start': datetime_object,
                'date_end': datetime_object_end,
                'unit_amount': float(z),
            })
            timesheets = timesheet.update({
                'timesheet_ids': values
            })
            # timesheets = timesheet.update(datas)
            return valid_response(timesheets, message='Project Task Timesheet Updated Successfully',
                                  is_http=False)
        else:
            print('else')
            time = data.get('total_time')
            print(time, 'time')
            a, b, c = time.split(':')
            d = a + ':' + b
            print(d, 'd')
            z = self.conv_time_float(d)
            print(z, 'z')
            employee = request.env['hr.employee'].sudo().search([('user_id', '=', user_id.id)])
            print(employee, 'employee')
            time_start = data.get('start_date_time')
            time_end = data.get('end_date_time')
            # date_time_obj = datetime.strptime(time_start, '%d/%m/%y %H:%M:%S')
            # date_time_end = datetime.strptime(time_end, '%d/%m/%y %H:%M:%S')
            # total = date_time_obj - date_time_end
            task = data.get('task_name')
            print(task, 'task')
            task_id = request.env['project.task'].sudo().search([('id', '=', data.get('task_id'))])
            print(task_id, 'task_id')
            start = data.get('start_date_time')
            end = data.get('end_date_time')
            create_date = data.get('create_date')
            print(start, 'start')

            # if start and end:
            # now_asia = start.astimezone(timezone('Asia/Kolkata'))
            # local_date_from = now_asia.strptime("%d-%m-%Y %H:%M:%S")
            # print(local_date_from, 'local_date_from')
            # now_asia_end = end.astimezone(timezone('Asia/Kolkata'))
            # local_date_to = now_asia_end.strptime("%d-%m-%Y %H:%M:%S")
            datetime_object = datetime.strptime(start, "%d-%m-%Y %H:%M:%S")
            print(datetime_object, 'datetime_object')
            datetime_object_end = datetime.strptime(end, "%d-%m-%Y %H:%M:%S")
            print(datetime_object_end, 'datetime_object_end')
            date_create_date = datetime.strptime(create_date, "%d-%m-%Y")

            values = []
            if task_id:
                values.append((0, 0, {
                    'date': date_create_date,
                    'employee_id': employee.id,
                    'name': data.get('task_description'),
                    'unit_amount': float(z),
                    'date_start': datetime_object,
                    'date_end': datetime_object_end
                    # 'planned_date_begin': data.get('start_date_time'),
                    # 'planned_date_end': data.get('end_date_time'),
                    # 'project_id': data.get('project_id').id,
                    # 'user_ids': [(6, 0, user_id.id)]
                })),
            timesheets = task_id.update({
                'timesheet_ids': values
            })
            return valid_response(timesheets, message='Project Task timesheet created successfully',
                                  is_http=False)

    def _create_attachment(self, file, res_id):
        if not file:
            return False
        Attachment = request.env['ir.attachment'].sudo()
        attachment_id = Attachment.create({
            'name': request.env.user.name,
            'type': 'binary',
            'datas': file.encode(),
            'res_model': 'res.partner',
            'res_id': res_id
        })
        return attachment_id.datas

    @validate_json_token
    @json_exception_handler
    @http.route(ROUTE_BASE + 'create_timeoff', type="json", auth="public", methods=["POST"], csrf=False)
    def create_timeoff(self, **payload):
        data = json.loads(request.httprequest.data)
        print('data------->', data)
        user = data.get('user_id', False) or payload.get('user_id', False)
        user_id = get_user(user)
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user_id.id)])
        date_start_str = str(data.get('start_date_time'))
        date_start_object = datetime.strptime(date_start_str, '%d-%m-%Y').date()
        date_end_str = str(data.get('end_date_time'))
        date_end_object = datetime.strptime(date_end_str, '%d-%m-%Y').date()
        values = []
        if employee:
            if data.get('requires_attachment'):
                print('sick')
                attachment = request.env['ir.attachment'].sudo()
                attachment_id = attachment.create({
                    'name': data.get('attachment_name'),
                    'type': 'binary',
                    'datas': data.get('attachment').encode(),
                    'mimetype': data.get('attachment_type')

                })
                values.append({
                    'employee_id': employee.id,
                    'user_id': int(user_id.id),
                    'holiday_status_id': int(data.get('leave_type')),
                    'request_date_from': date_start_object,
                    'date_from': date_start_object,
                    'request_date_to': date_end_object,
                    'date_to': date_end_object,
                    'timezone': str(data.get('time_zone')),
                    'utc_time': str(data.get('utc_time')),
                    'name': str(data.get('leave_description')),
                    # 'employee_company_id': request.env.company.id or 0,
                    'mode_company_id': request.env.company.id or 0,
                    'attach_ids': [(6, 0, [attachment_id.id])]
                })
            else:
                print('else')
                values.append({
                    'employee_id': employee.id,
                    'user_id': int(user_id.id),
                    'holiday_status_id': int(data.get('leave_type')),
                    'request_date_from': date_start_object,
                    'date_from': date_start_object,
                    'request_date_to': date_end_object,
                    'date_to': date_end_object,
                    'timezone': str(data.get('time_zone')),
                    'utc_time': str(data.get('utc_time')),
                    'name': str(data.get('leave_description')),
                    # 'employee_company_id': request.env.company.id or 0,
                    'mode_company_id': request.env.company.id or 0,
                })
            print(values, 'values')
        leave = request.env['hr.leave'].sudo().create(values)
        return valid_response(leave.id, message='Leave request created successfully',
                              is_http=False)

    # @validate_json_token
    # @json_exception_handler
    # @http.route(ROUTE_BASE + 'create_expenses', type="json", auth="public", methods=["POST"], csrf=False)
    # def create_expenses(self, **payload):
    #     data = json.loads(request.httprequest.data)
    #     print(data, 'data')
    #     user = data.get('user_id', False) or payload.get('user_id', False)
    #     print(user, 'user')
    #     user_id = get_user(user)
    #     print(user_id,'user_id')
    #     employee = request.env['hr.employee'].sudo().search([('user_id', '=', user_id.id)])
    #     print(employee,'employee')
    #
    #     date_str = str(data.get('date'))
    #     # print(date_str,'date')
    #     date_object = datetime.strptime(date_str, '%d-%m-%Y').date()
    #     values = []
    #     if employee:
    #         values.append({
    #             'name': str(data.get('name')),
    #             'employee_id': employee.id,
    #             'date': date_object,
    #             'product_id': int(data.get('product_id')),
    #             'total_amount': float(data.get('amount_paid')),
    #             'currency_id': request.env.ref('base.main_company').currency_id.id,
    #             'payment_mode': 'own_account'
    #         })
    #     expense = request.env['hr.expense'].sudo().create(values)
    #     return valid_response(expense.id, message=' Expense created successfully',
    #                           is_http=False)

    @validate_json_token
    @json_exception_handler
    @http.route(ROUTE_BASE + 'create_expenses', type="json", auth="public", methods=["POST"], csrf=False)
    def create_expenses(self, **payload):
        data = json.loads(request.httprequest.data)
        print(data, 'data')
        user = data.get('user_id', False) or payload.get('user_id', False)
        print(user, 'user')
        user_id = get_user(user)
        print(user_id, 'user_id')
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user_id.id)])
        print(employee.name, 'employee')
        date_str = str(data.get('expense_date'))
        print(date_str, 'date')
        date_object = datetime.strptime(date_str, '%d-%m-%Y').date()
        print(date_object, 'date_object')
        values = []

        if employee:
            category = []

            for i in data.get('expense_line_ids'):
                if i['attach']:
                    attachment = request.env['ir.attachment'].sudo()
                    attachment_id = attachment.create({
                        'name': i['attachment_name'],
                        'type': 'binary',
                        'datas': base64.b64encode(i['attach'].encode('utf-8')),
                        'mimetype': i['attachment_type']
                    })
                    # for j in attachment_id:
                    category.append(
                        (0, 0, {"category_id": i["category_id"], "cost": i["cost"],
                                "attachment_ids": [(6, 0, [attachment_id.id])]}))
                else:
                    category.append(
                        (0, 0, {"category_id": i["category_id"], "cost": i["cost"],
                                "attachment_ids": False}))
            values.append({
                'name': str(data.get('name')),
                'employee_id': employee.id,
                'expense_date': date_object,
                'currency_id': data.get('currency_id'),
                'expense_line_ids': category,

                'company_id': request.env.company.id or 0,
            })
        expense = request.env['kg.expense'].sudo().create(values)
        return valid_response(values, message='Expense created successfully',
                              is_http=False)

    @validate_json_token
    @json_exception_handler
    @http.route(ROUTE_BASE + 'create_helpdesk', type="json", auth="public", methods=["POST"], csrf=False)
    def create_helpdesk(self, **payload):
        data = json.loads(request.httprequest.data)
        print(data, 'data')
        user = data.get('user_id', False) or payload.get('user_id', False)
        print(user, 'user')
        values = [{
            'name': str(data.get('title')) or '',
            'partner_id': request.env.user.partner_id.id or 0,
            'partner_name': request.env.user.partner_id.name or '',
            "category_id": data.get('category_id') or 0,
            'description': str(data.get('description')) or '',
            'company_id': request.env.company.id or 0,
            # 'currency_id': request.env.ref('base.main_company').currency_id.id,
            # 'payment_mode': 'own_account'
        }]
        helpdesk = request.env['helpdesk.ticket'].sudo().create(values)
        return valid_response(values, message='Helpdesk created successfully',
                              is_http=False)
