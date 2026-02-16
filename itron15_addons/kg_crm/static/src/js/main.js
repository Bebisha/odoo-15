/** @odoo-module **/

var relational_fields = require('web.relational_fields');
import { patch } from 'web.utils';

patch(relational_fields.KanbanFieldMany2ManyTags.prototype, "KanbanFieldMany2ManyTags Patch",{

    _render: function () {
        var self = this;

        if (this.$el) {
            this.$el.empty().addClass('o_field_many2manytags o_kanban_tags');
        }

        _.each(this.value.data, function (m2m) {
            if (self.colorField in m2m.data && !m2m.data[self.colorField]) {
                // When a color field is specified and that color is the default
                // one, the kanban tag is not rendered.
                return;
            }

            $('<span>', {
                class: 'badge badge-pill dropdown o_tag_color_' + (m2m.data[self.colorField] || 0),
                text: m2m.data.display_name,
            })
            .prepend('<span>')
            .appendTo(self.$el);
        });
    },

});
