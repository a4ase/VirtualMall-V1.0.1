"""
URL configuration for virtualmall project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.urls import path, include
from django.conf.urls.static import static
# from . import views
from app import views as app_views

urlpatterns = [
    path('api/', include('api.urls')),

    path('', app_views.index, name='index'),
    path('shop/', app_views.shop, name='shop'),
    path('shop/<path:filters>/', app_views.shop, name='shop_filtered'),
    path('product-quick-view/<str:product_id>/',app_views.product_quick_view,name='product_quick_view'),
    path('search/', app_views.global_search, name='global_search'),
    path('categories/', app_views.categories_page, name='categories'),
    path('product/<slug:slug>/',app_views.product_detail,name='product_detail'),

    path('cart/', app_views.cart, name='cart'),
    path('cart/add/', app_views.add_to_cart, name='add_to_cart'),

    path('checkout/', app_views.checkout, name='checkout'),
    path('place-order/', app_views.place_order, name='place_order'),
 
    path('customer-saved-addresses/',app_views.get_customer_saved_addresses,name='get_customer_saved_addresses'),
    path('save-customer-address/',app_views.save_customer_address,name='save_customer_address'),
    path('customer/save-my-address/', app_views.save_my_address, name='save_my_address'),

    path('wishlist/', app_views.wishlist, name='wishlist'),
    path('wishlist/toggle/',app_views.toggle_wishlist,name='toggle_wishlist'),
 
    path('account/', app_views.account, name='account'),
    path('compare/add/<int:product_id>/', app_views.add_to_compare, name='add_to_compare'),

    path('services/', app_views.services_page, name='services'),
    path('services/<slug:category_slug>/', app_views.services_page, name='services_by_category'),
    path('service/<slug:slug>/',app_views.service_detail,name='service_detail'),
    path('service-booking/<slug:slug>/',app_views.create_service_booking,name='create_service_booking'),
    path('service-quick-view/<int:service_id>/',app_views.service_quick_view,name='service_quick_view'),
    path('add-service-to-compare/<int:service_id>/',app_views.add_service_to_compare,name='add_service_to_compare'),

    path('my-booking/<str:booking_id>/',app_views.service_booking_details,name='service_booking_details'),

    path('order-details/<str:order_id>/',app_views.order_details,name='order_details'),
    path('order/<str:order_id>/cancel/',app_views.cancel_order,name='cancel_order'),  
    path('submit-order-reviews/<str:order_id>/', app_views.submit_order_reviews, name='submit_order_reviews'),
    path('submit-service-review/<str:booking_id>/', app_views.submit_service_review, name='submit_service_review'),

    path('customer/return/request/<int:item_id>/',app_views.request_product_return,name='request_product_return'),  

    path('all-offers/', app_views.all_offers, name='all_offers'),
    path('discount/<int:discount_id>/<str:item_type>/',app_views.discount_items,name='discount_items'),
    path('banner/<int:banner_id>/',app_views.banner_discount_items, name='banner_discount_items'),
    path('collection/<int:collection_id>/', app_views.collection_items, name='collection_items'),

    path('admin/', admin.site.urls),
    path('web/', include('superadmin.urls')),
    path('vendor/', include('vendor.urls')),

    path('login/', app_views.login, name='login'),
    path('register/', app_views.register, name='register'),
    path('customer-logout/',app_views.customer_logout,name='customer_logout'),    
   
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom Error Handlers
handler400 = 'virtualmall.errors.custom_400'
handler403 = 'virtualmall.errors.custom_403'
handler404 = 'virtualmall.errors.custom_404'
handler500 = 'virtualmall.errors.custom_500'