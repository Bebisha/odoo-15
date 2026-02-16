
// Magnetic Effect

var hoverMouse = function($el) {
  $el.each(function() {
    var $self = $(this);
    var hover = false;
    var offsetHoverMax = $self.attr("offset-hover-max") || 0.2;
    var offsetHoverMin = $self.attr("offset-hover-min") || 0.2;

    var attachEventsListener = function() {
      $(window).on("mousemove", function(e) {
        //
        var hoverArea = hover ? offsetHoverMax : offsetHoverMin;

        // cursor
        var cursor = {
          x: e.clientX,
          y: e.clientY - $(window).scrollTop()
        };

        // size
        var width = $self.outerWidth();
        var height = $self.outerHeight();

        // position
        var offset = $self.offset();
        var elPos = {
          x: offset.left + width / 2,
          y: offset.top + height / 2
        };

        // comparaison
        var x = cursor.x - elPos.x;
        var y = cursor.y - elPos.y;

        // dist
        var dist = Math.sqrt(x * x + y * y);

        // mutex hover
        var mutHover = false;

        // anim
        if (dist < width * hoverArea) {
          mutHover = true;
          if (!hover) {
            hover = true;
          }
          onHover(x, y);
        }

        // reset
        if (!mutHover && hover) {
          onLeave();
          hover = false;
        }
      });
    };

    var onHover = function(x, y) {
      TweenMax.to($self, 0.4, {
        x: x * 0.8,
        y: y * 0.8,
        //scale: .9,
        rotation: x * 0.05,
        ease: Power2.easeOut
      });
    };
    var onLeave = function() {
      TweenMax.to($self, 0.7, {
        x: 0,
        y: 0,
        scale: 1,
        rotation: 0,
        ease: Elastic.easeOut.config(1.2, 0.4)
      });
    };

    attachEventsListener();
  });
};

hoverMouse($('.kg-magnetic-wrap'));

// Animated Numbers

// Define the options for the Intersection Observer
const options = {
    root: null, // Use the viewport as the root
    rootMargin: '0px', // No margin
    threshold: 0.5 // Trigger when 50% of the target is visible
};

// Callback function to be executed when the target element intersects with the root
const callback = (entries, observer) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            // Start spinning the counters when the target element is intersecting
            const counters = entry.target.querySelectorAll('.spinning-counter');
            const speed = 100000; // Speed of animation

            counters.forEach(counter => {
                const animate = () => {
                    const value = +counter.getAttribute('value');
                    const data = +counter.innerText;

                    const time = value / speed;
                    if (data < value) {
                        counter.innerText = Math.ceil(data + time);
                        setTimeout(animate, 1);
                    } else {
                        counter.innerText = value;
                    }
                }

                animate(); // Start animation
            });

            // Stop observing once the counters have started spinning
            observer.unobserve(entry.target);
        }
    });
};

// Create a new Intersection Observer with the callback function and options
const observer = new IntersectionObserver(callback, options);

// Specify the target element to observe
const target = document.querySelector('.kg-counter-and-about-img');

// Start observing the target element
if (target){
observer.observe(target);
}



class TextAnimator {
    constructor(selector, options) {
        this.text = document.querySelector(selector);
        this.strText = this.text.textContent.trim();
        this.splitText = this.strText.split("");
        this.text.textContent = "";
        this.options = options || {};
        this.margin = this.options.margin || '0px';
        this.delay = this.options.delay || 0;
        this.class = this.options.class || 'text-span';
    }

    animate() {
        for (let i = 0; i < this.splitText.length; i++) {
            if (this.splitText[i] === " ") {
                this.text.innerHTML += "&nbsp;";
            } else {
                this.text.innerHTML += "<span class='"+ this.class + "' style='margin-right:" + this.margin + ";animation-delay:" + (i * this.delay) + "ms;'><span class='fade-in' style='animation-delay:" + (i * this.delay) + "ms;'>" + this.splitText[i] + "</span></span>";
            }
        }
    }

}
if($('.kg-animated-main-text')[0]){
const animator = new TextAnimator('.kg-animated-main-text', {
    margin: '5px',
    delay: 50,
    class: "text-blob__letter"
});
animator.animate();
}





// Loop in marguee

//if($('ul.marquee-item-list-1 li')){
//var elements = $('ul.marquee-item-list-1 li').length;
//for(var i=0;i < elements; i++){
// $(".marquee-item-list-1").clone().prependTo( ".marquee-block-1" );
//};
//var liEle = [];
//var liEle = $(".marquee-item-list-1 li");
//}
//
//if($('ul.marquee-item-list-2 li')){
//var elements = $('ul.marquee-item-list-2 li').length;
//for(var i=0;i < elements; i++){
// $(".marquee-item-list-2").clone().prependTo( ".marquee-block-2" );
//};
//var liEle = [];
//var liEle = $(".marquee-item-list-2 li");
//}
