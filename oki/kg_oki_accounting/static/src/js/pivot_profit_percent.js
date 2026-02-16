///** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { PivotModel } from "@web/views/pivot/pivot_model";


patch(PivotModel.prototype, "PivotModelInh", {
    getTable() {
        const headers = this._getTableHeaders();
        var rows = this._getTableRows(this.data.rowGroupTree, headers[headers.length - 1])
        rows.forEach(function(row) {
            var profit = 0.00
            var total_cost = 0.00
            var flag = 0
            var rowcnt = 0
            var profit_row = 0
            row['subGroupMeasurements'].forEach(function(sub_grp_row) {
                if(sub_grp_row['measure'] == 'profit')
                {
                    profit = sub_grp_row['value']
                }
                if(sub_grp_row['measure'] == 'total_cost')
                {
                    total_cost = sub_grp_row['value']
                }
                if(sub_grp_row['measure'] == 'pofit_per')
                {
                    profit_row = rowcnt
                    flag = 1
                }
                rowcnt += 1
            });
            if(flag == 1 && total_cost != 0 && profit != 0)
            {
                row['subGroupMeasurements'][profit_row]['value'] = (profit / total_cost)*100
            }

        });
        return {
            headers: headers,
            rows: rows,
        };
    }

});