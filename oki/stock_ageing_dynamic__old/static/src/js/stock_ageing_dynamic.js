odoo.define('stock_ageing_dynamic.StockAgeingDynamicReport', function (require) {
    'use strict';
    var core = require('web.core');
    var QWeb = core.qweb;
    var AbstractAction = require('web.AbstractAction');
    var datepicker = require("web.datepicker");
    var rpc = require('web.rpc');

    var StockAgeingDynamic = AbstractAction.extend({
        events: {
            'click #start.o_menu_item': 'onClickStartMenuItem',
            'click #apply_custom_date': 'onChangeCustomDate',
            'click #select_location': 'onChangeLocation',
        },

        init: function(parent, action) {
                this.form = action.params.form;
                this.interval = action.params.interval;
                this.products = action.params.products;
                this.location = action.params.location;
                this.custom_date = false;
                this.custom_interval = action.params.inter
                this.custom_location = []
                var self = this;
                return this._super.apply(this, arguments);

            },

        FunctionRender: function() {
            var self = this;
            self.renderTable();
        },

        renderTable: function(){
            var self = this;
            self.custom_interval = document.getElementById('custom_interval').value
            var selected_loc = [];
            for (var option of document.getElementById('select_location').options) {
                if (option.selected) {
                    selected_loc.push(option.id);
                   }
            }
            rpc.query({
                model: 'stock.ageing.dynamic',
                method: 'get_report_lines',
                args: [, self.custom_picker_from, selected_loc, self.custom_interval],
            }).then(function(result) {
                var pro_all = result.pro_all;
                var interval = result.interval;
                var products = result.products;
                var from_date = result.from_date;
                self.$("#ageing_table_thead").empty();
                self.$('#ageing_table_tbody').empty();
                self.$("#ageing_table_thead").append('<tr><th class="col-3" style="text-align: left;color: var(--navy);"><b>PRODUCT</b></th><th style="text-align: left;color: var(--navy);"><b>LOCATION</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[0]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[0]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[1]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[1]+'(value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[2]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[2]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[3]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[3]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[4]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[4]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>TOTAL QTY</b></th><th style="text-align: center;color: var(--navy);"><b>TOTAL VALUE</b></th></tr>')
                var line_count = 0;
                _.forEach(pro_all, function(p) {
                        line_count++;
                        p['value'] = p['value'].map(value => parseFloat(value).toFixed(2));
                        p['total_value'] = parseFloat(p['total_value']).toFixed(2);
                        self.$('#ageing_table_tbody').append('<tr><td class="col-3" style="text-align:left;">'+p['product']+'</td><td style="text-align:left;">'+p['location']+'</td><td style="text-align:center;">'+p['quantity'][0]+'</td><td style="text-align:center;">'+p['value'][0]+'</td><td style="text-align:center;">'+p['quantity'][1]+'</td><td style="text-align:center;">'+p['value'][1]+'</td><td style="text-align:center;">'+p['quantity'][2]+'</td><td style="text-align:center;">'+p['value'][2]+'</td><td style="text-align:center;">'+p['quantity'][3]+'</td><td style="text-align:center;">'+p['value'][3]+'</td><td style="text-align:center;">'+p['quantity'][4]+'</td><td style="text-align:center;">'+p['value'][4]+'</td><td style="text-align:center;">'+p['total_qty']+'</td><td style="text-align:center;">'+p['total_value']+'</td></tr>');
                    });
            })
        },

        renderTableWithLocations: function(locations){
            var self = this;
            self.locations = locations
        },

        onClickStartMenuItem: function(ev){
            if (ev.currentTarget.dataset.id == 'custom_date'){
                if(!this.custom_date){
                    this.custom_picker_from = new datepicker.DateWidget(this);
                    this.custom_interval = document.getElementById('custom_interval').value
                    this.apply_button = '<button style="font-size:9px;" class="btn btn-primary" id="apply_custom_date">Apply</button>';
                    this.custom_picker_from.appendTo(this.$("#custom_date_from"));
                    this.$("#custom_date_from").append(this.custom_picker_from);
                    this.$("#apply_btn").empty();
                    this.$("#apply_btn").append(this.apply_button);
                    this.custom_date = true;
                }
            }else {
                this.custom_date = false;
                if(this.custom_picker_from){
                    this.custom_picker_from.destroy();
                    this.custom_interval.destroy();
                    this.custom_location.destroy();
                }
            }
        },

        onChangeLocation: function(ev){
            var self = this;
            var selected = [];
            for (var option of document.getElementById('select_location').options) {
            if (option.selected) {
                selected.push(option.value + ',');
               }
            }
            self.custom_location = self.$("#location_res").append(selected)
        },

        onChangeCustomDate: function(ev){
            var self = this;

            if (ev.currentTarget.dataset.id == 'custom_date'){
                if(this.custom_date){
                    this.custom_picker_from = new datepicker.DateWidget(this);
                    this.custom_date = true;
                }
            }else {
                this.custom_date = false;
                if(this.custom_picker_from){
                    this.custom_picker_from.destroy();
                    this.custom_location.empty();
                }

                this.FunctionRender();
            }

            var from = self.custom_picker_from.$input.val().replace(/(\d\d)\/(\d\d)\/(\d{4})/, "$3-$1-$2");
            if (from){
                self.custom_picker_from = from;
                self.custom_interval = self.custom_interval;
                self.custom_location = self.custom_location;
                self.FunctionRender();
            }
        },

        renderElement: function () {
            this._super();
            var self = this;
            rpc.query({
                    model: 'stock.ageing.dynamic',
                    method: 'get_all_locations',
                    args: [,],
                }).then(function(result) {
                    self.locations = result
                    var $content = $(QWeb.render("stock_ageing_temp", {locations: result}));
                    self.$el.html($content);
                    if(self.interval){
                        var line_count = 0;
                        self.$("#ageing_table_thead").empty();
                        self.$("#ageing_table_thead").append('<tr><th style="width: 11%;text-align: left;color: var(--navy);"><b>PART NUMBER</b></th><th class="col-3" style="text-align: left;color: var(--navy);"><b>PRODUCT</b></th><th style="text-align: left;color: var(--navy);"><b>LOCATION</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[0]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[0]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[1]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[1]+'(value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[2]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[2]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[3]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[3]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[4]+'</b></th><th style="text-align: center;color: var(--navy);"><b>'+self.interval[4]+'(Value)</b></th><th style="text-align: center;color: var(--navy);"><b>TOTAL QTY</b></th><th style="text-align: center;color: var(--navy);"><b>TOTAL VALUE</b></th></tr>')
                        _.forEach(self.products, function(p) {
                            line_count++;
                            p['value'] = p['value'].map(value => parseFloat(value).toFixed(2));
                            p['total_value'] = parseFloat(p['total_value']).toFixed(2);
                            self.$('#ageing_table_tbody').append('<tr><td style="width: 11%;text-align:left;">'+p['code']+'</td><td class="col-3" style="text-align:left;">'+p['product']+'</td><td style="text-align:left;">'+p['location']+'</td><td style="text-align:center;">'+p['quantity'][0]+'</td><td style="text-align:center;">'+p['value'][0]+'</td><td style="text-align:center;">'+p['quantity'][1]+'</td><td style="text-align:center;">'+p['value'][1]+'</td><td style="text-align:center;">'+p['quantity'][2]+'</td><td style="text-align:center;">'+p['value'][2]+'</td><td style="text-align:center;">'+p['quantity'][3]+'</td><td style="text-align:center;">'+p['value'][3]+'</td><td style="text-align:center;">'+p['quantity'][4]+'</td><td style="text-align:center;">'+p['value'][4]+'</td><td style="text-align:center;">'+p['total_qty']+'</td><td style="text-align:center;">'+p['total_value']+'</td></tr>');
                        });
                    }
                   self.renderTableWithLocations(self.locations)

                })
            return ;
        },
    });
    core.action_registry.add("report_stock_ageing", StockAgeingDynamic);
    return StockAgeingDynamic;
});