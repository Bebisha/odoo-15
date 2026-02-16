odoo.define("kg_website.home",function(require){
"use strict"

var publicWidget = require('web.public.widget');
var core = require('web.core');
var _t = core._t;
var qweb = core.qweb
var loadOnce = 0;
var rpc = require('web.rpc');

publicWidget.registry.KgHomePage = publicWidget.Widget.extend({
    selector: ".kg_home_page",
    events:{
    'mouseover .main-title-row': "_changeBGMainBannerTitle",
    'mouseover .kg-card, mouseover .kg-card-body, mouseover .card-content, mouseover .card-title': "_changeBGMainBanner",
    'mouseout .kg-card, mouseout .kg-card-body, mouseout .card-content, mouseout .card-title': "_changeBGMainBannerOut",
    'mouseover .kg-btn-content': "_ChangeBGStarHover",
    'mouseover .kg-magnetic-item-bg': "_ChangeBGStarHover",
    'mouseout .kg-btn-content' : "_ChangeBGStarOut",
    'mouseout .kg-magnetic-item-bg' : "_ChangeBGStarOut",
},

    _changeBGMainBannerTitle: function(ev){
        const imgURL = "/kg_website/static/src/img/home/mainBG.jpg";
        const kgHomeMainBanner = $('.kgHomeMainBanner');
        kgHomeMainBanner.css({"background-image":"linear-gradient(rgba(0, 0, 0, 0.5), rgba(0, 0, 0, 0.5)),url("+imgURL+")"});

    },

    _changeBGMainBanner: function(ev){
        const cardElement = $(ev.target).closest('.kg-card');
        const imgURL = cardElement.attr('data-src');
        const kgHomeMainBanner = $('.kgHomeMainBanner');
        if (imgURL){
            if (!$(ev.target).hasClass('kg-card-text')) {
                const cardBodyText = cardElement.find('.kg-card-text');
                cardBodyText.fadeIn('slow');
            }
            kgHomeMainBanner.css({"background-image":"linear-gradient(rgba(0, 0, 0, 0.5), rgba(0, 0, 0, 0.5)),url("+imgURL+")"});
        }
    },

    _changeBGMainBannerOut: function(ev){
        const cardBody = ev.target;
        const imgURL = cardBody.getAttribute('data-src');
        if (imgURL){
            var cardBodyText = cardBody.getElementsByClassName("kg-card-text")[0];
            $(cardBodyText).fadeOut();
        }
    },

    _ChangeBGStarHover: function(ev){
        $('.magnetic-item').addClass('active');
    },

    _ChangeBGStarOut: function(ev){
        $('.magnetic-item').removeClass('active');
    },


//    _counterNumbers: function(){
//        let counter = 1000;
//        let upto = document.getElementById("counter").value();
//        let count = document.getElementById("counter");
//            count.innerHTML = ++upto;
//            if (counter === 1000) {
//                clearInterval(counts);
//            }
//    },

});
});