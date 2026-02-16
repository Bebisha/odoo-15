/** @odoo-module **/
const ActionMenus = require('web.ActionMenus');
import { patch } from "@web/core/utils/patch";
patch(ActionMenus.prototype, "ActionMenusInh", {
           // Override the method
        async _setPrintItems(props) {
            const printActions = props.items.print || [];
            // Create printItems excluding "Invoices"
            var excludedNames = []
            if (props.context.default_move_type == "out_invoice")
            {
                excludedNames = ["Invoices", "Invoices without Payment", "Tax Credit Note","Print Journal Entries"];
            }
            else if (props.context.default_move_type == "in_invoice")
            {
                excludedNames = ["Dot matrix","Tax Invoice","Tax Credit Note", "Print Journal Entries", "Invoice And DO","Tax Invoice And DO"];
            }
            else if (props.context.default_move_type == "out_refund")
            {
                excludedNames = ["Dot matrix","Tax Invoice", "Print Journal Entries", "Invoice And DO","Tax Invoice And DO","Invoices", "Invoices without Payment"];
            }
            else if (props.context.default_move_type == "in_refund")
            {
                excludedNames = ["Dot matrix","Tax Invoice","Tax Credit Note", "Print Journal Entries", "Invoice And DO","Tax Invoice And DO"];
            }
            else if (props.context.default_move_type == "entry")
            {
                excludedNames = ["Dot matrix","Tax Invoice","Tax Credit Note", "Invoice And DO","Tax Invoice And DO","Invoices", "Invoices without Payment"];
            }
            const printItems = printActions
                .filter(action => !excludedNames.includes(action.name)) // Filter out "Invoices"
                .map(action => ({
                    action,
                    description: action.name,
                    key: action.id
                }));
//                console.log("printItems--->>",printItems)
                return printItems;
                }
});



//        // Override the method
//        async _setPrintItems(props) {
//            const printActions = props.items.print || [];
//            alert("Custom print action triggered");
//            console.log("-----------------prop", props.context.default_move_type);
//            console.log("-------------action print", printActions);
//
//            // Create printItems excluding "Invoices"
//            const printItems = printActions
//                .filter(action => action.name !== "Invoices") // Filter out "Invoices"
//                .map(action => ({
//                    action,
//                    description: action.name,
//                    key: action.id
//                }));
//
//            return printItems; // Return the modified print items
//        }