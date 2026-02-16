
from odoo import models, api, fields
from odoo.exceptions import UserError
import datetime
from datetime import datetime


class StockAgeingDynamicWizard(models.TransientModel):
    _name = 'stock.ageing.dynamic'

    from_date = fields.Datetime(string="Starting Date", required=True)
    location_id = fields.Many2many('stock.location', string="Location", domain=[('usage', '=', 'internal')])
    interval = fields.Integer(string="Interval(days)", default=30, required=True)
    filter_by = fields.Selection([
        ('location', "Location"), ('lot', "Lot"),
    ], string="Filter By", default='location')

    def view_report(self):
        self.ensure_one()
        data = {'ids': self.env.context.get('active_ids', []),
                'model': self.env.context.get('active_model', 'ir.ui.menu'),
                'form': self.read(['from_date', 'location_id', 'interval', 'filter_by'])[0]}
        form_data = data['form']
        interval = []
        location = ''
        if form_data['location_id']:
            self._cr.execute(
                "select sq.id as quant ,sq.product_id as product from stock_quant sq "
                " join stock_location st on st.id = sq.location_id"
                " where sq.location_id in %s and sq.quantity > 0 "
                "and sq.in_date <=%s and st.usage ='internal'",
                (tuple(form_data['location_id']), form_data['from_date']))
        else:
            self._cr.execute("select sq.id as quant,sq.product_id as product from stock_quant sq "
                       " join stock_location st on st.id = sq.location_id"
                       " where quantity > 0  and in_date <=%s  and st.usage ='internal'"
                       , (form_data['from_date'],))
        stock_quant_ids = self._cr.dictfetchall()
        products = {}
        product = []
        for sq in stock_quant_ids:
            if sq['product'] not in product:
                product.append(sq['product'])
        for p in product:
            quant = []
            for sq in stock_quant_ids:
                if sq['product'] == p:
                    quant.append(sq['quant'])
            self._cr.execute(
                " select pt.name as product,sq.quantity as quantity ,st.name as location,sq.in_date as in_date"
                " from stock_quant sq "
                " join product_product pp on (pp.id = sq.product_id)"
                " join product_template pt on (pt.id=pp.product_tmpl_id)"
                " join stock_location st on st.id = sq.location_id"
                " where sq.id in %s",
                (tuple(quant),))
            record = self._cr.dictfetchall()

            form_date = datetime.strptime(str(form_data['from_date']), '%Y-%m-%d %H:%M:%S').date()
            product_name = ''
            vals = []
            if record:
                for rec in record:
                    product_name = rec['product']
                    flag = 0
                    if vals:
                        for val in vals:
                            if val['location'] == rec['location']:
                                rec_date = datetime.strptime(str(rec['in_date']), '%Y-%m-%d %H:%M:%S').date()
                                no_days = (form_date - rec_date).days
                                t1 = 0
                                t2 = form_data['interval']
                                for j in range(0, 5):
                                    if no_days >= 4 * form_data['interval']:
                                        val['quantity'][4] += rec['quantity']
                                        val['total_qty'] += rec['quantity']
                                        break
                                    elif no_days in range(t1, t2):
                                        val['quantity'][j] += rec['quantity']
                                        val['total_qty'] += rec['quantity']
                                        break
                                    t1 = t2
                                    t2 += form_data['interval']
                                flag = 1
                        if not flag:
                            temp = {
                                'product': rec['product'],
                                'location': rec['location'],
                                'total_qty': rec['quantity']
                            }
                            quantity = [0, 0, 0, 0, 0]

                            rec_date = datetime.strptime(str(rec['in_date']), '%Y-%m-%d %H:%M:%S').date()
                            no_days = (form_date - rec_date).days
                            t1 = 0
                            t2 = form_data['interval']
                            for j in range(0, 5):
                                if no_days >= 4 * form_data['interval']:
                                    quantity[4] += rec['quantity']
                                    break
                                elif no_days in range(t1, t2):
                                    quantity[j] += rec['quantity']
                                    break

                                t1 = t2
                                t2 += form_data['interval']
                            temp['quantity'] = quantity
                            vals.append(temp)

                    else:
                        temp = {
                            'product': rec['product'],
                            'location': rec['location'],
                            'total_qty': rec['quantity'],
                        }
                        quantity = [0, 0, 0, 0, 0]

                        rec_date = datetime.strptime(str(rec['in_date']), '%Y-%m-%d %H:%M:%S').date()
                        no_days = (form_date - rec_date).days
                        t1 = 0
                        t2 = form_data['interval']
                        for j in range(0, 5):
                            if no_days >= 4 * form_data['interval']:
                                quantity[4] += rec['quantity']
                                break
                            elif no_days in range(t1, t2):
                                quantity[j] += rec['quantity']
                                break
                            t1 = t2
                            t2 += form_data['interval']
                        temp['quantity'] = quantity
                        vals.append(temp)
            products[product_name] = vals

            interval = ['0-' + str(form_data['interval']),
                        str(form_data['interval']) + '-' + str(2 * form_data['interval']),
                        str(2 * form_data['interval']) + '-' + str(3 * form_data['interval']),
                        str(3 * form_data['interval']) + '-' + str(4 * form_data['interval']),
                        str(4 * form_data['interval']) + '+']
        pro_all = []
        for p in products.keys():
            pro_all.append(products[p][0])
        if pro_all:
            return {
                'name': "Stock Ageing Dynamic Reports",
                'type': 'ir.actions.client',
                'tag': 'report_stock_ageing',
                'params': {
                    'form': form_data,
                    'interval': interval,
                    'products': pro_all,
                    'location': location,
                    'start_date': form_data['from_date'],
                    'inter': form_data['interval'],
                }
            }
        else:
            raise UserError("No report for the selected credentials")

    def action_stock_ageing_report(self):
        form_data = fields.Datetime.now()
        interval = []
        location = ''
        self._cr.execute("""
            SELECT sq.id AS quant, sq.product_id AS product 
            FROM stock_quant sq 
            JOIN stock_location st ON st.id = sq.location_id
            WHERE quantity > 0 AND in_date <= %s AND st.usage = 'internal'
        """, (form_data,))
        stock_quant_ids = self._cr.dictfetchall()

        products = {}
        product = []

        for sq in stock_quant_ids:
            if sq['product'] not in product:
                product.append(sq['product'])

        for p in product:
            quant = []
            for sq in stock_quant_ids:
                if sq['product'] == p:
                    quant.append(sq['quant'])

            self._cr.execute("""
                SELECT 
                    pt.name AS product,
                    pt.default_code AS code,
                    sq.lot_id AS lot,
                    sq.quantity AS quantity,
                    st.complete_name AS location,
                    sq.in_date AS in_date
                FROM 
                    stock_quant sq
                JOIN 
                    product_product pp ON pp.id = sq.product_id
                JOIN 
                    product_template pt ON pt.id = pp.product_tmpl_id
                JOIN 
                    stock_location st ON st.id = sq.location_id
                WHERE 
                    sq.id IN %s
            """, (tuple(quant),))

            record = self._cr.dictfetchall()

            form_date = datetime.strptime(str(form_data), '%Y-%m-%d %H:%M:%S').date()
            product_name = ''
            vals = []
            if record:
                for rec in record:
                    product_name = rec['product']
                    flag = 0
                    if vals:
                        for val in vals:
                            if val['location'] == rec['location']:
                                rec_date = datetime.strptime(str(rec['in_date']), '%Y-%m-%d %H:%M:%S').date()
                                no_days = (form_date - rec_date).days
                                t1 = 0
                                t2 = 30
                                for j in range(0, 5):
                                    if no_days >= 4 * 30:
                                        val['quantity'][4] += rec['quantity']
                                        val['total_qty'] += rec['quantity']
                                        lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                        rate = lot.landed_cost
                                        val['cost'][4] += rate
                                        val['total_value'] += rate
                                        val['lot_count'][4] += 1
                                        break
                                    elif no_days in range(t1, t2):
                                        val['quantity'][j] += rec['quantity']
                                        val['total_qty'] += rec['quantity']
                                        lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                        rate = lot.landed_cost
                                        val['cost'][j] += rate
                                        val['total_value'] += rate
                                        val['lot_count'][j] += 1
                                        break
                                    t1 = t2
                                    t2 += 30

                                val['value'] = [
                                    (c / lc * q if lc != 0 else 0) for c, lc, q in
                                    zip(val['cost'], val['lot_count'], val['quantity'])
                                ]
                                flag = 1

                        if not flag:
                            lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                            rate = lot.landed_cost

                            temp = {
                                'product': rec['product'],
                                'location': rec['location'],
                                'total_value': rate,
                                'total_qty': rec['quantity'],
                                'code': rec['code']
                            }
                            quantity = [0, 0, 0, 0, 0]
                            costs = [0, 0, 0, 0, 0]
                            lot_count = [0, 0, 0, 0, 0]

                            rec_date = datetime.strptime(str(rec['in_date']), '%Y-%m-%d %H:%M:%S').date()
                            no_days = (form_date - rec_date).days
                            t1 = 0
                            t2 = 30
                            for j in range(0, 5):
                                if no_days >= 4 * 30:
                                    quantity[4] += rec['quantity']
                                    lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                    rate = lot.landed_cost
                                    costs[4] += rate
                                    lot_count[4] += 1
                                    break
                                elif no_days in range(t1, t2):
                                    quantity[j] += rec['quantity']
                                    lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                    rate = lot.landed_cost
                                    costs[j] += rate
                                    lot_count[j] += 1
                                    break
                                t1 = t2
                                t2 += 30

                            temp['quantity'] = quantity
                            temp['cost'] = costs
                            temp['lot_count'] = lot_count
                            temp['value'] = [
                                (c / lc * q if lc != 0 else 0) for c, lc, q in zip(costs, lot_count, quantity)
                            ]
                            vals.append(temp)

                    else:
                        lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                        rate = lot.landed_cost * rec['quantity']
                        temp = {
                            'product': rec['product'],
                            'location': rec['location'],
                            'total_value': rate,
                            'total_qty': rec['quantity'],
                            'code': rec['code']
                        }
                        quantity = [0, 0, 0, 0, 0]
                        costs = [0, 0, 0, 0, 0]
                        lot_count = [0, 0, 0, 0, 0]

                        rec_date = datetime.strptime(str(rec['in_date']), '%Y-%m-%d %H:%M:%S').date()
                        no_days = (form_date - rec_date).days
                        t1 = 0
                        t2 = 30
                        for j in range(0, 5):
                            if no_days >= 4 * 30:
                                quantity[4] += rec['quantity']
                                lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                rate = lot.landed_cost
                                costs[4] += rate
                                lot_count[4] += 1
                                break
                            elif no_days in range(t1, t2):
                                quantity[j] += rec['quantity']
                                lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                rate = lot.landed_cost
                                costs[j] += rate
                                lot_count[j] += 1
                                break
                            t1 = t2
                            t2 += 30

                        temp['quantity'] = quantity
                        temp['cost'] = costs
                        temp['lot_count'] = lot_count
                        temp['value'] = [
                            (c / lc * q if lc != 0 else 0) for c, lc, q in zip(costs, lot_count, quantity)
                        ]
                        vals.append(temp)
                products[product_name] = vals

            interval = ['0-' + str(30),
                        str(30) + '-' + str(2 * 30),
                        str(2 * 30) + '-' + str(3 * 30),
                        str(3 * 30) + '-' + str(4 * 30),
                        str(4 * 30) + '+']

        pro_all = []
        for p in products.keys():
            pro_all.append(products[p][0])
        if pro_all:
            return {
                'name': "Stock Ageing Dynamic Reports",
                'type': 'ir.actions.client',
                'tag': 'report_stock_ageing',
                'params': {
                    'form': form_data,
                    'interval': interval,
                    'products': pro_all,
                    'location': location,
                    'start_date': form_data,
                    'inter': 30,
                }
            }
        else:
            raise UserError("No report for the selected credentials")

    def get_report_lines(self, from_date, locations, inter):
        if inter:
            inter = int(inter)
        else:
            inter = 30
        interval = []
        if type(from_date) != dict:
            from_date = datetime.strptime(str(from_date), '%Y-%m-%d')
            from_date = datetime.strptime(str(from_date), '%Y-%m-%d %H:%M:%S')
        else:
            from_date = False

        if locations:
            loc_ids = []
            for l in locations:
                location = self.env['stock.location'].sudo().search([('id','=', int(l))], limit=1)
                loc_ids.append(location.id)
            self._cr.execute(
                "select sq.id as quant ,sq.product_id as product from stock_quant sq "
                " join stock_location st on st.id = sq.location_id"
                " where sq.location_id in %s and sq.quantity > 0 "
                "and sq.in_date <=%s",
                (tuple(loc_ids), from_date))
        else:
            self._cr.execute("select sq.id as quant,sq.product_id as product from stock_quant sq "
                       " join stock_location st on st.id = sq.location_id"
                       " where sq.quantity > 0  and sq.in_date <=%s  and st.usage ='internal'"
                       , (from_date,))
        stock_quant_ids = self._cr.dictfetchall()
        products = {}
        product = []
        for sq in stock_quant_ids:
            if sq['product'] not in product:
                product.append(sq['product'])
        for p in product:
            quant = []
            for sq in stock_quant_ids:
                if sq['product'] == p:
                    quant.append(sq['quant'])
            self._cr.execute(
                " select pt.name as product,sq.quantity as quantity,sq.lot_id AS lot,st.complete_name as location,sq.in_date as in_date"
                " from stock_quant sq "
                " join product_product pp on (pp.id = sq.product_id)"
                " join product_template pt on (pt.id=pp.product_tmpl_id)"
                " join stock_location st on st.id = sq.location_id"
                " where sq.id in %s",
                (tuple(quant),))
            record = self._cr.dictfetchall()

            form_date = from_date
            product_name = ''
            vals = []
            if record:
                for rec in record:
                    product_name = rec['product']
                    flag = 0
                    if vals:
                        for val in vals:
                            if val['location'] == rec['location']:
                                rec_date = rec['in_date']
                                rec_date = datetime.strptime(str(rec_date), '%Y-%m-%d %H:%M:%S')
                                no_days = (form_date - rec_date).days
                                t1 = 0
                                t2 = inter
                                for j in range(0, 5):
                                    if no_days >= 4 * inter:
                                        val['quantity'][4] += rec['quantity']
                                        val['total_qty'] += rec['quantity']
                                        lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                        rate = lot.landed_cost
                                        val['cost'][4] += rate
                                        val['total_value'] += rate
                                        val['lot_count'][4] += 1
                                        break
                                    elif no_days in range(t1, t2):
                                        val['quantity'][j] += rec['quantity']
                                        val['total_qty'] += rec['quantity']
                                        lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                        rate = lot.landed_cost
                                        val['cost'][j] += rate
                                        val['total_value'] += rate
                                        val['lot_count'][j] += 1
                                        break
                                    t1 = t2
                                    t2 += inter
                                val['value'] = [
                                    (c / lc * q if lc != 0 else 0) for c, lc, q in
                                    zip(val['cost'], val['lot_count'], val['quantity'])
                                ]
                                flag = 1
                        if not flag:
                            lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                            rate = lot.landed_cost
                            temp = {
                                'product': rec['product'],
                                'location': rec['location'],
                                'total_value': rate,
                                'total_qty': rec['quantity']
                            }
                            quantity = [0, 0, 0, 0, 0]
                            costs = [0, 0, 0, 0, 0]
                            lot_count = [0, 0, 0, 0, 0]

                            rec_date = rec['in_date']
                            rec_date = datetime.strptime(str(rec_date), '%Y-%m-%d %H:%M:%S')
                            no_days = (form_date - rec_date).days
                            t1 = 0
                            t2 = inter
                            for j in range(0, 5):
                                if no_days >= 4 * inter:
                                    quantity[4] += rec['quantity']
                                    lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                    rate = lot.landed_cost
                                    costs[4] += rate
                                    lot_count[4] += 1
                                    break
                                elif no_days in range(t1, t2):
                                    quantity[j] += rec['quantity']
                                    lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                    rate = lot.landed_cost
                                    costs[j] += rate
                                    lot_count[j] += 1
                                    break

                                t1 = t2
                                t2 += inter
                            temp['quantity'] = quantity
                            temp['cost'] = costs
                            temp['lot_count'] = lot_count
                            temp['value'] = [
                                (c / lc * q if lc != 0 else 0) for c, lc, q in zip(costs, lot_count, quantity)
                            ]
                            vals.append(temp)
                            vals.append(temp)

                    else:
                        lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                        rate = lot.landed_cost * rec['quantity']
                        temp = {
                            'product': rec['product'],
                            'location': rec['location'],
                            'total_value': rate,
                            'total_qty': rec['quantity'],
                        }
                        quantity = [0, 0, 0, 0, 0]
                        costs = [0, 0, 0, 0, 0]
                        lot_count = [0, 0, 0, 0, 0]

                        rec_date = rec['in_date']
                        rec_date = datetime.strptime(str(rec_date), '%Y-%m-%d %H:%M:%S')
                        no_days = (form_date - rec_date).days
                        t1 = 0
                        t2 = inter
                        for j in range(0, 5):
                            if no_days >= 4 * inter:
                                quantity[4] += rec['quantity']
                                lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                rate = lot.landed_cost
                                costs[4] += rate
                                lot_count[4] += 1
                                break
                            elif no_days in range(t1, t2):
                                quantity[j] += rec['quantity']
                                lot = self.env['stock.production.lot'].sudo().browse(rec['lot'])
                                rate = lot.landed_cost
                                costs[j] += rate
                                lot_count[j] += 1
                                break
                            t1 = t2
                            t2 += inter
                        temp['quantity'] = quantity
                        temp['cost'] = costs
                        temp['lot_count'] = lot_count
                        temp['value'] = [
                            (c / lc * q if lc != 0 else 0) for c, lc, q in zip(costs, lot_count, quantity)
                        ]
                        vals.append(temp)
            products[product_name] = vals

            interval = ['0-' + str(inter),
                        str(inter) + '-' + str(2 * inter),
                        str(2 * inter) + '-' + str(3 * inter),
                        str(3 * inter) + '-' + str(4 * inter),
                        str(4 * inter) + '+']
        pro_all = []
        for p in products.keys():
            pro_all.append(products[p][0])
        if not interval:
            interval = ['0-30', '30-60', '60-90', '90-120', '120+']
        data = {'interval': interval,
                'pro_all': pro_all,
                'products': products,
                'from_date': from_date,
                'inter': inter,
                }
        return data

    def get_all_locations(self):
        locations = self.env['stock.location'].sudo().search([('usage', '=', 'internal')])
        vals = []
        for loc in locations:
            val = {
                'loc_id': loc.id,
                'loc_name': loc.name,
                'loc_display_name': loc.display_name,
            }
            vals.append(val)
        return vals