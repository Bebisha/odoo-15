odoo.define('action_systray.actionSystray', function(require) {
"use strict";

var SystrayMenu = require('web.SystrayMenu');
var Widget = require('web.Widget');


var actionSystray = Widget.extend({
    template: 'actionSystray',
    events: {
        'click #action_systray_search': '_gotoAction',
    },

    _gotoAction: function (ev) {
        this.do_action('kg_oki_quick_search.quick_search_action2', {
            clear_breadcrumbs: true,
        });
    },

});

SystrayMenu.Items.push(actionSystray);

return actionSystray;

});