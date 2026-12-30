from django.urls import path
from . import views

urlpatterns = [
    # ── Authentication & Dashboard ──────────────────────────
    path('',                               views.vendor_login,                   name='vendor_login'),
    path('register/', views.vendor_register, name='vendor_register'),
    path('logout/',                        views.vendor_logout,                  name='vendor_logout'),
    path('dashboard/',                     views.vendor_dashboard,               name='vendor_dashboard'),
    path('profile/',                       views.vendor_profile,                 name='vendor_profile'),

    # ── Reports & Insights ──────────────────────────────────
    path('sales-report/',                  views.vendor_sales_report,            name='vendor_sales_report'),
    path('product-report/',                views.vendor_product_report,          name='vendor_product_report'),
    path('service-report/',                views.vendor_service_report,          name='vendor_service_report'),
    path('customer-report/',               views.vendor_customer_report,         name='vendor_customer_report'),
    path('customers/',                     views.vendor_customers,               name='vendor_customers'),
    path('customers/<int:customer_id>/', views.vendor_customer_detail, name='vendor_customer_detail'),
    path('invoices/',                      views.vendor_invoices,                name='vendor_invoices'),

    # ── Orders & Refunds ────────────────────────────────────
    path('orders/',                        views.vendor_orders,                  name='vendor_orderss'),
    path('orders/all/',           views.vendor_all_orders,                name='vendor_all_orders'),
    path('orders/<str:order_id>/',         views.vendor_order_detail,            name='vendor_order_detailss'),
    path('orders/edit/<str:order_id>/',    views.vendor_order_edit,              name='vendor_order_edit'),
    path('cancellation/<int:request_id>/review/',views.vendor_review_cancellation,name='vendor_review_cancellation'),
    # path('orders/cancel/<str:order_id>/',  views.vendor_order_cancel,            name='vendor_order_cancel'),
    # path('orders/<str:order_id>/refund/',views.vendor_order_refund,              name='vendor_order_refund'),
    path('refunds/',               views.vendor_refunds,                  name='vendor_refunds'),
    path('request-refund/<str:order_id>/',views.vendor_request_refund,name='vendor_request_refund'),
    path('refund-details/<str:refund_type>/<int:pk>/',views.vendor_get_refund_details,name='vendor_get_refund_details'),
    # path('orders/<str:order_id>/mark-refunded/', views.vendor_mark_refunded,name='vendor_mark_refunded'),

    # --------Quotations--------
    path('quotations/',views.vendor_quotations,name='vendor_quotations'),
    path('quotation/<int:quotation_id>/',views.vendor_quotation_detail,name='vendor_quotation_detail'),
    path('quotation/<int:quotation_id>/status-update/',views.vendor_quotation_status_update,name='vendor_quotation_status_update'),
    path('quotation/<int:quotation_id>/convert-to-order/',views.vendor_quotation_convert_to_order,name='vendor_quotation_convert_to_order'),
    
    # Sales Returns URLs - NEWLY ADDED
    path('sales-returns/',                 views.vendor_sales_returns,           name='vendor_sales_returns'),
    path('sales-return/<int:pk>/data/', views.vendor_get_sales_return_data, name='vendor_get_sales_return_data'),
    path('sales-return/<int:pk>/update-status/', views.vendor_update_sales_return_status, name='vendor_update_sales_return_status'),
    # path('sales-returns/add/',             views.vendor_sales_return_add,        name='vendor_sales_return_add'),
    # path('sales-returns/<str:return_id>/', views.vendor_sales_return_detail,     name='vendor_sales_return_detail'),
    # path('sales-returns/<str:return_id>/edit/', views.vendor_sales_return_edit,  name='vendor_sales_return_edit'),
    # path('sales-returns/<str:return_id>/delete/', views.vendor_sales_return_delete, name='vendor_sales_return_delete'),
    
    path('reviews/',                       views.vendor_reviews,                 name='vendor_reviews'),

    # ── Products ────────────────────────────────────────────
    path('products/',                      views.vendor_products,                name='vendor_products'),
    path('products/add/',                  views.vendor_product_add,             name='vendor_product_add'),
    path('products/<int:pk>/detail/',      views.vendor_product_detail,          name='vendor_product_detail'),
    path('products/<int:pk>/edit/',        views.vendor_product_edit,            name='vendor_product_edit'),
    path('products/delete/<int:pk>/',      views.vendor_product_delete,          name='vendor_product_delete'),

    # ── Product Variants ────────────────────────────────────
    path('variants/',                      views.vendor_variants,                name='vendor_variants'),
    path('variants/add/',                  views.vendor_variant_add,             name='vendor_variant_add'),
    path('variants/<int:pk>/edit/',        views.vendor_variant_edit,            name='vendor_variant_edit'),
    path('variants/<int:pk>/delete/',      views.vendor_variant_delete,          name='vendor_variant_delete'),

    # ── Service Categories ──────────────────────────────────
    # path('service-categories/',            views.vendor_service_categories,      name='vendor_service_categories'),
    # path('service-categories/add/',        views.vendor_service_category_add,    name='vendor_service_category_add'),
    # path('service-categories/<int:category_id>/edit/', views.vendor_service_category_edit, name='vendor_service_category_edit'),
    # path('service-categories/<int:category_id>/delete/', views.vendor_service_category_delete, name='vendor_service_category_delete'),

    # ── Services ────────────────────────────────────────────
    path('services/',                      views.vendor_services,                name='vendor_services'),
    path('services/add/',                  views.vendor_service_add,             name='vendor_service_add'),
    path('services/<int:service_id>/',     views.vendor_service_detail,          name='vendor_service_detail'),
    path('services/<int:service_id>/edit/', views.vendor_service_edit,           name='vendor_service_edit'),
    path('services/<int:service_id>/delete/', views.vendor_service_delete,       name='vendor_service_delete'),

    # Service booking & Refund
    path('service-bookings/', views.vendor_bookings,              name='vendor_bookings'),
    path('vendor_all_service_bookings/',views.vendor_all_service_bookings, name='vendor_all_service_bookings'),
    path('service-booking/<str:booking_id>/', views.vendor_booking_detail,name='vendor_booking_detail'),
    path('service-booking/<str:booking_id>/update-payment/',views.vendor_booking_payment_update,name='vendor_booking_payment_update'),
    path('service-booking/<str:booking_id>/edit/',views.vendor_booking_edit,   name='vendor_booking_edit'),
    path('service-booking/<str:booking_id>/cancel/',views.vendor_booking_cancel,name='vendor_booking_cancel'),
    path('service-bookings/export/',views.vendor_export_all_bookings,      name='vendor_export_all_bookings'),
    path('service-booking/<str:booking_id>/refund/',views.vendor_booking_refund,  name='vendor_booking_refund'),
    path('service-booking/<str:booking_id>/mark-refunded/',views.vendor_booking_mark_refunded,name='vendor_booking_mark_refunded'),
    path('refunded-service-bookings/',     views.vendor_refunded_bookings,        name='vendor_refunded_bookings'),

    # ── Collections ─────────────────────────────────────────
    path('collections/',                   views.vendor_collections,             name='vendor_collections'),    
    path('collections/search-products/',   views.vendor_collection_search_products, name='vendor_collection_search_products'),
    path('collections/<int:pk>/',          views.vendor_view_collection,         name='vendor_view_collection'),
    path('collections/<int:pk>/add-products/', views.vendor_add_products_to_collection, name='vendor_add_products_to_collection'),
    path('collections/<int:pk>/remove-product/', views.vendor_remove_collection_product, name='vendor_remove_collection_product'),

    # ── Promotions (Coupons & Discounts) ────────────────────
    path('coupons/',                       views.vendor_coupon_list,             name='vendor_coupon_list'),
    path('coupons/edit/<int:id>/',         views.vendor_edit_coupon,             name='vendor_edit_coupon'),
    path('coupons/delete/<int:id>/',       views.vendor_delete_coupon,           name='vendor_delete_coupon'),
    
    path('discounts/',                     views.vendor_discounts,               name='vendor_discounts'),
    path('discounts/add/',                 views.vendor_add_discount,            name='vendor_add_discount'),
    path('discounts/edit/<int:pk>/',       views.vendor_edit_discount,           name='vendor_edit_discount'),
    path('discounts/delete/<int:pk>/',     views.vendor_delete_discount,         name='vendor_delete_discount'),
    path('discounts/data/<int:pk>/',       views.vendor_get_discount_data,       name='vendor_get_discount_data'),

    # ── Gift Cards ──────────────────────────────────────────
    path('gift-cards/',                    views.vendor_gift_cards_list,         name='vendor_gift_cards_list'),
    path('gift-cards/add/',                views.vendor_add_gift_card,           name='vendor_add_gift_card'),
    path('gift-cards/<int:pk>/edit/',      views.vendor_edit_gift_card,          name='vendor_edit_gift_card'),
    path('gift-cards/<int:pk>/delete/',    views.vendor_delete_gift_card,        name='vendor_delete_gift_card'),
    path('gift-cards/<int:pk>/data/',      views.vendor_get_gift_card_data,      name='vendor_get_gift_card_data'),
    path('gift-cards/<int:pk>/detail/',    views.vendor_gift_card_detail_data,   name='vendor_gift_card_detail_data'),

    # ── Settings & Account ──────────────────────────────────
    path('settings/',                      views.vendor_settings,                name='vendor_settings'),
    path('change-password/',               views.vendor_change_password,         name='vendor_change_password'),
    path('delete-account/',                views.vendor_delete_account,          name='vendor_delete_account'),

    # ── Reviews ─────────────────────────────────────────────
    path('reviews/',                       views.vendor_reviews,                 name='vendor_reviews'),
    path('reviews/<int:review_id>/action/', views.vendor_review_action,          name='vendor_review_action'),
    path('reviews/<int:review_id>/detail/', views.vendor_review_detail_ajax,     name='vendor_review_detail_ajax'),

    # ── Search & notifictations ──────────────────────────────────────────────
    path('search/',                        views.vendor_global_search,           name='vendor_global_search'),
    path('notifications/', views.vendor_notifications, name='vendor_notifications'),
    path('notifications/open/<int:notification_id>/', views.open_vendor_notification, name='open_vendor_notification'),
    path('notifications/mark-all-read/', views.mark_all_vendor_notifications_read, name='mark_all_vendor_notifications_read'),
    path('notifications/delete-all/', views.delete_all_vendor_notifications, name='delete_all_vendor_notifications'),
    # ----banner----------
    path('banner/',                        views.vendor_banner,                  name='vendor_banner'),
    path('banner/add/',                    views.vendor_banner_add,              name='vendor_banner_add'),
    path('banner/list/',            views.vendor_banner_list,             name='vendor_banner_list'),
    path('banner/<int:banner_id>/detail/',views.vendor_banner_detail,     name='vendor_banner_detail'),
    path('banner/<int:banner_id>/delete/',views.vendor_banner_delete,     name='vendor_banner_delete'),
    path('banner/<int:banner_id>/resubmit/',views.vendor_banner_resubmit,name='vendor_banner_resubmit'),
    path('banner/<int:banner_id>/edit/',views.vendor_banner_edit,name='vendor_banner_edit'),

    # --------wallet ------
    path('wallet/',views.vendor_wallet, name='vendor_wallet')
]   