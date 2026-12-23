/*=== Javascript function indexing hear===========

1.counterUp ----------(Its use for counting number)
2.stickyHeader -------(header class sticky)
3.wowActive ----------( Waw js plugins activation)
4.swiperJs -----------(All swiper in this website hear)
5.salActive ----------(Sal animation for card and all text)
6.textChanger --------(Text flip for banner section)
7.timeLine -----------(History Time line)
8.datePicker ---------(On click date calender)
9.timePicker ---------(On click time picker)
10.timeLineStory -----(History page time line)
11.vedioActivation----(Vedio activation)
12.searchOption ------(search open)
13.cartBarshow -------(Cart sode bar)
14.sideMenu ----------(Open side menu for desktop)
15.Back to top -------(back to top)
16.filterPrice -------(Price filtering)

==================================================*/

(function ($) {
    'use strict';
    var rtsJs = {
        m: function (e) {
            rtsJs.d();
            rtsJs.methods();
        },
        d: function (e) {
            this._window = $(window),
            this._document = $(document),
            this._body = $('body'),
            this._html = $('html')
        },
        methods: function (e) {
            rtsJs.preloader();
            rtsJs.stickyHeader();
            rtsJs.backToTopInit();
            rtsJs.swiperActivation();
            rtsJs.cartNumberIncDec();
            rtsJs.countDown();
            // rtsJs.zoonImage();
            rtsJs.modalpopupCard();
            rtsJs.filter();
            rtsJs.counterUp();
            rtsJs.niceSelect();
            rtsJs.stickySidebar();
            rtsJs.sideMenu();
            rtsJs.searchOption();
            rtsJs.menuCurrentLink();
            rtsJs.modalOver();
            rtsJs.darklightSwitcher();
        },

        preloader: function(e){
          $(window).on('load', function () {
            $("#rts__preloader").delay(0).fadeOut(1000);
          })
          $(window).on('load', function () {
            $("#weiboo-load").delay(0).fadeOut(1000);
          })
        },
        
        // sticky Header Activation
        stickyHeader: function (e) {
          $(window).scroll(function () {
              if ($(this).scrollTop() > 150) {
                  $('.header--sticky').addClass('sticky')
              } else {
                  $('.header--sticky').removeClass('sticky')
              }
          })
        },

        // backto Top Area Start
        backToTopInit: function () {
          $(document).ready(function(){
          "use strict";
      
          var progressPath = document.querySelector('.progress-wrap path');

          if (!progressPath) {
              return;
          }

          var pathLength = progressPath.getTotalLength();
          progressPath.style.transition = progressPath.style.WebkitTransition = 'none';
          progressPath.style.strokeDasharray = pathLength + ' ' + pathLength;
          progressPath.style.strokeDashoffset = pathLength;
          progressPath.getBoundingClientRect();
          progressPath.style.transition = progressPath.style.WebkitTransition = 'stroke-dashoffset 10ms linear';		
          var updateProgress = function () {
            var scroll = $(window).scrollTop();
            var height = $(document).height() - $(window).height();
            var progress = pathLength - (scroll * pathLength / height);
            progressPath.style.strokeDashoffset = progress;
          }
          updateProgress();
          $(window).scroll(updateProgress);	
          var offset = 150;
          var duration = 500;
          jQuery(window).on('scroll', function() {
            if (jQuery(this).scrollTop() > offset) {
              jQuery('.progress-wrap').addClass('active-progress');
            } else {
              jQuery('.progress-wrap').removeClass('active-progress');
            }
          });				
          jQuery('.progress-wrap').on('click', function(event) {
            event.preventDefault();
            jQuery('html, body').animate({scrollTop: 0}, duration);
            return false;
          })
          
          
        });
  
        },


        swiperActivation: function(){
          $(document).ready(function(){
            let defaults = {
              spaceBetween: 30,
              slidesPerView: 2
            };
            // call init function
            initSwipers(defaults);
            
            function initSwipers(defaults = {}, selector = ".swiper-data") {
              let swipers = document.querySelectorAll(selector);
              swipers.forEach((swiper) => {
                // get options
                let optionsData = swiper.dataset.swiper
                  ? JSON.parse(swiper.dataset.swiper)
                  : {};
                // combine defaults and custom options
                let options = {
                  ...defaults,
                  ...optionsData
                };
            
                //console.log(options);
                // init
                new Swiper(swiper, options);
              });
            }
            
          })

          $(document).ready(function () {

            var sliderThumbnail = new Swiper(".slider-thumbnail", {
              spaceBetween: 20,
              slidesPerView: 3,
              freeMode: true,
              watchSlidesVisibility: true,
              watchSlidesProgress: true,
              breakpoints: {
                991: {
                  spaceBetween: 30,
                },
                320: {
                  spaceBetween: 15,
                }
              },
            });
    
            var swiper = new Swiper(".swiper-container-h12", {
              thumbs: {
                swiper: sliderThumbnail,
              },
            });
    
          });

        },


        cartNumberIncDec: function(){
          $(document).ready(function(){
            
            $(function () {
              $(".button").not(".product-plus, .product-minus").on("click", function () {
                var $button = $(this);
                var $parent = $button.parents('.quantity-edit');
                var oldValue = $parent.find('.input').val();
          
                if ($button.text() == "+") {
                  var newVal = parseFloat(oldValue) + 1;
                } else {
                  // Don't allow decrementing below zero
                  if (oldValue > 1) {
                    var newVal = parseFloat(oldValue) - 1;
                  } else {
                    newVal = 1;
                  }
                }
                $parent.find('a.add-to-cart').attr('data-quantity', newVal);
                $parent.find('.input').val(newVal);
              });
            });
          });
$(".coupon-click:not(.gift-card-click)").on('click', function () {
    $(this).parents('.coupon-input-area-1')
           .find(".coupon-input-area")
           .toggleClass('show');
});
        //   $(".coupon-click").on('click', function (){
        //     $(this).parents('.coupon-input-area-1').find(".coupon-input-area").toggleClass('show');
        //   });

          $('.close-c1').on('click', function () {
            $('.close-c1'),$(this).parents( '.cart-item-1' ).addClass('deactive');
          });
        
        },

        countDown: function(){
          $(function() {
            countDown.init();
            updateCountdowns();
            setInterval(updateCountdowns, 1000);
          
            function updateCountdowns() {
              countDown.validElements.forEach((element, i) => {
                countDown.changeTime(element, countDown.endDate[i], i);
              });
            }
          });
          
          const countDown = {
            endDate: [],
            validElements: [],
            display: [],
            initialHeight: undefined,
            initialInnerDivMarginTop: undefined,
            originalBorderTopStyle: undefined,
          
            init: function() {
              $('.countDown').each(function() {
                const regex_match = $(this).text().match(/([0-9]{1,2})\/([0-9]{1,2})\/([0-9]{4}) ([0-9]{2}):([0-9]{2}):([0-9]{2})/);
                if (!regex_match) return;
          
                const end = new Date(regex_match[3], regex_match[2] - 1, regex_match[1], regex_match[4], regex_match[5], regex_match[6]);
          
                if (end > new Date()) {
                  countDown.validElements.push($(this));
                  countDown.endDate.push(end);
                  countDown.changeTime($(this), end, countDown.validElements.length - 1);
                  $(this).html(countDown.display.next.map(item => `<div class='container'><div class='a'><div>${item}</div></div></div>`).join(''));
                } else {
                  // Display your message when the countdown expires
                  $(this).html("<p class='end'>Sorry, your session has expired.</p>");
                }
              });
            },
          
            reset: function(element) {
              // This function appears to be incomplete, as it currently doesn't do anything.
            },
          
            changeTime: function(element, endTime) {
              if (!endTime) return;
          
              const today = new Date();
              if (today.getTime() <= endTime.getTime()) {
                countDown.display = {
                  'last': this.calcTime(endTime.getTime() - today.getTime() + 1000),
                  'next': this.calcTime(endTime.getTime() - today.getTime())
                };
                countDown.display.next = countDown.display.next.map(item => item.toString().padStart(2, '0'));
                countDown.display.last = countDown.display.last.map(item => item.toString().padStart(2, '0'));
          
                element.find('div.container div.a div').each((index, div) => {
                  $(div).text(countDown.display.last[index]);
                });
          
                this.reset(element.find('div.container'));
              } else {
                element.html("<p class='end'>Sorry, your session has expired.</p>");
              }
            },
          
            calcTime: function(milliseconds) {
              const secondsTotal = Math.floor(milliseconds / 1000);
              const days = Math.floor(secondsTotal / 86400);
              const hours = Math.floor((secondsTotal % 86400) / 3600);
              const minutes = Math.floor((secondsTotal % 3600) / 60);
              const seconds = secondsTotal % 60;
              return [days, hours, minutes, seconds];
            }
          };
          
        },


        zoonImage: function(){
          $(document).ready(function(){
            function imageZoom(imgID, resultID) {
              var img, lens, result, cx, cy;
              img = document.getElementById(imgID);
              result = document.getElementById(resultID);
              /*create lens:*/
              lens = document.createElement("DIV");
              lens.setAttribute("class", "img-zoom-lens");
              /*insert lens:*/
              img.parentElement.insertBefore(lens, img);
              /*calculate the ratio between result DIV and lens:*/
              cx = result.offsetWidth / lens.offsetWidth;
              cy = result.offsetHeight / lens.offsetHeight;
              /*set background properties for the result DIV:*/
              result.style.backgroundImage = "url('" + img.src + "')";
              result.style.backgroundSize = (img.width * cx) + "px " + (img.height * cy) + "px";
              /*execute a function when someone moves the cursor over the image, or the lens:*/
              lens.addEventListener("mousemove", moveLens);
              img.addEventListener("mousemove", moveLens);
              /*and also for touch screens:*/
              lens.addEventListener("touchmove", moveLens);
              img.addEventListener("touchmove", moveLens);
              function moveLens(e) {
                var pos, x, y;
                /*prevent any other actions that may occur when moving over the image:*/
                e.preventDefault();
                /*get the cursor's x and y positions:*/
                pos = getCursorPos(e);
                /*calculate the position of the lens:*/
                x = pos.x - (lens.offsetWidth / 2);
                y = pos.y - (lens.offsetHeight / 2);
                /*prevent the lens from being positioned outside the image:*/
                if (x > img.width - lens.offsetWidth) {x = img.width - lens.offsetWidth;}
                if (x < 0) {x = 0;}
                if (y > img.height - lens.offsetHeight) {y = img.height - lens.offsetHeight;}
                if (y < 0) {y = 0;}
                /*set the position of the lens:*/
                lens.style.left = x + "px";
                lens.style.top = y + "px";
                /*display what the lens "sees":*/
                result.style.backgroundPosition = "-" + (x * cx) + "px -" + (y * cy) + "px";
              }
              function getCursorPos(e) {
                var a, x = 0, y = 0;
                e = e || window.event;
                /*get the x and y positions of the image:*/
                a = img.getBoundingClientRect();
                /*calculate the cursor's x and y coordinates, relative to the image:*/
                x = e.pageX - a.left;
                y = e.pageY - a.top;
                /*consider any page scrolling:*/
                x = x - window.pageXOffset;
                y = y - window.pageYOffset;
                return {x : x, y : y};
              }
            }
  
            imageZoom("myimage", "myresult");


          });
        },



        modalpopupCard: function(){
// ADD ADDRESS POPUP
$(document).off('click.addressPopup', '#addNewAddress');

$(document).on('click.addressPopup', '#addNewAddress', function () {

    $('#customerAddressForm')[0].reset();

    $('#address_id').val('');

    $('#addressModalTitle').text('Add New Address');

    // RESET BUTTON TEXT
    $('#customerAddressForm button[type="submit"] .btn-text')
        .text('Save Address');

    $('.address-popup-wrapper').addClass('popup');
    $('#anywhere-home').addClass('bgshow');
});


// CLOSE ADDRESS POPUP
$(document).off('click', '#closeAddressPopup');

$(document).on('click', '#closeAddressPopup', function () {

    $('.address-popup-wrapper').removeClass('popup');
    $('#anywhere-home').removeClass('bgshow');

});


// CLOSE WHEN CLICKING BACKGROUND
$(document).off('click', '#anywhere-home');

$(document).on('click', '#anywhere-home', function () {

    $('.address-popup-wrapper').removeClass('popup');
    $('#anywhere-home').removeClass('bgshow');

});
// GET DJANGO CSRF TOKEN
function getWishlistCsrfToken() {

    var cookieValue = null;

    if (document.cookie && document.cookie !== '') {

        var cookies = document.cookie.split(';');

        for (var i = 0; i < cookies.length; i++) {

            var cookie = cookies[i].trim();

            if (cookie.startsWith('csrftoken=')) {

                cookieValue = decodeURIComponent(
                    cookie.substring('csrftoken='.length)
                );

                break;
            }
        }
    }

    // Fallback from CSRF form input
    if (!cookieValue) {
        cookieValue = $('input[name="csrfmiddlewaretoken"]').first().val();
    }

    return cookieValue;
}


// SAVE / UPDATE CUSTOMER ADDRESS
$(document).off('submit.addressPopup', '#customerAddressForm');

$(document).on('submit.addressPopup', '#customerAddressForm', function (e) {

    e.preventDefault();

    var form = $(this);
    var submitButton = form.find('button[type="submit"]');

    // PREVENT MULTIPLE SUBMISSIONS
    if (submitButton.prop('disabled')) {
        return;
    }

    submitButton.prop('disabled', true);

    $.ajax({
      url: $('.address-popup-wrapper .rts-billing-details-area')
              .data('save-address-url'),

      type: 'POST',
      data: form.serialize(),
        headers: {
            'X-CSRFToken': getWishlistCsrfToken()
        },                
        success: function (response) {

            if (response.success) {

                var addr = response.address;

                var savedSelect = $('#saved_address');

                // CREATE / UPDATE OPTION
                var existingOption = savedSelect.find(
                    'option[value="' + addr.id + '"]'
                );

                var option = $('<option></option>')
                    .val(addr.id)
                    .text(
                        addr.address_type_display + ' - ' +
                        addr.full_name + ' | ' + addr.city
                    )
                    .attr('data-full-name', addr.full_name)
                    .attr('data-phone', addr.phone)
                    .attr('data-address', addr.address)
                    .attr('data-landmark', addr.landmark)
                    .attr('data-city', addr.city)
                    .attr('data-state', addr.state)
                    .attr('data-pincode', addr.pincode)
                    .attr('data-type', addr.address_type);

                if (existingOption.length) {
                    existingOption.replaceWith(option);
                } else {
                    savedSelect.append(option);
                }

                // SELECT SAVED / UPDATED ADDRESS
                savedSelect.val(String(addr.id));

                // REFRESH EKOMART NICE SELECT
                savedSelect.niceSelect('update');

                // TRIGGER CHANGE EVENT
                savedSelect.trigger('change');

                // HIDE NO ADDRESS MESSAGE
                $('.no-saved-address').hide();

                // CLOSE POPUP
                $('.address-popup-wrapper').removeClass('popup');
                $('#anywhere-home').removeClass('bgshow');

                submitButton.prop('disabled', false);

                window.showWishlistNotification(response.message);

            } else {

                submitButton.prop('disabled', false);

                window.showWishlistNotification(
                    response.message || 'Unable to save address.'
                );
            }
        },

        error: function (xhr) {

            submitButton.prop('disabled', false);

            var message = 'Something went wrong. Please try again.';

            if (xhr.responseJSON && xhr.responseJSON.message) {
                message = xhr.responseJSON.message;
            }

            window.showWishlistNotification(message);
        }
    });

});


// EDIT SELECTED ADDRESS
$(document).off('click.addressPopup', '#editSelectedAddress');

$(document).on('click.addressPopup', '#editSelectedAddress', function () {

    var selectedOption = $('#saved_address option:selected');

    if (!selectedOption.val()) {
        window.showWishlistNotification(
            'Please select an address to edit.'
        );
        return;
    }

    // FILL POPUP FIELDS
    $('#address_id').val(selectedOption.val());

    $('#address_full_name').val(selectedOption.attr('data-full-name'));
    $('#address_phone').val(selectedOption.attr('data-phone'));
    $('#address_street').val(selectedOption.attr('data-address'));
    $('#address_landmark').val(selectedOption.attr('data-landmark'));
    $('#address_city').val(selectedOption.attr('data-city'));
    $('#address_state').val(selectedOption.attr('data-state'));
    $('#address_pincode').val(selectedOption.attr('data-pincode'));

    // SET ADDRESS TYPE
    $('#address_type').val(selectedOption.attr('data-type'));

    // REFRESH NICE SELECT DISPLAY
    $('#address_type').niceSelect('update');

    // UPDATE POPUP TITLE AND BUTTON
    $('#addressModalTitle').text('Edit Address');

    $('#customerAddressForm button[type="submit"] .btn-text')
        .text('Update Address');

    // OPEN POPUP
    $('.address-popup-wrapper').addClass('popup');
    $('#anywhere-home').addClass('bgshow');

});


          // WISHLIST SUCCESS NOTIFICATION
window.showWishlistNotification = function(message) {

    var notification = $(".successfully-addedin-wishlist");

    notification.find("p").text(message);

    notification.stop(true, true).show(500);

    $("#anywhere-home").addClass("bgshow");

    clearTimeout(window.wishlistNotificationTimer);

    window.wishlistNotificationTimer = setTimeout(function () {

        notification.hide(0);
        $("#anywhere-home").removeClass("bgshow");

    }, 2500);
};
            // Newsletter popup
              $(document).ready(function () {
                function showpanel() {
                  $(".anywere-home").addClass("bgshow");
                  $(".rts-newsletter-popup").addClass("popup");
                }
                setTimeout(showpanel, 4000)
              });

              $(".anywere-home").on('click', function () {
                $(".rts-newsletter-popup").removeClass("popup")
                $(".anywere-home").removeClass("bgshow")
              });
              $(".newsletter-close-btn").on('click', function () {
                $(".rts-newsletter-popup").removeClass("popup")
                $(".anywere-home").removeClass("bgshow")
              });
// ADD / REMOVE ITEM FROM PRODUCT & SERVICE CARDS
$(document).off('click', '.wishlist-btn');

$(document).on('click', '.wishlist-btn', function (e) {

    e.preventDefault();
    e.stopPropagation();

    var button = $(this);

    var itemType = button.attr('data-item-type');
    var itemId = button.attr('data-item-id');

    if (!itemType || !itemId) return;

    if (button.data('wishlist-loading')) return;

    button.data('wishlist-loading', true);

    $.ajax({

        url: '/wishlist/toggle/',
        type: 'POST',
        dataType: 'json',

        headers: {
            'X-CSRFToken': getWishlistCsrfToken()
        },

        data: {
            item_type: itemType,
            item_id: itemId,
            next: window.location.pathname + window.location.search
        },

        success: function (data) {
          
            console.log('Wishlist Response:', data);

            if (!data.success) return;
              $('.btn-border-only.wishlist .number').text(data.wishlist_count);
            // UPDATE HEART ICONS
            $('.wishlist-btn').filter(function () {

                return $(this).attr('data-item-type') === itemType &&
                       $(this).attr('data-item-id') === String(itemId);

            }).each(function () {

                var icon = $(this).find('i');

                if (data.is_added) {

                    icon.removeClass('fa-light').addClass('fa-solid');

                    $(this).attr('title', 'Remove from Wishlist');

                } else {

                    icon.removeClass('fa-solid').addClass('fa-light');

                    $(this).attr('title', 'Add To Wishlist');

                }

            });

            // UPDATE NAVBAR COUNT
            $('.btn-border-only.wishlist .number').text(data.wishlist_count);

            // SHOW SUCCESS NOTIFICATION
            window.showWishlistNotification(data.message);

        },
error: function (xhr) {

    console.log('Wishlist Error:', xhr.status, xhr.responseText);

    if (xhr.status === 401) {

        pendingLoginAction = function () {

            // Trigger the same wishlist button again
            button.trigger('click');

        };

        const modalElement = document.getElementById('serviceLoginOverlay');

        bootstrap.Modal.getOrCreateInstance(modalElement).show();
    }

},
        // error: function (xhr) {

        //     console.log('Wishlist Error:', xhr.status, xhr.responseText);

        //     if (
        //         xhr.status === 401 &&
        //         xhr.responseJSON &&
        //         xhr.responseJSON.login_url
        //     ) {
        //         window.location.href = xhr.responseJSON.login_url;
        //     }

        // },

        complete: function () {

            button.data('wishlist-loading', false);

        }

    });

});

window.showStockError = function(message) {

    var notification = $(".successfully-addedin-wishlist");

    notification.find("p").text(message);

    notification.stop(true, true).show(500);

    $("#anywhere-home").addClass("bgshow");

    clearTimeout(window.stockNotificationTimer);

    window.stockNotificationTimer = setTimeout(function () {

        notification.hide(0);
        $("#anywhere-home").removeClass("bgshow");

    }, 2500);
};
// PRODUCT QUANTITY PLUS / MINUS
$(document).off('click.productQty');

$(document).on('click.productQty', '.product-plus, .product-minus', function (e) {

    e.preventDefault();
    e.stopImmediatePropagation();

    var button = $(this);
    var input = button.closest('.quantity-edit').find('.product-quantity');

    if (!input.length) return;

    var quantity = parseInt(input.val()) || 1;
    var stock = parseInt(input.attr('data-stock')) || 0;

    if (button.hasClass('product-minus')) {

        if (quantity <= 1) return;
        quantity = quantity - 1;

    } else {

        if (quantity >= stock) {
              window.showStockError(
                  'Only ' + stock + ' items are available in stock.'
              );
            return;
        }

        quantity = quantity + 1;
    }

    input.val(quantity).trigger('change');
    updateProductSubtotal(input);

});

// CART QUANTITY UPDATE
$(document).off('change', '.cart-quantity');

$(document).on('change', '.cart-quantity', function () {

    var input = $(this);
    var productId = input.attr('data-item-id');
    var quantity = parseInt(input.val(), 10) || 1;

    if (quantity < 1) {
        quantity = 1;
        input.val(quantity);
    }

    $.ajax({

        url: '/cart/add/',
        type: 'POST',
        dataType: 'json',

        headers: {
            'X-CSRFToken': getWishlistCsrfToken()
        },

        data: {
            product_id: productId,
            quantity: quantity,
            action: 'update'
        },

        success: function (data) {

            if (data.success) {

                input.val(data.quantity);

                var row = input.closest('.single-cart-area-list.main');

                row.find('.product-subtotal, .cart-subtotal').text(
                    '₹' + parseFloat(data.subtotal || 0).toFixed(2)
                );

                $('.cart-header-link > .number').text(data.cart_count);

                location.reload();

            } else {

                alert(data.message || 'Unable to update cart.');

            }

        },

        error: function (xhr) {

            var response = xhr.responseJSON;

            console.log('Cart Update Error:', xhr.status, response);

            alert(
                response && response.message
                    ? response.message
                    : 'Unable to update cart quantity.'
            );

        }

    });

});


// PRODUCT SUBTOTAL (CART + WISHLIST)
function updateProductSubtotal(input) {

    var row = input.closest('.single-cart-area-list.main');

    if (!row.length) {
        row = input.closest('.item-parent');
    }

    if (!row.length) {
        row = input.closest('.single-shopping-card-one');
    }

    var quantity = parseInt(input.val(), 10) || 1;
    var price = parseFloat(input.attr('data-price')) || 0;

    var subtotal = quantity * price;

    row.find('.product-subtotal').text(
        '₹' + subtotal.toFixed(2)
    );

}


// UPDATE SUBTOTAL WHEN QUANTITY CHANGES
$(document).off('input.productSubtotal change.productSubtotal', '.product-quantity');

$(document).on('input.productSubtotal change.productSubtotal', '.product-quantity', function () {

    updateProductSubtotal($(this));

});

// REMOVE ITEM FROM WISHLIST
$(document).on('click', '.wishlist-remove-btn', function (e) {

    e.preventDefault();

    var button = $(this);
    var itemType = button.attr('data-item-type');
    var itemId = button.attr('data-item-id');

    $.ajax({

        url: '/wishlist/toggle/',
        type: 'POST',

        headers: {
            'X-CSRFToken': getWishlistCsrfToken()
        },

        dataType: 'json',

        data: {
            item_type: itemType,
            item_id: itemId,
            next: window.location.pathname
        },

        success: function (data) {

            if (data.success && !data.is_added) {

                // REMOVE ROW
                button.closest('.single-cart-area-list.main').fadeOut(300, function () {

                    $(this).remove();

                    // CHECK REMAINING ITEMS
                    var productCount = $('#wishlist-products-list .single-cart-area-list.main').length;

                    var serviceCount = $('#wishlist-services-list .single-cart-area-list.main').length;

                    if (productCount === 0) {
                        $('#wishlist-products-list').closest('.col-lg-12').find('h4').first().hide();
                        $('#wishlist-products-list').hide();
                    }

                    if (serviceCount === 0) {
                        $('#wishlist-services-list').hide();
                    }

                    if (productCount === 0 && serviceCount === 0) {
                        location.reload();
                    }

                });

                showWishlistNotification(data.message);

            }

        },

        error: function (xhr) {
            console.log('Wishlist Remove Error:', xhr.responseText);
        }

    });

});

function updateHeaderCart(data) {

    var itemsHtml = '';

    if (data.cart_items && data.cart_items.length > 0) {

        data.cart_items.forEach(function (item) {

            var imageHtml = item.image
                ? '<img src="' + item.image + '" alt="' + $('<div>').text(item.name).html() + '">'
                : '';

            itemsHtml += `
                <div class="cart-item-1 border-top"
                     id="header-cart-product-${item.id}">

                    <div class="img-name">
                        <div class="thumbanil">
                            ${imageHtml}
                        </div>

                        <div class="details">
                            <a href="#">
                                <h5 class="title">${$('<div>').text(item.name).html()}</h5>
                            </a>

                            <div class="number">
                                ${item.quantity}
                                <i class="fa-regular fa-x"></i>
                                <span>₹${parseFloat(item.subtotal).toFixed(2)}</span>
                            </div>
                        </div>
                    </div>

                    <div class="close-c1 cart-remove-btn"
                         data-item-type="product"
                         data-item-id="${item.id}">
                        <i class="fa-regular fa-x"></i>
                    </div>
                </div>
            `;
        });

    } else {

        itemsHtml = `
            <div class="cart-item-1 border-top">
                <div class="details">
                    <h5 class="title">Your cart is empty.</h5>
                </div>
            </div>
        `;
    }

    $('#header-cart-items').html(itemsHtml);

    $('.cart-header-link > .number').text(data.cart_count);

    $('#header-cart-heading').text(
        'Shopping Cart (' + data.cart_count + ')'
    );

    $('#header-cart-total').text(
        '₹' + parseFloat(data.cart_total || 0).toFixed(2)
    );
}

// ADD PRODUCT TO CART
$(document).off('click', '.add-to-cart-btn');

$(document).on('click', '.add-to-cart-btn', function (e) {

    e.preventDefault();
    e.stopPropagation();

    var button = $(this);
    var productId = button.attr('data-product-id');

    // GET QUANTITY INPUT
    var quantityInput;

    // PRODUCT DETAIL MAIN PRODUCT
    var productDetails = button.closest('.rts-product-details-section');

    if (productDetails.length) {

        quantityInput = productDetails
            .find('.product-bottom-action .quantity-edit .product-quantity')
            .first();

    }

    // SHOP / RELATED PRODUCTS
    if (!quantityInput || !quantityInput.length) {

        var card = button.closest('.item-parent');

        if (!card.length) {
            card = button.closest('.single-shopping-card-one');
        }

        quantityInput = card
            .find('.quantity-edit .product-quantity')
            .first();
    }

    var quantity = parseInt(quantityInput.val(), 10) || 1;
    console.log("Product ID:", productId);
    console.log("Quantity Input Found:", quantityInput.length);
    console.log("Selected Quantity:", quantityInput.val());
    console.log("Final Cart Quantity:", quantity);

    if (!productId || button.data('cart-loading')) {
        return;
    }

    button.data('cart-loading', true);

    $.ajax({

        url: '/cart/add/',
        type: 'POST',
        dataType: 'json',

        headers: {
            'X-CSRFToken': getWishlistCsrfToken(),
            'X-Requested-With': 'XMLHttpRequest'
        },

        data: {
            product_id: productId,
            quantity: quantity,
            offer_source: button.attr('data-offer-source') || '',
            offer_id: button.attr('data-offer-id') || ''
        },

        
success: function (data) {

    console.log("CART BACKEND RESPONSE:", data);
    console.log("SAVED PRODUCT QUANTITY:", data.quantity);
    console.log("CART COUNT:", data.cart_count);

    if (data.success) {

        updateHeaderCart(data);

        if (typeof window.showWishlistNotification === 'function') {
            window.showWishlistNotification(data.message);
        }

    } else {

        if (typeof window.showWishlistNotification === 'function') {
            window.showWishlistNotification(
                data.message || 'Unable to add product to cart.'
            );
        }

    }

},


        error: function (xhr) {

            console.log('Cart Error:', xhr.status, xhr.responseText);

            if (xhr.status === 401) {

                window.pendingLoginAction = function () {
                    button.trigger('click');
                };

                openServiceLoginModal();

                return;
            }

            var message = 'Unable to add product to cart.';

            if (xhr.responseJSON && xhr.responseJSON.message) {
                message = xhr.responseJSON.message;
            }

            if (typeof window.showWishlistNotification === 'function') {
                window.showWishlistNotification(message);
            }

        },

        complete: function () {

            button.data('cart-loading', false);

        }

    });

});


// REMOVE PRODUCT FROM CART
$(document).off('click', '.cart-remove-btn');

$(document).on('click', '.cart-remove-btn', function (e) {
    e.preventDefault();
    e.stopPropagation();

    var button = $(this);
    var itemId = button.attr('data-item-id');

    if (!itemId || button.data('cart-loading')) return;

    button.data('cart-loading', true);

    $.ajax({
        url: '/cart/add/',
        type: 'POST',
        dataType: 'json',
        headers: {
            'X-CSRFToken': getWishlistCsrfToken()
        },
        data: {
            product_id: itemId,
            action: 'remove'
        },

        success: function (data) {
            if (!data.success) return;

            $('#cart-product-' + itemId).fadeOut(300, function () {
                $(this).remove();

                $('.btn-border-only.cart .number').text(data.cart_count);

                if ($('.single-cart-area-list.main.item-parent').length === 0) {
                    location.reload();
                }
            });

            // window.showWishlistNotification(data.message);
        },

        error: function (xhr) {
            console.log('Cart Remove Error:', xhr.responseText);
        },

        complete: function () {
            button.data('cart-loading', false);
        }
    });
});
// COMMON PRODUCT QUICK VIEW

$(document).on('click', '.product-details-popup-btn[data-product-id]', function (e) {

    e.preventDefault();

    var productId = $(this).attr('data-product-id');

    var modal = $('.product-details-popup-wrapper');

    // Fetch Product Details
    $.ajax({

        url: `/product-quick-view/${productId}/`,
        type: 'GET',

        success: function (data) {

            // BASIC DETAILS
            $('#quick-product-name').text(data.name);
            $('#quick-product-category').text(data.category);
            $('#quick-product-description').text(
                data.short_description || data.description
            );

            // PRICE
            $('#quick-product-price').text('₹' + data.price);

            $('#quick-product-old-price').text(
                data.compare_price ? '₹' + data.compare_price : ''
            );

            // STOCK
            $('#quick-product-stock').text(
                data.stock > 0 ? 'In Stock' : 'Out of Stock'
            );

            // IMAGE
            if (data.cover_image) {
                $('#quick-product-image').attr('src', data.cover_image);
                $('#quick-product-image-wrapper').css(
                    'background-image',
                    "url('" + data.cover_image + "')"
                );
            } else {
                $('#quick-product-image').attr('src', '');
                $('#quick-product-image-wrapper').css(
                    'background-image', 'none'
                );
            }

            // SKU
            $('#quick-product-sku').text(data.sku);

            // CATEGORY
            $('#quick-product-categories').text(
                data.category +
                (data.subcategory ? ', ' + data.subcategory : '')
            );

            // TAGS
            $('#quick-product-tags').text(data.tags);

            // OPEN MODAL
            modal.addClass('popup');
            $('#anywhere-home').addClass('bgshow');

        },

        error: function (xhr) {

            console.log('Product Quick View Error:', xhr.responseText);

        }

    });

});


// CLOSE PRODUCT QUICK VIEW
$(document).on('click', '.product-details-close-btn', function () {

    $('.product-details-popup-wrapper').removeClass('popup');

    $('#anywhere-home').removeClass('bgshow');

});


// CLOSE WHEN CLICKING OUTSIDE
$(document).on('click', '#anywhere-home', function () {

    $('.product-details-popup-wrapper').removeClass('popup');

});

              // Product details popup
              // $(".product-details-popup-btn").on('click', function () {
              //   $(".product-details-popup-wrapper").addClass("popup")
              //   $("#anywhere-home").addClass("bgshow");
              // });
              // $(".product-bottom-action .view-btn").on('click', function () {
              //   $(".product-details-popup-wrapper").addClass("popup");
              //   $("#anywhere-home").addClass("bgshow");
              // });
              // $(".product-details-popup-wrapper .cart-edit").on('click', function () {
              //   $(".product-details-popup-wrapper").addClass("popup");
              //   $("#anywhere-home").addClass("bgshow");
              // });

              // $(".product-details-close-btn").on('click', function () {
              //   $(".product-details-popup-wrapper").removeClass("popup");
              //   $("#anywhere-home").removeClass("bgshow");
              // });

$(".message-show-action:not(.wishlist-btn)").on('click', function () {
    $(".successfully-addedin-wishlist").show(500);
    $("#anywhere-home").addClass("bgshow");
});

$("#anywhere-home").on('click', function () {
    $(".successfully-addedin-wishlist").hide(0);
    $("#anywhere-home").removeClass("bgshow");
});

              $("#anywhere-home").on('click', function () {
                $(".product-details-popup-wrapper").removeClass("popup");
                $("#anywhere-home").removeClass("bgshow");
              });

            // $(document).on('click.quickView', '.product-details-popup-btn', function (e) {
            //     e.preventDefault();

            //     var card = $(this).closest('.single-shopping-card-one');
            //     var productId = $(this).attr('data-product-id');

            //     console.log("Product ID:", productId);
            //     console.log("Card found:", card.length);
            //     console.log("All popup wrappers:", $('.product-details-popup-wrapper').length);
            //     console.log("Popup inside card:", card.find('.product-details-popup-wrapper').length);

            //     var popup = $('.product-details-popup-wrapper[data-product-id="' + productId + '"]');

            //     console.log("Popup matching ID:", popup.length);
            // });

              // anywhere home

              $(document).ready(function () {
                function showpanel() {
                  $(".anywere-home").addClass("bgshow");
                  $(".rts-newsletter-popup").addClass("popup");
                }
                setTimeout(showpanel, 4000)
              });
            
              $(".anywere-home").on('click', function () {
                $(".rts-newsletter-popup").removeClass("popup");
                $(".anywere-home").removeClass("bgshow");
              });
              $(".newsletter-close-btn").on('click', function () {
                $(".rts-newsletter-popup").removeClass("popup")
                $(".anywere-home").removeClass("bgshow")
              });
            
              // Product details popup
              // $(".product-details-popup-btn").on('click', function () {
              //   $(".product-details-popup-wrapper").addClass("popup")
              //   $(".anywere").addClass("bgshow");
              // });
              // $(".product-bottom-action .view-btn").on('click', function () {
              //   $(".product-details-popup-wrapper").addClass("popup");
              //   $(".anywere").addClass("bgshow");
              // });
              // $(".product-details-popup-wrapper .cart-edit").on('click', function () {
              //   $(".product-details-popup-wrapper").addClass("popup");
              //   $(".anywere-home").addClass("bgshow");
              // });
            
              // $(".product-details-close-btn").on('click', function () {
              //   $(".product-details-popup-wrapper").removeClass("popup");
              //   $(".anywere").removeClass("bgshow");
              // });
              // $(".anywere").on('click', function () {
              //   $(".product-details-popup-wrapper").removeClass("popup");
              //   $(".anywere").removeClass("bgshow");
              // });


              $('.section-activation').on('click', function () {
                $('.section-activation'),$(this).parents( '.item-parent' ).addClass('deactive');
              });

          // Service Quick View
          $(document).on('click', '.product-details-popup-btn[data-service-id]', function (e) {

              e.preventDefault();

              var serviceId = $(this).attr('data-service-id');

              console.log("Service ID:", serviceId);

              $(".product-details-popup-wrapper").addClass("popup");
              $("#anywhere-home").addClass("bgshow");

              $.ajax({

                  url: `/service-quick-view/${serviceId}/`,
                  type: "GET",

                  success: function (data) {

                      console.log("Service Data:", data);

                      // BASIC DETAILS
                      $("#quick-service-name").text(data.name);
                      $("#quick-service-category").text(data.category);
                      $("#quick-service-description").text(data.description);

                      $("#quick-service-price").text("₹" + data.price);

                      $("#quick-service-old-price").text(
                          data.compare_price ? "₹" + data.compare_price : ""
                      );

                      $("#quick-service-duration").text(
                          data.duration + " " + data.duration_unit
                      );

                      $("#quick-service-location").text(data.location_type);

                      // SERVICE MODE
                      $("#quick-service-mode").text(
                          data.service_mode || "Not specified"
                      );

                      // SERVICE IMAGE
                      if (data.cover_image) {
                          $("#quick-service-image").attr("src", data.cover_image);
                      } else {
                          $("#quick-service-image").attr("src", "");
                      }

                        // SERVICE PACKAGES
                        var packagesHtml = "";

                        if (data.packages && data.packages.length > 0) {

                            $.each(data.packages, function (index, pkg) {

                                packagesHtml += `
                                    <div class="service-package-card">

                                        <h6>${pkg.name}</h6>

                                        <div class="service-package-price">
                                            ₹${pkg.amount}
                                        </div>

                                        <div class="service-package-unit">
                                            ${pkg.pricing_unit}
                                        </div>

                                        <div class="service-package-features">
                                `;

                                if (pkg.points && pkg.points.length > 0) {

                                    $.each(pkg.points, function (i, point) {

                                        packagesHtml += `
                                            <div class="service-package-feature">
                                                <i class="fa-solid fa-check"></i>
                                                <span>${point}</span>
                                            </div>
                                        `;

                                    });

                                }

                                packagesHtml += `
                                        </div>
                                    </div>
                                `;

                            });

                            $("#quick-service-packages").html(packagesHtml);
                            $("#service-packages-section").show();

                        } else {

                            $("#quick-service-packages").empty();
                            $("#service-packages-section").hide();

                        }
                      // VIEW SERVICE DETAILS
                      $("#quick-service-view-details").attr(
                          "href",
                          `/service/${data.slug}/`
                      );

                  },

                  error: function (xhr) {
                      console.log("Service Quick View Error:", xhr.responseText);
                  }

              });

          });
// SERVICE COMPARISON

console.log("Service Comparison JS Loaded");

function escapeServiceCompareHtml(value) {

    return String(value ?? '').replace(/[&<>"']/g, function (char) {

        return {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;'
        }[char];

    });
}


// SERVICE COMPARISON RENDER

function renderServiceComparison(services) {

    var container = $("#service-comparison-content");

    if (!container.length) {
        return;
    }

    if (!Array.isArray(services) || services.length === 0) {

        container.html(`
            <p class="text-center">
                No services selected for comparison.
            </p>
        `);

        return;
    }


    // COMMON COMPARISON ROW
    function createCompareRow(label, callback, extraClass = '') {

        return `
            <div class="compare-main-wrapper-body service-compare-row ${extraClass}">

                <div class="single-compare-elements name">
                    ${escapeServiceCompareHtml(label)}
                </div>

                ${services.map(function (service) {

                    return `
                        <div class="single-compare-elements">
                            ${callback(service)}
                        </div>
                    `;

                }).join('')}

            </div>
        `;
    }


    var comparisonHtml = "";


    // 1. PREVIEW
    comparisonHtml += createCompareRow(
        'Preview',
        function (service) {

            var imageHtml = service.cover_image
                ? `
                    <div class="thumbnail-preview">
                        <img src="${escapeServiceCompareHtml(service.cover_image)}"
                             alt="${escapeServiceCompareHtml(service.name)}">
                    </div>
                `
                : `<div class="thumbnail-preview">No Image</div>`;

            return `
                <div class="service-compare-preview">
                    ${imageHtml}
                </div>
            `;

        },
        'service-compare-preview-row'
    );


    // 2. NAME
    comparisonHtml += createCompareRow(
        'Name',
        function (service) {

            return `<p>${escapeServiceCompareHtml(service.name)}</p>`;

        }
    );


    // 3. CATEGORY
    comparisonHtml += createCompareRow(
        'Category',
        function (service) {

            return `<p>${escapeServiceCompareHtml(service.category || 'N/A')}</p>`;

        }
    );


    // 4. PRICE
    comparisonHtml += createCompareRow(
        'Price',
        function (service) {

            return `
                <div class="service-compare-price">

                    <strong>
                        ₹${escapeServiceCompareHtml(service.price)}
                    </strong>

                    ${
                        service.compare_price
                        ? `<del>₹${escapeServiceCompareHtml(service.compare_price)}</del>`
                        : ''
                    }

                </div>
            `;

        }
    );


    // 5. DESCRIPTION
    comparisonHtml += createCompareRow(
        'Description',
        function (service) {

            return `
                <p>
                    ${escapeServiceCompareHtml(service.description || 'N/A')}
                </p>
            `;

        },
        'service-compare-description-row'
    );


    // 6. DURATION
    comparisonHtml += createCompareRow(
        'Duration',
        function (service) {

            return `
                <p>
                    ${escapeServiceCompareHtml(
                        (service.duration + ' ' + service.duration_unit).trim() || 'N/A'
                    )}
                </p>
            `;

        }
    );


    // 7. SERVICE MODE
    comparisonHtml += createCompareRow(
        'Service Mode',
        function (service) {

            return `<p>${escapeServiceCompareHtml(service.service_mode || 'N/A')}</p>`;

        }
    );


    // 8. LOCATION TYPE
    comparisonHtml += createCompareRow(
        'Location Type',
        function (service) {

            return `<p>${escapeServiceCompareHtml(service.location_type || 'N/A')}</p>`;

        }
    );


    // 9. ACTION
    comparisonHtml += createCompareRow(
        'Action',
        function (service) {

            return `
                <a href="/service/${encodeURIComponent(service.slug)}/"
                   class="rts-btn btn-primary radious-sm with-icon">

                    <div class="btn-text">
                        View Service
                    </div>

                    <div class="arrow-icon">
                        <i class="fa-regular fa-arrow-right"></i>
                    </div>

                </a>
            `;

        }
    );


    // DISPLAY CONTENT
    container.html(comparisonHtml);

}


// COMPARE BUTTON CLICK
$(document).on('click', '.service-compare-btn', function (e) {

    e.preventDefault();

    var serviceId = $(this).attr('data-service-id');

    console.log("Compare Service ID:", serviceId);

    if (!serviceId) {
        return;
    }

    $.ajax({

        url: `/add-service-to-compare/${serviceId}/`,

        type: "GET",

        dataType: "json",

        success: function (data) {

            console.log("Comparison Data:", data);

            if (data.success) {

                // Display Service Details
                renderServiceComparison(data.services);

                // Open Comparison Modal
                var modalElement = document.getElementById(
                    'serviceComparisonModal'
                );

                if (modalElement) {

                    var comparisonModal =
                        bootstrap.Modal.getOrCreateInstance(modalElement);

                    comparisonModal.show();

                }

            }

        },

        error: function (xhr) {

            console.log(
                "Service Comparison Error:",
                xhr.status,
                xhr.responseText
            );

        }

    });

});
        },
        filter: function(){
            // Filter item
          $(document).on('click', '.filter-btn', function () {
            var show = $(this).data('show');
            $(show).removeClass("hide").siblings().addClass("hide");
          });

          $(document).on('click', '.filter-btn', function () {
            $(this).addClass('active').siblings().removeClass('active');
          })
          
        },

        counterUp: function () {
          $('.counter').counterUp({
              delay: 10,
              time: 2000
          });
          $('.counter').addClass('animated fadeInDownBig');
          $('h3').addClass('animated fadeIn');

        },

        niceSelect : function(){
          (function($) {

            $.fn.niceSelect = function(method) {
              
              // Methods
              if (typeof method == 'string') {      
                if (method == 'update') {
                  this.each(function() {
                    var $select = $(this);
                    var $dropdown = $(this).next('.nice-select');
                    var open = $dropdown.hasClass('open');
                    
                    if ($dropdown.length) {
                      $dropdown.remove();
                      create_nice_select($select);
                      
                      if (open) {
                        $select.next().trigger('click');
                      }
                    }
                  });
                } else if (method == 'destroy') {
                  this.each(function() {
                    var $select = $(this);
                    var $dropdown = $(this).next('.nice-select');
                    
                    if ($dropdown.length) {
                      $dropdown.remove();
                      $select.css('display', '');
                    }
                  });
                  if ($('.nice-select').length == 0) {
                    $(document).off('.nice_select');
                  }
                } else {
                  console.log('Method "' + method + '" does not exist.')
                }
                return this;
              }
                
              // Hide native select
              this.hide();
              
              // Create custom markup
              this.each(function() {
                var $select = $(this);
                
                if (!$select.next().hasClass('nice-select')) {
                  create_nice_select($select);
                }
              });
              
              function create_nice_select($select) {
                $select.after($('<div></div>')
                  .addClass('nice-select')
                  .addClass($select.attr('class') || '')
                  .addClass($select.attr('disabled') ? 'disabled' : '')
                  .attr('tabindex', $select.attr('disabled') ? null : '0')
                  .html('<span class="current"></span><ul class="list"></ul>')
                );
                  
                var $dropdown = $select.next();
                var $options = $select.find('option');
                var $selected = $select.find('option:selected');
                
                $dropdown.find('.current').html($selected.data('display') || $selected.text());
                
                $options.each(function(i) {
                  var $option = $(this);
                  var display = $option.data('display');

                  $dropdown.find('ul').append($('<li></li>')
                    .attr('data-value', $option.val())
                    .attr('data-display', (display || null))
                    .addClass('option' +
                      ($option.is(':selected') ? ' selected' : '') +
                      ($option.is(':disabled') ? ' disabled' : ''))
                    .html($option.text())
                  );
                });
              }
              
              /* Event listeners */
              
              // Unbind existing events in case that the plugin has been initialized before
              $(document).off('.nice_select');
              
              // Open/close
              $(document).on('click.nice_select', '.nice-select', function(event) {
                var $dropdown = $(this);
                
                $('.nice-select').not($dropdown).removeClass('open');
                $dropdown.toggleClass('open');
                
                if ($dropdown.hasClass('open')) {
                  $dropdown.find('.option');  
                  $dropdown.find('.focus').removeClass('focus');
                  $dropdown.find('.selected').addClass('focus');
                } else {
                  $dropdown.focus();
                }
              });
              
              // Close when clicking outside
              $(document).on('click.nice_select', function(event) {
                if ($(event.target).closest('.nice-select').length === 0) {
                  $('.nice-select').removeClass('open').find('.option');  
                }
              });
              
              // Option click
              $(document).on('click.nice_select', '.nice-select .option:not(.disabled)', function(event) {
                var $option = $(this);
                var $dropdown = $option.closest('.nice-select');
                
                $dropdown.find('.selected').removeClass('selected');
                $option.addClass('selected');
                
                var text = $option.data('display') || $option.text();
                $dropdown.find('.current').text(text);
                
                $dropdown.prev('select').val($option.data('value')).trigger('change');
              });

              // Keyboard events
              $(document).on('keydown.nice_select', '.nice-select', function(event) {    
                var $dropdown = $(this);
                var $focused_option = $($dropdown.find('.focus') || $dropdown.find('.list .option.selected'));
                
                // Space or Enter
                if (event.keyCode == 32 || event.keyCode == 13) {
                  if ($dropdown.hasClass('open')) {
                    $focused_option.trigger('click');
                  } else {
                    $dropdown.trigger('click');
                  }
                  return false;
                // Down
                } else if (event.keyCode == 40) {
                  if (!$dropdown.hasClass('open')) {
                    $dropdown.trigger('click');
                  } else {
                    var $next = $focused_option.nextAll('.option:not(.disabled)').first();
                    if ($next.length > 0) {
                      $dropdown.find('.focus').removeClass('focus');
                      $next.addClass('focus');
                    }
                  }
                  return false;
                // Up
                } else if (event.keyCode == 38) {
                  if (!$dropdown.hasClass('open')) {
                    $dropdown.trigger('click');
                  } else {
                    var $prev = $focused_option.prevAll('.option:not(.disabled)').first();
                    if ($prev.length > 0) {
                      $dropdown.find('.focus').removeClass('focus');
                      $prev.addClass('focus');
                    }
                  }
                  return false;
                // Esc
                } else if (event.keyCode == 27) {
                  if ($dropdown.hasClass('open')) {
                    $dropdown.trigger('click');
                  }
                // Tab
                } else if (event.keyCode == 9) {
                  if ($dropdown.hasClass('open')) {
                    return false;
                  }
                }
              });

              // Detect CSS pointer-events support, for IE <= 10. From Modernizr.
              var style = document.createElement('a').style;
              style.cssText = 'pointer-events:auto';
              if (style.pointerEvents !== 'auto') {
                $('html').addClass('no-csspointerevents');
              }
              
              return this;

            };

          }(jQuery));

          /* Initialize */

          $(document).ready(function() {
            $('select').niceSelect();
          });
        },

        stickySidebar: function () {
          if (typeof $.fn.theiaStickySidebar !== "undefined") {
            $(".rts-sticky-column-item").theiaStickySidebar({
              additionalMarginTop: 130,
            });
          }
        },

        sideMenu:function(){
          $(document).on('click', '.menu-btn', function () {
            $("#side-bar").addClass("show");
            $("#anywhere-home").addClass("bgshow");
          });
          $(document).on('click', '.close-icon-menu', function () {
            $("#side-bar").removeClass("show");
            $("#anywhere-home").removeClass("bgshow");
          });
          $(document).on('click', '#anywhere-home', function () {
            $("#side-bar").removeClass("show");
            $("#anywhere-home").removeClass("bgshow");
          });
          $(document).on('click', '.onepage .mainmenu li a', function () {
            $("#side-bar").removeClass("show");
            $("#anywhere-home").removeClass("bgshow");
          });
          $('#mobile-menu-active').metisMenu();
          $('#category-active-four').metisMenu();
          $('#category-active-menu').metisMenu();
          $('.category-active-menu-sidebar').metisMenu();
        },

        // search popup
        searchOption: function () {
        $(document).on('click', '#search', function () {
          $(".search-input-area").addClass("show");
          $("#anywhere-home").addClass("bgshow");
        });
        $(document).on('click', '#close', function () {
          $(".search-input-area").removeClass("show");
          $("#anywhere-home").removeClass("bgshow");
        });
        $(document).on('click', '#anywhere-home', function () {
          $(".search-input-area").removeClass("show");
          $("#anywhere-home").removeClass("bgshow");
        });
        },

        menuCurrentLink: function () {
          var currentPage = location.pathname.split("/"),
          current = currentPage[currentPage.length-1];
          $('.parent-nav li a').each(function(){
              var $this = $(this);
              if($this.attr('href') === current){
                  $this.addClass('active');
                  $this.parents('.has-dropdown').addClass('menu-item-open')
              }
          });
        },

        
        modalOver: function(){
          $(document).ready(function () {
            // Declare a variable to keep track of the modal state
            var modalShown = false;
            
            // Function to show the modal after a delay
            function showModal() {
              if (!modalShown) {
                setTimeout(function () {
                  $("#myModal-1").modal('show');
                  modalShown = true; // Set the flag to true when the modal is shown
                }, 2000);
              }
            }
          
            // Show the modal when the document is ready
            showModal();
          
            // Set the flag to false when the modal is closed
            $('#myModal-1').on('hidden.bs.modal', function () {
              modalShown = false;
            });
          });
        
        },


        darklightSwitcher: function(){
          let html = document.documentElement;
          let rtsTheme = localStorage.theme;
          let rtsThemeLayout = localStorage.layout;
          let rtsThemeNavbar = localStorage.navbar;

          let darkMode = rtsTheme === "dark";
          let rtlLayout = rtsThemeLayout === "rtl";
          let topMenu = rtsThemeNavbar === "top";

          // Theme Mode Toggle 
          if (rtsTheme) {
              html.setAttribute("data-theme", rtsTheme);

              if (rtsTheme === "dark") {
                  localStorage.theme === "dark"
                  $(".rts-customizer__btn--light").removeClass("active");
                  $(".rts-customizer__btn--dark").addClass("active");
                  
              } else {
                  localStorage.theme === "light"
              }
          }

          // Theme Layout Toggle
          if (rtsThemeLayout) {

              html.setAttribute("dir", rtsThemeLayout);

              if (rtsThemeLayout === "rtl") {
                  localStorage.themeLayout === "rtl"
                  $(".rts-customizer__btn--ltr").removeClass("active");
                  $(".rts-customizer__btn--rtl").addClass("active");
              } else {
                  localStorage.themeLayout === "ltr"
              }
          }

            // RTL Layout
          function rtlTheme(e) {
              let rtsThemeLayout = "rtl";
              localStorage.layout = rtsThemeLayout;
              document.documentElement.setAttribute("dir", rtsThemeLayout);

              rtlLayout = true;
          }

          // LTR Layout
          function ltrTheme(e) {
              let rtsThemeLayout = "ltr";
              localStorage.layout =  rtsThemeLayout;
              document.documentElement.setAttribute("dir", rtsThemeLayout);

              rtlLayout = false;
          }

          // LTR Layout Add
          $(".rts-customizer__btn--ltr").click(function() {
              $(".rts-customizer__btn--rtl").removeClass("active");
              $(".rts-customizer__btn--ltr").addClass("active");

              ltrTheme();

              if($("body").hasClass("layout-rtl")) {
                $("body").removeClass("layout-rtl");
              }
              $('html').attr('dir', 'ltr');
              $("body").addClass("layout-ltr");
          })

          // RTL Layout Add
          $(".rts-customizer__btn--rtl").click(function() {
              $(".rts-customizer__btn--ltr").removeClass("active");
              $(".rts-customizer__btn--rtl").addClass("active");
              
              rtlTheme();
          })
          $('.button-setting-rtl-ltr').click(function(){
            $('.rts-ltr-rtl-setting-button-area').toggleClass("active");
          })

        },

        
    }

    rtsJs.m();
  })(jQuery, window) 

