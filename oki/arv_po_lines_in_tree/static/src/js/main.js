odoo.define('arv_po_lines_in_tree.arv_po_lines', function (require) {
    "use strict";

var registry = require('web.field_registry');
var AbstractField = require('web.AbstractField');
var core = require('web.core');
var _lt = core._lt;
var rpc = require('web.rpc');
var qweb = core.qweb;

var PoLinesShowWidget = AbstractField.extend({
    description: _lt("Po Lines In Tree View"),
    template: "arv_po_lines_in_tree.po_lines_widget",

    events: {
        'click .arv-show-po-lines': '_onButtonClick',
    },

    _render: function () {
        this.$el.empty().append($('<button>', {
            class: 'btn arv-show-po-lines',
            html: '<i class="fa fa-plus arv-show-po-lines-fa"></i>',
        }));
    },

    _onButtonClick: function(event){
        event.stopPropagation();
        event.preventDefault();
        var rec_id = this.value;
        const $tr = $(event.target).closest('tr');
        let $container = $tr.next('.arv-dynamic-po-table');
        if ($container.length) {
            $container.remove();
            $(event.target).closest('i').removeClass('fa-minus');
            $(event.target).closest('i').addClass('fa-plus');
        } else {
        rpc.query({
            model: 'purchase.order',
            method: 'get_po_lines',
            args: [rec_id]
        }).then(function (data) {
            $(event.target).closest('i').removeClass('fa-plus');
            $(event.target).closest('i').addClass('fa-minus');
            if(!data.length>0){
                data = false;
            }
            const newTable = qweb.render("dgz_po_lines_in_tree.po_lines_table", { ArvOrderLines: data });
            $container = $('<tr class="arv-dynamic-po-table"><td colspan="20">'+newTable+'</td></tr>');
            $tr.after($container);
        });
        }
    },
});
    registry.add('arv_show_po_lines', PoLinesShowWidget);
});
