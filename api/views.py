from django.shortcuts import render
from django.db.models import Q

from app.models import *

from rest_framework import status
from rest_framework.generics import CreateAPIView,ListAPIView,RetrieveAPIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.filters import SearchFilter

from .serializers import *

# Create your views here.

class CustomerRegisterView(CreateAPIView):
    serializer_class = CustomerRegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            "message": "Customer registered successfully"
        }, status=status.HTTP_201_CREATED)

class CustomerLoginView(CreateAPIView):

    serializer_class = CustomerLoginSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return Response({
            "message": "Login successful"
        }, status=status.HTTP_200_OK)

class CustomerListView(ListAPIView):

    queryset = Customer_db.objects.all()
    serializer_class = CustomerRegisterSerializer


class CategoryListView(ListAPIView):

    queryset = Category_db.objects.filter(is_active = True)
    serializer_class = CategorySerializer


class CategoryRetrieveView(RetrieveAPIView):

    queryset = Category_db.objects.filter(is_active = True)
    serializer_class = CategorySerializer


class SubCategoryListView(ListAPIView):

    queryset = SubCategory_db.objects.filter(is_active = True)
    serializer_class = SubCategorySerializer

class SubCategoryRetrieveView(RetrieveAPIView):

    queryset = SubCategory_db.objects.filter(is_active = True)
    serializer_class = SubCategorySerializer


class ProductListView(ListAPIView):

    serializer_class = ProductSerializer

    def get_queryset(self):
        queryset = Product.objects.filter(status='active')

        category_id = self.request.query_params.get('category')

        if category_id:
            queryset = queryset.filter(category_id=category_id)

        subcategory_id = self.request.query_params.get('subcategory')
        if subcategory_id:
            queryset = queryset.filter(subcategory_id=subcategory_id)

        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(name__icontains = search)

        return queryset


class ProductDetailView(RetrieveAPIView):

    queryset = Product.objects.filter(status='active')
    serializer_class = ProductSerializer

    filter_backends = [SearchFilter]
    search_fields = ['name']

class ProductVariantValueListView(ListAPIView):

    # queryset = ProductVariantValue_db.objects.filter(product_id__status='active')

    serializer_class = ProductVariantValueSerializer
    def get_queryset(self):
        product_id = self.kwargs['product_id']

        return ProductVariantValue_db.objects.filter(
            product_id=product_id,
            product_id__status='active'
        )

# Customer Profile List

class CustomerProfileListView(ListAPIView):
    queryset = Customer_db.objects.filter(is_active=True)
    serializer_class = CustomerProfileSerializer


# Customer Profile Detail

class CustomerProfileView(RetrieveAPIView):
    queryset = Customer_db.objects.filter(is_active=True)
    serializer_class = CustomerProfileSerializer

# Banner List API
class BannerListView(ListAPIView):
    queryset = Banner_db.objects.filter(status='approved')
    serializer_class = BannerSerializer


# Banner Retrieve API
class BannerRetrieveView(RetrieveAPIView):
    queryset = Banner_db.objects.filter(status='approved')
    serializer_class = BannerSerializer


# Service List API

class ServiceListView(ListAPIView):
    serializer_class = ServiceSerializer

    def get_queryset(self):
        queryset = Service_db.objects.filter(status='active')

        category_id = self.request.query_params.get('category')
        home_service = self.request.query_params.get('home_service')
        service_mode = self.request.query_params.get('service_mode')
        search = self.request.query_params.get('search')

        if category_id:
            queryset = queryset.filter(service_category_id=category_id)

        if home_service is not None:
            queryset = queryset.filter(is_home_service=home_service.lower() == 'true')

        if service_mode:
            queryset = queryset.filter(service_mode=service_mode)

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search) |
                Q(tags__icontains=search)
            )

        return queryset


# Service Retrieve API
class ServiceRetrieveView(RetrieveAPIView):
    queryset = Service_db.objects.filter(status='active')
    serializer_class = ServiceSerializer

#service category ListView
class ServiceCategoryListView(ListAPIView):
    queryset = ServiceCategory_db.objects.filter(is_active=True)
    serializer_class = ServiceCategorySerializer

# service category RetrieveView
class ServiceCategoryRetrieveView(RetrieveAPIView):
    queryset = ServiceCategory_db.objects.filter(is_active=True)
    serializer_class = ServiceCategorySerializer
        

class ServiceImageListView(ListAPIView):
    serializer_class = ServiceImageSerializer

    def get_queryset(self):
        service_id = self.kwargs['service_id']
        return ServiceImage.objects.filter(service_id=service_id)    


class ServiceLocationListView(ListAPIView):
    serializer_class = ServiceLocationSerializer

    def get_queryset(self):
        service_id = self.kwargs['service_id']
        return ServiceLocation_db.objects.filter(service_id=service_id)


# View to list all service packages

class ServicePackageListView(ListAPIView):
    queryset = ServicePackage.objects.all()
    serializer_class = ServicePackageSerializer


# View to list packages of a particular service
class ServicePackageByServiceView(ListAPIView):
    serializer_class = ServicePackageSerializer

    def get_queryset(self):
        service_id = self.kwargs['service_id']
        return ServicePackage.objects.filter(service_id=service_id)

# View to list all service package points

class ServicePackagePointListView(ListAPIView):
    queryset = ServicePackagePoint.objects.all()
    serializer_class = ServicePackagePointSerializer


# View to list points of a particular package

class ServicePackagePointByPackageView(ListAPIView):
    serializer_class = ServicePackagePointSerializer

    def get_queryset(self):
        package_id = self.kwargs['package_id']
        return ServicePackagePoint.objects.filter(package_id=package_id)


# View to list service bookings of a particular customer

class ServiceBookingListView(ListAPIView):
    serializer_class = ServiceBookingSerializer

    def get_queryset(self):
        customer_id = self.request.query_params.get('customer_id')
        return ServiceBooking_db.objects.filter(
            customer_id=customer_id
        ).order_by('-created_at')

    
# View to list progress updates of a booking

class ServiceBookingProgressListView(ListAPIView):
    serializer_class = ServiceBookingProgressSerializer

    def get_queryset(self):
        booking_id = self.kwargs['booking_id']
        return ServiceBookingProgress_db.objects.filter(booking_id=booking_id)
    

# View to retrieve details of a particular service booking

class ServiceBookingRetrieveView(RetrieveAPIView):
    queryset = ServiceBooking_db.objects.all()
    serializer_class = ServiceBookingSerializer