function zoom(e) {
    var zoomer = e.currentTarget;
    var image = zoomer.querySelector("img");

    if (!image || !image.src) return;

    var offsetX = e.offsetX;
    var offsetY = e.offsetY;

    var x = (offsetX / zoomer.offsetWidth) * 100;
    var y = (offsetY / zoomer.offsetHeight) * 100;

    zoomer.style.backgroundImage = "url('" + image.src + "')";
    zoomer.style.backgroundSize = "200%";
    zoomer.style.backgroundPosition = x + "% " + y + "%";

    image.style.opacity = "0";
}

function resetZoom() {
    var zoomer = document.getElementById("quick-service-image-wrapper");

    zoomer.style.backgroundImage = "none";
    zoomer.style.backgroundSize = "";
    zoomer.style.backgroundPosition = "";

    var image = zoomer.querySelector("img");
    image.style.opacity = "1";
}

  // function zoom(e) {
  //   var zoomer = e.currentTarget;
  //   e.offsetX ? offsetX = e.offsetX : offsetX = e.touches[0].pageX
  //   e.offsetY ? offsetY = e.offsetY : offsetX = e.touches[0].pageX
  //   x = offsetX / zoomer.offsetWidth * 100
  //   y = offsetY / zoomer.offsetHeight * 100
  //   zoomer.style.backgroundPosition = x + '% ' + y + '%';
  // }
