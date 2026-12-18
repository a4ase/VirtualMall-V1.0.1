from django.urls import path
from .views import *

urlpatterns = [

    
    path('customer-register/',CustomerRegisterView.as_view(),name='customer_register'),

    path('customer-login/',CustomerLoginView.as_view(), name='customer_login'),
    
    path('customer-list/',CustomerListView.as_view()),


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

    # Product variant values list
    path('products/<int:product_id>/variants/',ProductVariantValueListView.as_view(),name='product-variants'), 

    # Customer Profile List
    path('customer-profiles/', CustomerProfileListView.as_view(), name='customer-profile-list'),

    # Customer Profile Detail
   
    path('customer-profile/<int:pk>/', CustomerProfileView.as_view(), name='customer-profile-detail'),

    # Banner List
    path('banners/', BannerListView.as_view(), name='banner-list'),

    # Banner Retrieve
    path('banners/<int:pk>/', BannerRetrieveView.as_view(), name='banner-detail'),

    path('services/', ServiceListView.as_view(), name='service-list'),

    path('services/<int:pk>/', ServiceRetrieveView.as_view(), name='service-detail'),

    path('service-categories/', ServiceCategoryListView.as_view(), name='service-category-list'),

    path('service-categories/<int:pk>/', ServiceCategoryRetrieveView.as_view(), name='service-category-detail'),

    path('services/<int:service_id>/images/',ServiceImageListView.as_view(),name='service-images'),

    path('services/<int:service_id>/locations/', ServiceLocationListView.as_view(), name='service-locations'),

    # All service packages
    path('service-packages/', ServicePackageListView.as_view(), name='service-package-list'),

    # Packages by service
    path('services/<int:service_id>/packages/', ServicePackageByServiceView.as_view(), name='service-packages'),

    # List all service package points
    path('service-package-points/', ServicePackagePointListView.as_view(), name='service-package-point-list'),

    # List points of a particular package
    path('service-packages/<int:package_id>/points/', ServicePackagePointByPackageView.as_view(), name='service-package-points'),

    # API to list service bookings of a customer
    path('service-bookings/', ServiceBookingListView.as_view(), name='service-booking-list'),

    # List progress updates of a booking
    path('service-bookings/<int:booking_id>/progress/', ServiceBookingProgressListView.as_view(), name='service-booking-progress'),

    path('service-bookings/<int:pk>/', ServiceBookingRetrieveView.as_view(), name='service-booking-detail'),






]


