odoo.define('orderline_product_info.list_renderer', function(require) {
    "use strict";
    var ListRenderer = require('web.ListRenderer');
    var rpc = require('web.rpc')


    ListRenderer.include({
        _onCellClick: function (event) {
            this._super.apply(this, arguments);
            if (this.state.model === 'sale.order.line') {
                var self = this;
                var $td = $(event.currentTarget);
                var $tr = $td.parent();
                var rowIndex = $tr.prop('rowIndex') - 1;
                var line_id = this.state.res_ids[rowIndex];
                rpc.query({
                    model: 'sale.order',
                    method: 'get_order_line_info',
                    args: [{}, line_id],
                }).then(function (result) {
                    console.log('result', result);
                    if (result) {
                        self.trigger_up('reload');
                    }
                });
            }
        },
    });
});