// GLOBAL LOGIN ACTION - COMMON FOR ALL FEATURES
window.pendingLoginAction = null;

  // checkout address selection

$(document).ready(function () {

    // INITIALLY DISABLE EDIT BUTTON
    $('#editSelectedAddress').prop('disabled', true);

    // SELECT SAVED ADDRESS
    $('#saved_address').on('change', function () {

        var selected = $(this).find(':selected');

        // NO SAVED ADDRESS SELECTED
        if (!selected.val()) {
            $('#editSelectedAddress').prop('disabled', true);
            return;
        }

        $('#editSelectedAddress').prop('disabled', false);

        var fullName = selected.data('full-name') || '';
        var nameParts = fullName.trim().split(/\s+/);

        // CONTACT INFORMATION
        $('#f-name').val(nameParts[0] || '');
        $('#l-name').val(nameParts.slice(1).join(' '));
        $('#phone').val(selected.data('phone') || '');

        // DELIVERY ADDRESS
        $('#street').val(selected.data('address') || '');
        $('#landmark').val(selected.data('landmark') || '');
        $('#city').val(selected.data('city') || '');
        $('#state').val(selected.data('state') || '');
        $('#zip').val(selected.data('pincode') || '');

    });

    // EDIT SELECTED ADDRESS
    $('#editSelectedAddress').on('click', function () {

        var selected = $('#saved_address').find(':selected');

        if (!selected.val()) return;

        $('#address_id').val(selected.val());
        $('#address_full_name').val(selected.data('full-name'));
        $('#address_phone').val(selected.data('phone'));
        $('#address_street').val(selected.data('address'));
        $('#address_landmark').val(selected.data('landmark'));
        $('#address_city').val(selected.data('city'));
        $('#address_state').val(selected.data('state'));
        $('#address_pincode').val(selected.data('pincode'));
        $('#address_type').val(selected.data('type'));

        $('#addressModalTitle').text('Edit Address');
        $('#addressModal').css('display', 'flex');

    });

});


