odoo.define("kg_website.products",function(require){
"use strict"

var publicWidget = require('web.public.widget');
var core = require('web.core');
var _t = core._t;
var qweb = core.qweb
var loadOnce = 0;
var rpc = require('web.rpc');

publicWidget.registry.KgProductPage = publicWidget.Widget.extend({
    selector: ".kg_product_page",
    events: {
        'mouseenter .hover-div-pro1' : "_HoverImgDiv1",
        'mouseleave .hover-div-pro1' : "_HoverImgDivOut1",
        'mouseenter .hover-div-pro2' : "_HoverImgDiv2",
        'mouseleave .hover-div-pro2' : "_HoverImgDivOut2",
    },

    _HoverImgDiv1: function(ev){
        $('.pro-hide-div1').fadeIn();
    },

    _HoverImgDivOut1: function(ev){
        $('.pro-hide-div1').fadeOut();
    },

    _HoverImgDiv2: function(ev){
        $('.pro-hide-div2').fadeIn();
    },

    _HoverImgDivOut2: function(ev){
        $('.pro-hide-div2').fadeOut();
    },


});
});