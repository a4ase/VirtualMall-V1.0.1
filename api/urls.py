from django.urls import path
from .views import *

urlpatterns = [

    # Customer Registration API
    path('customer-register/', CustomerRegisterView.as_view(), name='customer_register'),

    # Customer Login API
    path('customer-login/', CustomerLoginView.as_view(), name='customer_login'),

    # Customer List API
    path('customer-list/', CustomerListView.as_view()),

    # Customer Profile List
    path('customer-profiles/', CustomerProfileListView.as_view(), name='customer-profile-list'),
    
    # Customer Profile Detail
    path('customer-profile/<int:pk>/', CustomerProfileView.as_view(), name='customer-profile-detail'),
    
    # Customer Profile Update API
    path('customer-profile/update/<int:pk>/', CustomerProfileUpdateView.as_view(), name='customer-profile-update'),

    # Customer Address List API
    path('customer-addresses/', CustomerAddressListView.as_view(), name='customer-address-list'),

    # Customer Address Detail API
    path('customer-addresses/<int:pk>/', CustomerAddressDetailView.as_view(), name='customer-address-detail'),

    # Add Customer Address API
    path('customer-address-add/', CustomerAddressCreateView.as_view(), name='customer-address-add'),

    # Update Customer Address API
    path('customer-address-update/<int:pk>/', CustomerAddressUpdateView.as_view(), name='customer-address-update'),

    # Delete Customer Address API
    path('customer-address-delete/<int:pk>/', CustomerAddressDeleteView.as_view(), name='customer-address-delete'),


    

    # Category List API
    path('categories/',CategoryListView.as_view(),name='category_list'),

    # Retrieve category details by ID
    path('category/<int:pk>/',CategoryRetrieveView.as_view(),name='category-detail'),

    # Subcategory List API
    path('subcategories/',SubCategoryListView.as_view(),name='subcategory_list'),

    # Retrieve active subcategory details by ID
    path('subcategory/<int:pk>/',SubCategoryRetrieveView.as_view(),name='subcategory-detail'),





    # Product List API (Category, Subcategory filtering & Search)
    path('products/',ProductListView.as_view(), name='product_list'),

    # Retrieve product details by ID
    path('products/<int:pk>/',ProductDetailView.as_view(), name='product_detail'),

    # related products 
    path('products/<int:product_id>/related/',RelatedProductsView.as_view(),name='related-products'),

    # Product variant values list
    path('products/<int:product_id>/variants/',ProductVariantValueListView.as_view(),name='product-variants'), 

    # Product Images List API
    path('products/<int:product_id>/images/', ProductImageListView.as_view(), name='product-images'),




    #banner list
    path('banners/', BannerListView.as_view(), name='banner_list'),

    #banner detail
    path('banners/<int:id>/', BannerRetrieveView.as_view(), name='banner_detail'),





    # Service List, Search and Filter API
    path('services/', ServiceListView.as_view(), name='service-list'),

    # Service Retrieve API
    path('services/<int:pk>/', ServiceRetrieveView.as_view(), name='service-detail'),

    # Service Category List API
    path('service-categories/', ServiceCategoryListView.as_view(), name='service-category-list'),

    # Service Category Retrieve API
    path('service-categories/<int:pk>/', ServiceCategoryRetrieveView.as_view(), name='service-category-detail'),

    # Service Images List API
    path('services/<int:service_id>/images/', ServiceImageListView.as_view(), name='service-images'),

    # Service Locations List API
    path('services/<int:service_id>/locations/', ServiceLocationListView.as_view(), name='service-locations'),

    # All service packages
    path('service-packages/', ServicePackageListView.as_view(), name='service-package-list'),

    # Packages by service
    path('services/<int:service_id>/packages/', ServicePackageByServiceView.as_view(), name='service-packages'),

    # List all service package points
    path('service-package-points/', ServicePackagePointListView.as_view(), name='service-package-point-list'),

    # List points of a particular package
    path('service-packages/<int:package_id>/points/', ServicePackagePointByPackageView.as_view(), name='service-package-points'),



    # 1. Create Booking
    path('service-booking/create/', ServiceBookingCreateView.as_view()),

    # 2. Booking List
    path('service-booking/', ServiceBookingListView.as_view()),

    # 3. Booking Retrieve
    path('service-booking/<str:booking_id>/', ServiceBookingRetrieveView.as_view()),

    # 4. Booking Cancel
    path('service-booking/<str:booking_id>/cancel/', ServiceBookingCancelView.as_view()),

    # 5. Booking Progress
    path('service-booking/<str:booking_id>/progress/', ServiceBookingProgressListView.as_view()),

    # ==========================================
    # CUSTOMER ORDER URLS
    # ==========================================

    # CUSTOMER ORDER CREATE
    path('orders/create/',CustomerOrderCreateView.as_view(),name='customer_order_create'),

    # CUSTOMER ORDER LIST
    path('orders/',CustomerOrderListView.as_view(),name='customer_order_list'),

    # CUSTOMER ORDER DETAIL
    path('orders/<int:order_id>/',CustomerOrderDetailView.as_view(),name='customer_order_detail'),

    # CUSTOMER ORDER CANCEL
    path('orders/<int:order_id>/cancel/',CustomerCancelOrderView.as_view(),name='customer_order_cancel'),

    # CUSTOMER ORDER TRACKING
    path('orders/tracking/',CustomerOrderTrackingView.as_view(),name='customer_order_tracking'),


    # ==========================================
    # WISHLIST 
    # ==========================================

    path('wishlist/', WishlistListView.as_view(), name='wishlist'),

    path('wishlist/toggle/', WishlistToggleView.as_view(), name='wishlist_toggle'),


    # DUMMY CART API URLS

    path('cart/dummy/', DummyCartListView.as_view(), name='dummy_cart_list'),

    path('cart/dummy/add/', DummyCartAddView.as_view(), name='dummy_cart_add'),

    path('cart/dummy/update/<int:pk>/', DummyCartUpdateView.as_view(), name='dummy_cart_update'),

    path('cart/dummy/remove/<int:pk>/', DummyCartRemoveView.as_view(), name='dummy_cart_remove'),

    # Product-specific reviews
    path('products/<int:pk>/reviews/',ProductReviewListView.as_view(),name='product-reviews'),

    # Service-specific reviews
    path('services/<int:pk>/reviews/',ServiceReviewListView.as_view(),name='service-reviews'),


    # ==========================================
    # HOME PAGE 
    # ==========================================

    # Weekly Best Selling Categories API URL
    path('weekly-best-selling-categories/', WeeklyBestSellingCategoriesView.as_view(), name='weekly-best-selling-categories'),

    # Trending Products API URL
    path('trending-products/', TrendingProductsView.as_view(), name='trending-products'),

    # Top Banners API
    path('top-banners/',TopBannersView.as_view(),name='top-banners'),

    # Home Priority Banners API URL.
    path('home-priority-banners/',HomePriorityBannersView.as_view(),name='home-priority-banners'),

    # Home Normal Banners API URL
    path('home-normal-banners/',HomeNormalBannersView.as_view(),name='home-normal-banners'),

    # Home Banners Combination API URL
    path('home-banners/',HomeBannersView.as_view(),name='home-banners'),

    # Active Collections API URL
    path('active-collections/',ActiveCollectionsView.as_view(),name='active-collections'),

    # Active Discounts / Offers API URL
    path('active-discounts/',ActiveDiscountsView.as_view(),name='active-discounts'),

    # Home Categories API
    path('home-categories/',HomeCategoriesView.as_view(),name='home-categories'),

    # Latest Products API
    path('latest-products/',LatestProductsView.as_view(),name='latest-products'),

    # Home Services API
    path('home-services/',HomeServicesView.as_view(),name='home-services'),

    


]