// ACCOUNT SAVED ADDRESS DISPLAY
function updateAccountAddress() {

    var selected = $('#accountSavedAddress option:selected');

    if (!selected.length) {
        return;
    }

    var fullName = selected.attr('data-full-name') || '';
    var phone = selected.attr('data-phone') || '';
    var address = selected.attr('data-address') || '';
    var landmark = selected.attr('data-landmark') || '';
    var city = selected.attr('data-city') || '';
    var state = selected.attr('data-state') || '';
    var pincode = selected.attr('data-pincode') || '';

    var html = `
        ${fullName}<br>
        ${phone}<br>
        ${address}<br>
        ${landmark ? landmark + '<br>' : ''}
        ${city}<br>
        ${state} - ${pincode}
    `;

    $('#accountAddressDetails').html(html);
}

$(document).ready(function () {

    updateAccountAddress();

    $(document).on('change', '#accountSavedAddress', function () {
        updateAccountAddress();
    });

});



// UPDATE BOOKING MODAL DETAILS
function updateServiceBookingDetails() {
    const packageData = $('#serviceBookBtn').data('selected-package');

    if (!packageData) {
        $('#selectedPackageDetails').hide();
        $('#bookingPackageId').val('');
        $('#bookingSubtotal').text('0.00');
        $('#bookingTotalDiscount').text('0.00');
        $('#bookingTotalDiscountRow').hide();
        $('#bookingTotalAmount').text('0.00');
        return;
    }

    const originalPrice = parseFloat(packageData.price) || 0;
    const discountType = packageData.discountType || '';
    const discountValue = parseFloat(packageData.discountValue) || 0;
    let discountAmount = 0;

    if (discountType === 'percentage') {
        discountAmount = originalPrice * discountValue / 100;
    } else if (discountType === 'flat') {
        discountAmount = discountValue;
    }

    discountAmount = Math.min(discountAmount, originalPrice);
    const finalPrice = originalPrice - discountAmount;

    $('#selectedPackageDetails').show();
    $('#bookingPackageName').text(packageData.name);
    $('#bookingPackageUnit').text(packageData.unit);
    $('#bookingPackageId').val(packageData.id);
    $('#bookingOriginalPrice').text('₹' + originalPrice.toFixed(2));
    $('#bookingPackagePrice').text(finalPrice.toFixed(2));

    if (discountAmount > 0) {
        $('#bookingDiscountAmount').text(discountAmount.toFixed(2));
        $('#bookingDiscountRow').show();
        $('#bookingTotalDiscount').text(discountAmount.toFixed(2));
        $('#bookingTotalDiscountRow').show();
    } else {
        $('#bookingDiscountRow').hide();
        $('#bookingTotalDiscountRow').hide();
    }

    $('#bookingSubtotal').text(originalPrice.toFixed(2));
    $('#bookingTotalAmount').text(finalPrice.toFixed(2));
}

