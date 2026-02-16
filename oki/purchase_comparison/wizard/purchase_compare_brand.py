from odoo import models, fields, api, _
from lxml import etree


class KGPurchaseCompareView(models.Model):
    _name = 'purchase.comparison.brand'

    brand = fields.Char('Brand')
    quarter = fields.Selection([('Q1', 'Q1'), ('Q2', 'Q2'), ('Q3', 'Q3'), ('Q4', 'Q4')])
    year = fields.Char()
    supplier_id = fields.Many2one('res.partner', 'Supplier')
    b_type = fields.Selection([('date_range', 'Date Range'), ('yearly/quarterly', 'Yearly/Quarterly'),('yearly', 'Yearly')])
    report_type = fields.Selection([('summary', 'Summary'), ('detailed', 'Detailed')])
    part_no = fields.Char('Part Number')
    item_name = fields.Char('Item Name')
    qty = fields.Float('Quantity')
    amt = fields.Float('Amount')
    tot_stock = fields.Float('Total Stock')
    act_stock = fields.Float('Actual Stock')
    pdt_sales_qty = fields.Float('Product Sales Quantity')
    pdt_sales_val = fields.Float('Product Sales Value')
    res_pdt_val = fields.Float('Reserved Products Value')
    res_pdt_qty = fields.Float('Reserved Products Quantity')
    on_ord_pdt_qty = fields.Float('On Order Products Quantity')
    on_ord_pdt_val = fields.Float('On Order Products Value')
    curr_stock_val = fields.Float('Current Stock Value')
    prv_qty = fields.Float()
    prv_amt = fields.Float('Previous Purchase Amount')
    curr_qty = fields.Float('Current Purchase Quantity')
    curr_amt = fields.Float('Current Purchase Amount')
    git_qty = fields.Float(string='Git Qty')
    git_val = fields.Char( string='Git No')



    def fields_view_get(self, view_id=None, view_type='tree', toolbar=False, submenu=False):
        result = super(KGPurchaseCompareView, self).fields_view_get(view_id=view_id, view_type=view_type,
                                                                    toolbar=toolbar,
                                                                    submenu=submenu)
        if view_type == 'tree':
            doc = etree.XML(result['arch'])
            line = self.env['purchase.comparison.brand'].search([], order="id desc", limit=1)
            prv_qty = doc.xpath("//field[@name='prv_qty']")
            if prv_qty:
                prv_qty[0].set("string", str(line[0].quarter if line[0].quarter else "") + " " + (
                    str(int(line[0].year) - 1) if line[0].year else "PRV") + " QTY")
            prv_amt = doc.xpath("//field[@name='prv_amt']")
            if prv_amt:
                prv_amt[0].set("string", str(line[0].quarter if line[0].quarter else "") + " " + (
                    str(int(line[0].year) - 1) if line[0].year else "PRV") + " AMT")
            result['arch'] = etree.tostring(doc, encoding='unicode')

        return result
