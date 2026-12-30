from django.urls import path
from . import views

urlpatterns = [
    # --- Authentication & Dashboard ---
    path('', views.superadmin_login, name='superadmin_login'),
    path('logout/', views.superadmin_logout, name='superadmin_logout'),
    path('home/', views.superadmin_home, name='home'),
    path('profile/', views.admin_profile, name='admin_profile'),

    # --- User & Entity Management ---
    path('admin/', views.admin_list, name='admin_list'),
    path('edit-admin/<int:id>/', views.edit_admin, name='edit_admin'),
    path('delete-admin/<int:id>/', views.delete_admin, name='delete_admin'),

    path('vendors/', views.vendor_list, name='vendor_list'),
    path('vendors/create/', views.create_vendor, name='create_vendor'),
    path('vendors/<int:id>/', views.vendor_detail, name='vendor_detail'),
    path('edit-vendor/<int:id>/', views.edit_vendor, name='edit_vendor'),
    path('delete-vendor/<int:id>/', views.delete_vendor, name='delete_vendor'),
    path('vendor/<int:id>/change-plan/', views.change_vendor_plan, name='change_vendor_plan'),
    path('vendor-requests/', views.vendor_requests, name='vendor_requests'),
    path('approve-vendor/<int:vendor_id>/', views.approve_vendor, name='approve_vendor'),

    path('customers/', views.customers_list, name='customers_list'),
    path('customers/<int:id>/', views.customer_detail, name='customer_detail'),
    path('stores/', views.stores_list, name='store_list'),

    # --- Catalog & Inventory ---
    path('categories/', views.category_list, name='category_list'),
    path('edit-category/<int:id>/', views.edit_category, name='edit_category'),
    path('delete-category/<int:id>/', views.delete_category, name='delete_category'),

    path('subcategories/', views.subcategory_list, name='subcategory_list'),
    path('subcategories/add/', views.add_subcategory, name='add_subcategory'),
    path('subcategories/edit/<int:pk>/', views.edit_subcategory, name='edit_subcategory'),
    path('subcategories/delete/<int:pk>/', views.delete_subcategory, name='delete_subcategory'),
    path('subcategories/data/<int:pk>/', views.get_subcategory_data, name='get_subcategory_data'),
    path('ajax/subcategories/', views.ajax_subcategories, name='ajax_subcategories'),

    path('products/admin/', views.admin_products_list, name='admin_products_list'),
    path('products/vendors/', views.vendor_products_list, name='vendor_products_list'),
    path('products/add/', views.add_product_page, name='add_product_page'),
    path('products/<int:pk>/edit/', views.edit_product_page, name='edit_product_page'),
    path('products/<int:pk>/delete/', views.delete_product, name='delete_product'),
    path('products/<int:pk>/detail/', views.product_detail, name='product_detail'),
    path('products/<int:pk>/data/', views.get_product_data, name='get_product_data'),
    path('products/image/<int:pk>/delete/', views.delete_product_image, name='delete_product_image'),
    path('products/<int:pk>/generate-barcode/', views.generate_barcode, name='generate_barcode'),


    path('services/admin/', views.admin_services_list, name='admin_services_list'),
    path('services/vendors/', views.vendor_services_list, name='vendor_services_list'),
    path('services/add/', views.add_service_page, name='add_service_page'),
    path('services/<int:pk>/edit/', views.edit_service_page, name='edit_service_page'),
    path('services/<int:pk>/delete/', views.delete_service, name='delete_service'),
    path('services/<int:pk>/detail/', views.service_detail, name='service_detail'),
    # path('services/<int:pk>/data/', views.get_service_data, name='get_service_data'),

    path('units/', views.units_list, name='units_list'),
    path('units/add/', views.add_unit, name='add_unit'),
    path('units/edit/<int:pk>/', views.edit_unit, name='edit_unit'),
    path('units/delete/<int:pk>/', views.delete_unit, name='delete_unit'),
    path('units/get/<int:pk>/', views.get_unit_data, name='get_unit_data'),

    path('variant-attributes/', views.variant_attributes, name='variant_attributes'),
    path('variant-attributes/add/', views.add_variant_attribute, name='add_variant_attribute'),
    path('variant-attributes/<int:pk>/edit/', views.edit_variant_attribute, name='edit_variant_attribute'),
    path('variant-attributes/<int:pk>/delete/', views.delete_variant_attribute, name='delete_variant_attribute'),

    # --- Collections ---
    path('collections/', views.collections_list, name='collections_list'),
    path('collections/add/', views.add_collection, name='add_collection'),
    path('collections/edit/<int:pk>/', views.edit_collection, name='edit_collection'),
    path('collections/delete/<int:pk>/', views.delete_collection, name='delete_collection'),
    path('collections/view/<int:pk>/', views.view_collection, name='view_collection'),
    path('collections/remove-product/<int:pk>/', views.remove_collection_product, name='remove_collection_product'),
    path('collections/add-products/<int:pk>/', views.add_products_to_collection, name='add_products_to_collection'),
    path('collections/search-products/', views.collection_search_products, name='collection_search_products'),

    # --- Orders & Sales ---
    path('orders/admin/', views.sales_list, name='sales_list'),
    path('orders/vendor/', views.vendor_orders, name='vendor_orders'),
    path('orders/<int:id>/', views.order_detail, name='order_detail'),
    path('orders/<int:id>/update-status/', views.update_order_status, name='update_order_status'),
    path('orders/<int:id>/update-shipping/', views.update_shipping, name='update_shipping'),
    path('orders/<int:id>/update-payment/', views.update_payment_status, name='update_payment_status'),
    
    path('sales-returns/', views.sales_return_list, name='sales_return_list'),
    path('sales-return/<int:pk>/update-status/',views.update_sales_return_status,name='update_sales_return_status'),
    path('vendor-sales-returns/',views.admin_vendor_sales_returns,name='admin_vendor_sales_returns'),
    # path('sales-returns/add/', views.add_sales_return, name='add_sales_return'),
    # path('sales-returns/edit/<int:pk>/', views.edit_sales_return, name='edit_sales_return'),
    # path('sales-returns/delete/<int:pk>/', views.delete_sales_return, name='delete_sales_return'),
    path('sales-returns/data/<int:pk>/', views.get_sales_return_data, name='get_sales_return_data'),
    path('sales-returns/product-search/', views.get_product_for_return, name='get_product_for_return'),

    path('invoices/', views.invoices_list, name='invoices_list'),

    # --- Marketing & Coupons ---
    path('coupons/', views.coupon_list, name='coupon_list'),
    path('edit-coupon/<int:id>/', views.edit_coupon, name='edit_coupon'),
    path('delete-coupon/<int:id>/', views.delete_coupon, name='delete_coupon'),

    path('discounts/', views.discounts_list, name='discounts_list'),
    path('discounts/add/', views.add_discount, name='add_discount'),
    path('discounts/edit/<int:pk>/', views.edit_discount, name='edit_discount'),
    path('discounts/delete/<int:pk>/', views.delete_discount, name='delete_discount'),
    path('discounts/data/<int:pk>/', views.get_discount_data, name='get_discount_data'),

    path('gift-cards/', views.gift_cards_list, name='gift_cards_list'),
    path('gift-cards/add/', views.add_gift_card, name='add_gift_card'),
    path('gift-cards/<int:pk>/edit/', views.edit_gift_card, name='edit_gift_card'),
    path('gift-cards/<int:pk>/delete/', views.delete_gift_card, name='delete_gift_card'),
    path('gift-cards/<int:pk>/data/', views.get_gift_card_data, name='get_gift_card_data'),
    path('gift-cards/<int:pk>/detail/', views.gift_card_detail_data, name='gift_card_detail_data'),

    # --- Finance & Wallet ---
    path('bank-accounts/', views.bank_accounts, name='bank_accounts'),
    path('bank-accounts/add/', views.add_bank_account, name='add_bank_account'),
    path('bank-accounts/edit/<int:pk>/', views.edit_bank_account, name='edit_bank_account'),
    path('bank-accounts/delete/<int:pk>/', views.delete_bank_account, name='delete_bank_account'),
    path('bank-accounts/data/<int:pk>/', views.get_bank_account_data, name='get_bank_account_data'),

    path('account-types/add/', views.add_account_type, name='add_account_type'),
    path('account-types/edit/<int:pk>/', views.edit_account_type, name='edit_account_type'),
    path('account-types/delete/<int:pk>/', views.delete_account_type, name='delete_account_type'),
    path('account-types/data/<int:pk>/', views.get_account_type_data, name='get_account_type_data'),

    path('money-transfer/', views.money_transfer, name='money_transfer'),
    path('money-transfer/<int:pk>/status/', views.update_transfer_status, name='update_transfer_status'),
    path('money-transfer/<int:pk>/delete/', views.delete_transfer, name='delete_transfer'),
    path('money-transfer/<int:pk>/data/', views.get_transfer_data, name='get_transfer_data'),

    path('wallet/', views.vendor_wallet_list, name='vendor_wallet_list'),
    path('wallet/<int:vendor_id>/', views.vendor_wallet_detail, name='vendor_wallet_detail'),
    path('wallet/<int:vendor_id>/payout/', views.add_payout, name='add_payout'),
    path('wallet/payout/<int:pk>/delete/', views.delete_payout, name='delete_payout'),
    path('wallet/<int:vendor_id>/', views.vendor_wallet_detail, name='vendor_wallet_detail'),
    path('account-statements/', views.account_statements, name='account_statements'),
    path('vendor/<int:vendor_id>/payouts/', views.vendor_payouts, name='vendor_payouts'),
    path('vendor/<int:vendor_id>/payouts/<int:year>/<int:month>/',views.vendor_payout_month_detail,name='vendor_payout_month_detail'),
    # --- Reports ---
    path('sales-report/', views.sales_report, name='sales_report'),
    path('booking-report/',views.booking_report, name='booking_report'),
    path('best-sellers/', views.best_seller, name='best_seller'),
    path('invoice-report/', views.invoice_report, name='invoice_report'),
    path('customer-report/', views.customer_report, name='customer_report'),
    path('product-report/', views.product_report, name='product_report'),
    path('service-report/',views.service_report,name='service_report'),
    path('expense-report/', views.expense_report, name='expense_report'),
    path('income-report/', views.income_report, name='income_report'),
    path('profit-and-loss/', views.profit_and_loss, name='profit_and_loss'),
    path('annual-report/', views.annual_report, name='annual_report'),

    # --- Subscription Plans ---
    path('plans/', views.plans_list, name='plans_list'),
    path('plans/add/', views.add_plan, name='add_plan'),
    path('plans/edit/<int:pk>/', views.edit_plan, name='edit_plan'),
    path('plans/delete/<int:pk>/', views.delete_plan, name='delete_plan'),
    path('plans/get/<int:pk>/', views.get_plan_data, name='get_plan_data'),
    path('plans/<int:pk>/detail/', views.plan_detail, name='plan_detail'),

    # --- Reviews ---
    path('reviews/', views.reviews_list, name='reviews_list'),
    # path('reviews/add/', views.add_review, name='add_review'),
    path('reviews/edit/<int:pk>/', views.edit_review, name='edit_review'),
    path('reviews/delete/<int:pk>/', views.delete_review, name='delete_review'),
    path('reviews/bulk-action/', views.bulk_review_action, name='bulk_review_action'),
    path('reviews/data/<int:pk>/', views.get_review_data, name='get_review_data'),
    path('reviews/detail/<int:pk>/', views.review_detail, name='review_detail'),

    # --- System & Business Settings ---
    path('settings/', views.settings, name='settings'),
    path('settings/change-password/', views.change_password, name='change_password'),
    path('settings/delete-account/', views.delete_account, name='delete_account'),

    path('business-categories/', views.business_category_list, name='business_category_list'),
    path('business-categories/edit/<int:id>/', views.edit_business_category, name='edit_business_category'),
    path('business-categories/delete/<int:id>/', views.delete_business_category, name='delete_business_category'),

    # ----Service Category---
    path('service-category/', views.service_category, name='service_category'),
    path('service-category/add/', views.service_category_add, name='service_category_add'),
    path('service-category/edit/<int:category_id>/', views.service_category_edit, name='service_category_edit'),
    path('service-category/delete/<int:category_id>/', views.service_category_delete, name='service_category_delete'),

    path('admin-bookings/',views.admin_bookings,name='admin_bookings' ),
    path('vendor-bookings/',views.vendor_bookings, name='admin_vendor_bookings'),
    path('service-booking/<int:pk>/', views.service_booking_detail, name='service_booking_detail'), 

    path('refund-orders/',views.refund_orders,name='refund_orders'),
    path('refund-details/<int:request_id>/',views.admin_refund_detail,name='admin_refund_detail'),
    path('orders/<int:id>/update-refund/',views.update_order_refund_status,name='update_order_refund_status'),
    
    path('orders/cancellation/<int:request_id>/review/',views.review_order_cancellation,name='review_order_cancellation'),
    path('orders/cancellation/<int:request_id>/refund/',views.update_cancellation_refund,name='update_cancellation_refund'),
    path('orders/cancellation/<int:request_id>/send-refund/',views.send_cancellation_refund_request,name='send_cancellation_refund_request'),

    path('banner/',views.admin_banner,name='admin_banner'),
    path('banner/add/',views.admin_banner_add,name='admin_banner_add'),
    path('banner/<int:banner_id>/detail/',views.admin_banner_detail,name='admin_banner_detail'),
    path('banner/<int:banner_id>/edit/',views.admin_banner_edit,name='admin_banner_edit'),
    path('banner/<int:banner_id>/delete/',views.admin_banner_delete,name='admin_banner_delete'),
    path('banner/<int:banner_id>/resubmit/',views.admin_banner_resubmit,name='admin_banner_resubmit'),
    path('vendor-banners/',views.admin_vendor_banners,name='admin_vendor_banners'),
    path('vendor-banner-detail/<int:banner_id>/',views.admin_vendor_banner_detail,name='admin_vendor_banner_detail'),
    path('vendor-banner/<int:banner_id>/approve/',views.admin_vendor_banner_approve,name='admin_vendor_banner_approve'),


    # -------- Quotations --------
    path('admin-quotations/', views.admin_quotations, name='admin_quotations'),
    path('vendor-quotations/', views.admin_vendor_quotations,name='admin_vendor_quotations'),
    path('admin-quotation-detail/<int:quotation_id>/',views.admin_quotation_detail,name='admin_quotation_detail'),
    path('admin-quotation-status-update/<int:quotation_id>/',views.admin_quotation_status_update,name='admin_quotation_status_update'),
    path('admin-quotation-convert-to-order/<int:quotation_id>/',views.admin_quotation_convert_to_order,name='admin_quotation_convert_to_order'),

    # ---------Notifications--------
    path('notifications/', views.admin_notifications, name='admin_notifications'),
    path('notifications/mark-all-read/', views.admin_mark_all_notifications_read, name='admin_mark_all_notifications_read'),
    path('notifications/open/<int:notification_id>/', views.open_admin_notification,name='open_admin_notification'),
    path('notifications/delete-all/', views.admin_delete_all_notifications, name='admin_delete_all_notifications'),
    path('notifications/delete/<int:notification_id>/', views.admin_delete_notification, name='admin_delete_notification'),
]