// SELECT PACKAGE AND START BOOKING
$(document).on('click', '.service-package-select-btn', function (e) {
    e.preventDefault();

    const packageData = {
        id: $(this).attr('data-package-id'),
        name: $(this).attr('data-package-name'),
        price: $(this).attr('data-package-price'),
        unit: $(this).attr('data-package-unit'),
        discountType: $(this).attr('data-discount-type') || '',
        discountValue: $(this).attr('data-discount-value') || 0,
        offerSource: $(this).attr('data-offer-source') || '',
        offerId: $(this).attr('data-offer-id') || ''
    };

    $('#serviceBookBtn').removeData('selected-package').data('selected-package', packageData);
    $('#bookingOfferSource').val(packageData.offerSource);
    $('#bookingOfferId').val(packageData.offerId);

    $('.service-package-select-btn').text('Select This Option').removeClass('selected');
    $(this).text('Selected').addClass('selected');

    const isLoggedIn = $('#serviceBookBtn').attr('data-logged-in') === 'true';

    if (!isLoggedIn) {
        window.pendingLoginAction = function () {
            openServiceBookingModal();
        };
        openServiceLoginModal();
        return;
    }

    openServiceBookingModal();
});




function updateBookingLocationChoice() {

    const choice = $('#bookingLocationChoice').val();

    const homeSection = $('#bookingHomeLocationSection');
    const providerSection = $('#bookingProviderLocationSection');

    const address = $('#bookingAddress');
    const location = $('#bookingLocation');

    const isHome = choice === 'home';
    const isProvider = choice === 'provider_location';

    // HOME LOCATION
    if (homeSection.length) {

        homeSection.toggle(isHome);

        address.prop('required', isHome);
        address.prop('disabled', !isHome);

        if (!isHome) {
            address.val('');
        }
    }

    // PROVIDER LOCATION
    if (providerSection.length) {

        providerSection.toggle(isProvider);

        location.prop('required', isProvider);
        location.prop('disabled', !isProvider);

        if (!isProvider) {
            location.val('');
        }
    }
}


// BOTH LOCATION CHANGE
$(document).on('change', '#bookingLocationChoice', function () {

    updateBookingLocationChoice();

});



// OPEN BOOKING MODAL
function openServiceBookingModal() {

    updateServiceBookingDetails();

    updateBookingLocationChoice();

    const loginElement = document.getElementById('serviceLoginOverlay');

    const loginInstance = bootstrap.Modal.getInstance(loginElement);

    if (loginInstance && loginElement.classList.contains('show')) {

        $(loginElement).one('hidden.bs.modal', function () {
            loadServiceBookingAddresses();
        });

        loginInstance.hide();

        return;
    }

    loadServiceBookingAddresses();
}


// LOAD CUSTOMER ADDRESSES
function loadServiceBookingAddresses() {

    const addressSelect = $('#bookingAddress');

    // CUSTOMER HOME / BOTH LOCATION
    if (addressSelect.length) {

        const form = $('#serviceBookingForm');

        $.ajax({

            url: form.attr('data-addresses-url'),
            type: 'GET',

            success: function (response) {

                addressSelect.empty();

                addressSelect.append(
                    '<option value="">Choose Your Address</option>'
                );

                if (response.success && response.addresses.length > 0) {

                    response.addresses.forEach(function (address) {

                        const addressText =
                            address.full_name + ' - ' +
                            address.address + ', ' +
                            address.city + ', ' +
                            address.state + ' - ' +
                            address.pincode;

                        addressSelect.append(
                            $('<option>', {
                                value: address.id,
                                text: addressText
                            })
                        );

                    });

                    $('#bookingAddressMessage').hide();

                } else {

                    $('#bookingAddressMessage')
                        .text('No saved address found. Please add an address from My Account.')
                        .show();

                }

                showServiceBookingModal();

            },

            error: function () {

                $('#bookingAddressMessage')
                    .text('Unable to load saved addresses. Please try again.')
                    .show();

                showServiceBookingModal();

            }

        });

    } else {

        // PROVIDER LOCATION / ONLINE
        showServiceBookingModal();

    }
}


// SHOW BOOKING MODAL
function showServiceBookingModal() {

    bootstrap.Modal.getOrCreateInstance(
        document.getElementById('serviceBookingOverlay')
    ).show();

}


// OPEN LOGIN MODAL
function openServiceLoginModal() {

    const modalElement = document.getElementById('serviceLoginOverlay');

    const loginModal = bootstrap.Modal.getOrCreateInstance(modalElement);

    loginModal.show();

}


// SERVICE BOOK BUTTON
$(document).on('click', '#serviceBookBtn', function (e) {

    e.preventDefault();

    const selectedPackage = $(this).data('selected-package');

    if (!selectedPackage) {

        $('html, body').animate({
            scrollTop: $('.service-package-heading').first().offset().top - 120
        }, 500);

        return;
    }

    const isLoggedIn = $(this).attr('data-logged-in') === 'true';

    if (!isLoggedIn) {

        window.pendingLoginAction = function () {
            openServiceBookingModal();
        };

        openServiceLoginModal();
        return;
    }

    openServiceBookingModal();

});


// SELECT PACKAGE AND START BOOKING
$(document).on('click', '.service-package-select-btn', function (e) {

    e.preventDefault();

    const packageData = {
        id: $(this).data('package-id'),
        name: $(this).data('package-name'),
        price: $(this).data('package-price'),
        unit: $(this).data('package-unit'),
        discountType: $(this).data('discount-type') || '',
        discountValue: $(this).data('discount-value') || 0,
        offerSource: $(this).data('offer-source') || '',
        offerId: $(this).data('offer-id') || ''
    };

    $('#serviceBookBtn').data('selected-package', packageData);
$('#bookingOfferSource').val(packageData.offerSource);
$('#bookingOfferId').val(packageData.offerId);
    $('.service-package-select-btn')
        .text('Select This Option')
        .removeClass('selected');

    $(this).text('Selected').addClass('selected');

    const isLoggedIn = $('#serviceBookBtn').attr('data-logged-in') === 'true';

    if (!isLoggedIn) {
        window.pendingLoginAction = function () {
            openServiceBookingModal();
        };

        openServiceLoginModal();
        return;
    }

    openServiceBookingModal();
});

// AJAX LOGIN - NO PAGE RELOAD
let pendingLoginAction = null;
$(document).on('submit', '#serviceLoginForm', function (e) {

    e.preventDefault();

    const form = $(this);
    const submitButton = $('#serviceLoginSubmit');
    const errorBox = $('#serviceLoginError');

    errorBox.hide().text('');

    submitButton.prop('disabled', true);
    submitButton.find('.btn-text').text('Please wait...');

    $.ajax({

        url: form.attr('data-login-url'),
        type: 'POST',
        data: form.serialize(),

        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        },

success: function (response) {

    if (response.success) {

        // UPDATE LOGIN STATUS
        $('#serviceBookBtn').attr('data-logged-in', 'true');

        // RESET LOGIN FORM
        form[0].reset();

        // CLOSE LOGIN MODAL
        const loginModalElement = document.getElementById('serviceLoginOverlay');

        const loginModal = bootstrap.Modal.getOrCreateInstance(loginModalElement);

        // EXECUTE PREVIOUS ACTION AFTER LOGIN MODAL CLOSES
        $(loginModalElement).one('hidden.bs.modal', function () {

    if (typeof window.pendingLoginAction === 'function') {

        const action = window.pendingLoginAction;

        window.pendingLoginAction = null;

        action();

    }

});

        loginModal.hide();

    } else {

        errorBox.text(response.message || 'Login failed.').show();

    }

},

        // success: function (response) {

        //     if (response.success) {

        //         // UPDATE LOGIN STATUS
        //         $('#serviceBookBtn').attr('data-logged-in', 'true');

        //         // RESET LOGIN FORM
        //         form[0].reset();

        //         // CLOSE LOGIN MODAL
        //         const loginModalElement = document.getElementById('serviceLoginOverlay');

        //         const loginModal = bootstrap.Modal.getInstance(loginModalElement);

        //         // OPEN BOOKING MODAL AFTER LOGIN MODAL CLOSES
        //         $(loginModalElement).one('hidden.bs.modal', function () {
        //             openServiceBookingModal();
        //         });

        //         loginModal.hide();

        //     } else {

        //         errorBox.text(response.message || 'Login failed.').show();
        //     }
        // },

        error: function (xhr) {

            const response = xhr.responseJSON;

            errorBox.text(
                response && response.message
                    ? response.message
                    : 'Something went wrong. Please try again.'
            ).show();
        },

        complete: function () {

            submitButton.prop('disabled', false);
            submitButton.find('.btn-text').text('Login Account');
        }

    });

});


// CLOSE BOOKING MODAL
$(document).on('click', '#closeServiceBooking', function () {

    const modalElement = document.getElementById('serviceBookingOverlay');

    const modalInstance = bootstrap.Modal.getOrCreateInstance(modalElement);

    // REMOVE FOCUS FROM MODAL
    this.blur();
    modalElement.blur();

    modalInstance.hide();

});

// SERVICE BOOKING FORM SUBMIT
$(document).on('submit', '#serviceBookingForm', function (e) {

    e.preventDefault();

    const form = $(this);
    const submitBtn = $('#confirmServiceBooking');
    const errorBox = $('#serviceBookingError');

    errorBox.hide().text('');

    submitBtn.prop('disabled', true);
    submitBtn.text('Processing...');

    $.ajax({

        url: form.attr('data-booking-url'),

        type: 'POST',

        data: form.serialize(),

        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        },

        success: function (response) {

            console.log('Booking response:', response);

            if (response.success) {

                // CLOSE BOOKING MODAL
bootstrap.Modal.getInstance(
    document.getElementById('serviceBookingOverlay')
)?.hide();

// RESET BOOKING FORM
form[0].reset();

$('#bookingPackageId').val('');
$('#selectedPackageDetails').hide();

$('#bookingPackageName').text('');
$('#bookingOriginalPrice').text('');
$('#bookingPackagePrice').text('0.00');
$('#bookingPackageUnit').text('');

$('#bookingDiscountAmount').text('0.00');
$('#bookingDiscountRow').hide();

$('#bookingSubtotal').text('0.00');
$('#bookingTotalDiscount').text('0.00');
$('#bookingTotalDiscountRow').hide();

$('#bookingTotalAmount').text('0.00');

$('#serviceBookBtn').removeData('selected-package');

$('.service-package-select-btn')
    .text('Select This Option')
    .removeClass('selected');
                // SHOW SUCCESS MODAL
                const successModal = new bootstrap.Modal(
                    document.getElementById('serviceSuccessModal')
                );

                successModal.show();
            }
        },
        error: function (xhr) {

            const response = xhr.responseJSON;

            if (response && response.login_required) {

                $('#serviceBookingOverlay').removeClass('active');

                $('#serviceLoginOverlay').addClass('active');

                $('body').css('overflow', 'hidden');

                return;
            }

            const message = response && response.message
                ? response.message
                : 'Something went wrong. Please try again.';

            errorBox.text(message).show();
        },

        complete: function () {

            submitBtn.prop('disabled', false);

            submitBtn.text('Confirm Booking');
        }

    });

});




