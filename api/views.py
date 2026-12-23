from django.shortcuts import render,get_object_or_404
from django.db.models import Q, Sum, Avg, Count
from django.utils import timezone
from django.db import transaction
# from django.core.exceptions import ValidationError

import uuid
from decimal import Decimal
import random

from app.models import *
from app.views import *

from rest_framework.views import APIView
from rest_framework import status
from rest_framework.generics import *
from rest_framework.response import Response
from rest_framework.filters import SearchFilter
from rest_framework.exceptions import ValidationError as DRFValidationError

from .serializers import *

from api.token import generate_token
from api.permissions import TokenBasedAuthentication


# Create your views here.

# ==========================================
# CUSTOMER APIs
# ==========================================


# Customer Registration API

class CustomerRegisterView(CreateAPIView):

    serializer_class = CustomerRegisterSerializer

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        customer = serializer.save()

        return Response({
            "message": "Customer registered successfully"
        }, status=status.HTTP_201_CREATED)


# Customer Login API

class CustomerLoginView(CreateAPIView):

    serializer_class = CustomerLoginSerializer

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        customer = serializer.validated_data['customer']

        tokenis = generate_token(customer.id)

        return Response({
            "success": True,
            "message": "Login successful",
            "token": tokenis,
            "customer_id": customer.id
        }, status=status.HTTP_200_OK)



# Customer List API

class CustomerListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerRegisterSerializer

    def get_queryset(self):
        return Customer_db.objects.filter(
            id=self.request.user_id
        )

# Customer Profile List

class CustomerProfileListView(ListAPIView):
    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerProfileSerializer

    def get_queryset(self):
        return Customer_db.objects.filter(
            id=self.request.user_id,
            is_active=True
        )
    
# Customer Profile Detail

class CustomerProfileView(RetrieveAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerProfileSerializer

    def get_queryset(self):
        return Customer_db.objects.filter(
            id=self.request.user_id,
            is_active=True
        )

# Customer Profile Update API

class CustomerProfileUpdateView(UpdateAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerProfileSerializer

    def get_queryset(self):
        return Customer_db.objects.filter(
            id=self.request.user_id,
            is_active=True
        )


# Customer Address List API

class CustomerAddressListView(ListAPIView):
    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        return CustomerAddress_db.objects.filter(
            customer_id=self.request.user_id
        )

# Customer Address Detail API

class CustomerAddressDetailView(RetrieveAPIView):
    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        return CustomerAddress_db.objects.filter(
            customer_id=self.request.user_id
        )


# Add Customer Address API

class CustomerAddressCreateView(CreateAPIView):
    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerAddressSerializer

    def perform_create(self, serializer):
        serializer.save(customer_id=self.request.user_id)

# Update Customer Address API

class CustomerAddressUpdateView(RetrieveUpdateAPIView):
    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        return CustomerAddress_db.objects.filter(
            customer_id=self.request.user_id
        )

# Delete Customer Address API

class CustomerAddressDeleteView(DestroyAPIView):
    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        return CustomerAddress_db.objects.filter(
            customer_id=self.request.user_id
        )

# ==========================================
# CATEGORY APIs
# ==========================================

# Category List API

class CategoryListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    queryset = Category_db.objects.filter(is_active=True)
    serializer_class = CategorySerializer


# Category Retrieve API

class CategoryRetrieveView(RetrieveAPIView):

    permission_classes = [TokenBasedAuthentication]

    queryset = Category_db.objects.filter(is_active=True)
    serializer_class = CategorySerializer


# Subcategory List API

class SubCategoryListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    queryset = SubCategory_db.objects.filter(is_active=True)
    serializer_class = SubCategorySerializer


# Subcategory Retrieve API

class SubCategoryRetrieveView(RetrieveAPIView):

    permission_classes = [TokenBasedAuthentication]

    queryset = SubCategory_db.objects.filter(is_active=True)
    serializer_class = SubCategorySerializer

# ==========================================
# PRODUCT LIST API
# ==========================================

class ProductListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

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
            queryset = queryset.filter(name__icontains=search)

        return queryset


# ==========================================
# PRODUCT DETAIL API
# ==========================================

class ProductDetailView(RetrieveAPIView):

    permission_classes = [TokenBasedAuthentication]

    queryset = Product.objects.filter(status='active')
    serializer_class = ProductSerializer


# ==========================================
# RELATED PRODUCTS API
# ==========================================

class RelatedProductsView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = ProductSerializer

    def get_queryset(self):

        product_id = self.kwargs['product_id']

        product = get_object_or_404(
            Product,
            id=product_id,
            status='active'
        )

        queryset = Product.objects.filter(
            status='active'
        ).exclude(id=product_id)

        if product.subcategory:

            queryset = queryset.filter(
                subcategory=product.subcategory
            )

        elif product.category:

            queryset = queryset.filter(
                category=product.category
            )

        else:

            queryset = queryset.none()

        return queryset


# ==========================================
# PRODUCT VARIANT VALUES API
# ==========================================

class ProductVariantValueListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = ProductVariantValueSerializer

    def get_queryset(self):

        product_id = self.kwargs['product_id']

        return ProductVariantValue_db.objects.filter(
            product_id=product_id,
            product_id__status='active'
        )


# ==========================================
# PRODUCT IMAGES LIST API
# ==========================================

class ProductImageListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = ProductImageSerializer

    def get_queryset(self):

        product_id = self.kwargs['product_id']

        return ProductImage.objects.filter(
            product_id=product_id,
            product_id__status='active'
        )

# ==========================================
# BANNER APIs
# ==========================================

# Banner List API

class BannerListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = BannerSerializer

    def get_queryset(self):
        today = timezone.localdate()

        # PRIORITY BANNERS
        priority_banners = []

        for position in [1, 2, 3]:
            banner = Banner_db.objects.filter(
                status='approved',
                banner_type='priority',
                order_id=position,
                payment_status__in=['paid', 'not_required'],
                start_date__lte=today,
                end_date__gte=today
            ).order_by(
                'approved_at',
                'created_at',
                'id'
            ).first()

            if banner:
                priority_banners.append(banner)

        # NORMAL BANNERS
        normal_banners = Banner_db.objects.filter(
            status='approved',
            banner_type='normal',
            start_date__lte=today,
            end_date__gte=today
        ).order_by('-created_at')

        # COMBINE PRIORITY + NORMAL
        return priority_banners + list(normal_banners)


# Banner Retrieve API

class BannerRetrieveView(RetrieveAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = BannerSerializer
    lookup_field = 'id'

    def get_queryset(self):
        today = timezone.localdate()

        return Banner_db.objects.filter(
            status='approved',
            start_date__lte=today,
            end_date__gte=today
        ).filter(
            Q(banner_type='normal') |
            Q(
                banner_type='priority',
                payment_status__in=['paid', 'not_required']
            )
        )


# ==========================================
# SERVICE APIs
# ==========================================

# Service List, Category Filter, Home Service Filter,
# Service Mode Filter and Search API

class ServiceListView(ListAPIView):
    permission_classes = [TokenBasedAuthentication]

    serializer_class = ServiceSerializer

    def get_queryset(self):
        queryset = Service_db.objects.filter(status='active')

        category_id = self.request.query_params.get('category')
        home_service = self.request.query_params.get('home_service')
        service_mode = self.request.query_params.get('service_mode')
        search = self.request.query_params.get('search')

        if category_id:
            queryset = queryset.filter(
                service_category_id=category_id
            )

        if home_service is not None:
            if home_service.lower() in ['true', 'false']:
                queryset = queryset.filter(
                    is_home_service=home_service.lower() == 'true'
                )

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
    permission_classes = [TokenBasedAuthentication]

    queryset = Service_db.objects.filter(status='active')
    serializer_class = ServiceSerializer


# Service Category List API

class ServiceCategoryListView(ListAPIView):
    permission_classes = [TokenBasedAuthentication]

    queryset = ServiceCategory_db.objects.filter(is_active=True)
    serializer_class = ServiceCategorySerializer


# Service Category Retrieve API

class ServiceCategoryRetrieveView(RetrieveAPIView):
    permission_classes = [TokenBasedAuthentication]

    queryset = ServiceCategory_db.objects.filter(is_active=True)
    serializer_class = ServiceCategorySerializer


# Service Images List API

class ServiceImageListView(ListAPIView):
    permission_classes = [TokenBasedAuthentication]

    serializer_class = ServiceImageSerializer

    def get_queryset(self):
        service_id = self.kwargs['service_id']

        service = get_object_or_404(
            Service_db,
            id=service_id,
            status='active'
        )

        return ServiceImage.objects.filter(service=service)


# Service Locations List API

class ServiceLocationListView(ListAPIView):
    permission_classes = [TokenBasedAuthentication]

    serializer_class = ServiceLocationSerializer

    def get_queryset(self):
        service_id = self.kwargs['service_id']

        service = get_object_or_404(
            Service_db,
            id=service_id,
            status='active'
        )

        return ServiceLocation_db.objects.filter(service=service)

# All Active Service Packages

class ServicePackageListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = ServicePackageSerializer

    def get_queryset(self):
        return ServicePackage.objects.filter(
            service__status='active'
        )

# All Active Service Package Points

class ServicePackagePointListView(ListAPIView):
    permission_classes = [TokenBasedAuthentication]

    serializer_class = ServicePackagePointSerializer

    def get_queryset(self):
        return ServicePackagePoint.objects.filter(
            package__service__status='active'
        )

# Packages of a Particular Service

class ServicePackageByServiceView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = ServicePackageSerializer

    def get_queryset(self):
        service_id = self.kwargs['service_id']

        service = get_object_or_404(
            Service_db,
            id=service_id,
            status='active'
        )

        return ServicePackage.objects.filter(service=service)

# Points of a Particular Package

class ServicePackagePointByPackageView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = ServicePackagePointSerializer

    def get_queryset(self):
        package_id = self.kwargs['package_id']

        package = get_object_or_404(
            ServicePackage,
            id=package_id,
            service__status='active'
        )

        return ServicePackagePoint.objects.filter(package=package)


# ==========================================
# CUSTOMER SERVICE BOOKING APIs
# ==========================================

# 1. CREATE SERVICE BOOKING API

class ServiceBookingCreateView(CreateAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = ServiceBookingCreateSerializer

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        booking = serializer.save()

        response_data = {
            "success": True,
            "message": "Your service booking has been submitted successfully.",
            "booking_id": booking.booking_id,
            "service_name": booking.service_name,
            "package_name": booking.package_name,
            "package_price": str(booking.package_price),
            "discount_amount": str(booking.discount_amount),
            "total_amount": str(booking.total_amount),
            "booking_status": booking.booking_status,
            "payment_status": booking.payment_status,
        }

        return Response(
            response_data,
            status=status.HTTP_201_CREATED
        )


# 2. CUSTOMER SERVICE BOOKING LIST API

class ServiceBookingListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = ServiceBookingSerializer

    def get_queryset(self):

        customer_id = self.request.user_id

        return ServiceBooking_db.objects.filter(
            customer_id=customer_id
        ).order_by('-created_at')


# 3. CUSTOMER SERVICE BOOKING DETAIL API

class ServiceBookingRetrieveView(RetrieveAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = ServiceBookingSerializer

    lookup_field = 'booking_id'
    lookup_url_kwarg = 'booking_id'

    def get_queryset(self):

        customer_id = self.request.user_id

        return ServiceBooking_db.objects.filter(
            customer_id=customer_id
        )


# 4. CUSTOMER SERVICE BOOKING CANCELLATION API

class ServiceBookingCancelView(GenericAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = ServiceBookingCancelSerializer

    lookup_field = 'booking_id'
    lookup_url_kwarg = 'booking_id'

    def get_queryset(self):

        customer_id = self.request.user_id

        return ServiceBooking_db.objects.filter(
            customer_id=customer_id
        )

    def post(self, request, *args, **kwargs):

        booking = self.get_object()

        if booking.booking_status in [
            'completed',
            'cancelled',
            'rejected',
            'cancel_requested'
        ]:

            return Response(
                {
                    "success": False,
                    "message": "This booking cannot be cancelled."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        booking.cancellation_note = serializer.validated_data.get(
            'cancellation_note', ''
        )

        booking.cancellation_status = 'pending'
        booking.booking_status = 'cancel_requested'
        booking.cancellation_requested_at = timezone.now()

        booking.save()

        return Response({
            "success": True,
            "message": "Cancellation request submitted successfully.",
            "booking_id": booking.booking_id,
            "booking_status": booking.booking_status,
            "cancellation_status": booking.cancellation_status
        }, status=status.HTTP_200_OK)


# 5. CUSTOMER SERVICE BOOKING PROGRESS API

class ServiceBookingProgressListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = ServiceBookingProgressSerializer

    def get_queryset(self):

        customer_id = self.request.user_id
        booking_id = self.kwargs['booking_id']

        get_object_or_404(
            ServiceBooking_db,
            booking_id=booking_id,
            customer_id=customer_id
        )

        return ServiceBookingProgress_db.objects.filter(
            booking__booking_id=booking_id,
            booking__customer_id=customer_id
        ).order_by('-created_at')

# ==========================================
# CUSTOMER ORDER CREATE API
# ==========================================

class CustomerOrderCreateView(APIView):

    permission_classes = [TokenBasedAuthentication]

    def post(self, request):

        # 1. CHECK CUSTOMER TOKEN

        customer_id = request.user_id

        customer = Customer_db.objects.filter(
            id=customer_id,
            is_active=True
        ).first()

        if not customer:
            return Response({
                'success': False,
                'message': 'Customer not found.'
            }, status=404)

        # 2. VALIDATE CHECKOUT DETAILS

        serializer = CustomerOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        email = data['email'].strip()
        first_name = data['first_name'].strip()
        last_name = data.get('last_name', '').strip()
        phone = data['phone'].strip()
        address = data['address'].strip()
        landmark = data.get('landmark', '').strip()
        city = data['city'].strip()
        state = data['state'].strip()
        pincode = data['pincode'].strip()
        order_notes = data.get('order_notes', '').strip()
        payment_method = data.get('payment_method', 'cod')

        shipping_name = f"{first_name} {last_name}".strip()

        if not all([
            email, first_name, phone,
            address, city, state, pincode
        ]):
            return Response({
                'success': False,
                'message': 'Please fill all required billing details.'
            }, status=400)

        if not data['terms']:
            return Response({
                'success': False,
                'message': 'Please accept terms and conditions.'
            }, status=400)

        if payment_method != 'cod':
            return Response({
                'success': False,
                'message': 'Invalid payment method.'
            }, status=400)

        # 3. GET PRODUCTS FROM REQUEST BODY

        order_items = data['items']

        try:
            with transaction.atomic():

                verified_products = []

                # 4. VERIFY PRODUCTS AND STOCK

                for item in order_items:

                    product_id = item['product'].id
                    quantity = item['quantity']

                    try:
                        product = Product.objects.select_for_update(
                            of=('self',)
                        ).select_related(
                            'vendor'
                        ).get(
                            id=product_id,
                            status='active'
                        )

                    except Product.DoesNotExist:
                        raise ValueError(
                            f'Product ID {product_id} is unavailable.'
                        )

                    if quantity < 1:
                        raise ValueError(
                            f'Invalid quantity for {product.name}.'
                        )

                    if product.stock < quantity:
                        raise ValueError(
                            f'Insufficient stock for {product.name}.'
                        )

                    if not product.added_by_admin and not product.vendor:
                        raise ValueError(
                            f'Vendor information missing for {product.name}.'
                        )

                    # 5. GET LATEST VALID DISCOUNT

                    discount = get_product_discount(product)
                    unit_discount = Decimal('0.00')

                    if discount:
                        price_data = discount.calculate_discount(product.price)

                        unit_discount = price_data[
                            'discount_amount'
                        ].quantize(Decimal('0.01'))

                    total_item_discount = unit_discount * quantity
                    original_subtotal = product.price * quantity

                    verified_products.append({
                        'product': product,
                        'quantity': quantity,
                        'discount': discount,
                        'unit_discount': unit_discount,
                        'discount_amount': total_item_discount,
                        'original_subtotal': original_subtotal,
                        'final_subtotal': (
                            original_subtotal - total_item_discount
                        ),
                    })

                # 6. GROUP PRODUCTS BY ADMIN / VENDOR

                order_groups = {}

                for item in verified_products:

                    product = item['product']

                    if product.added_by_admin:
                        group_key = ('admin', None)
                    else:
                        group_key = ('vendor', product.vendor_id)

                    if group_key not in order_groups:
                        order_groups[group_key] = {
                            'order_type': group_key[0],
                            'vendor': (
                                product.vendor
                                if group_key[0] == 'vendor'
                                else None
                            ),
                            'items': [],
                            'subtotal': Decimal('0.00'),
                            'discount_amount': Decimal('0.00'),
                        }

                    order_groups[group_key]['items'].append(item)

                    order_groups[group_key]['subtotal'] += (
                        item['original_subtotal']
                    )

                    order_groups[group_key]['discount_amount'] += (
                        item['discount_amount']
                    )

                # 7. COMMON CHECKOUT REFERENCE

                checkout_group_id = f"CHK-{uuid.uuid4().hex.upper()}"

                # 8. SAVE CUSTOMER ADDRESS

                has_saved_address = CustomerAddress_db.objects.filter(
                    customer=customer
                ).exists()

                CustomerAddress_db.objects.get_or_create(
                    customer=customer,
                    full_name=shipping_name,
                    phone=phone,
                    address=address,
                    landmark=landmark,
                    city=city,
                    state=state,
                    pincode=pincode,
                    defaults={
                        'address_type': 'home',
                        'is_default': not has_saved_address,
                    }
                )

                # 9. CREATE SEPARATE ORDERS

                created_orders = []

                for group in order_groups.values():

                    original_total = group['subtotal']
                    group_discount = group['discount_amount']
                    shipping_charge = Decimal('0.00')

                    final_total = (
                        original_total
                        - group_discount
                        + shipping_charge
                    )

                    order = Order_db.objects.create(
                        checkout_group_id=checkout_group_id,
                        customer=customer,
                        order_type=group['order_type'],
                        vendor=group['vendor'],
                        subtotal=original_total,
                        discount_amount=group_discount,
                        shipping_charge=shipping_charge,
                        total_amount=final_total,
                        payment_method='cod',
                        payment_status='unpaid',
                        is_paid=False,
                        order_status='pending',
                        shipping_status='not_shipped',
                        shipping_name=shipping_name,
                        shipping_email=email,
                        shipping_phone=phone,
                        shipping_address=address,
                        shipping_landmark=landmark,
                        shipping_city=city,
                        shipping_state=state,
                        shipping_pincode=pincode,
                        customer_note=order_notes,
                    )

                    # 10. CREATE ORDER ITEMS AND UPDATE STOCK

                    for item in group['items']:

                        product = item['product']
                        quantity = item['quantity']

                        OrderItem_db.objects.create(
                            order=order,
                            product=product,
                            vendor=(
                                group['vendor']
                                if group['order_type'] == 'vendor'
                                else None
                            ),
                            product_name=product.name,
                            product_sku=getattr(product, 'sku', ''),
                            product_image=(
                                product.cover_image.url
                                if product.cover_image
                                else ''
                            ),
                            unit_price=product.price,
                            quantity=quantity,
                            discount_amount=item['discount_amount'],
                            tax_amount=Decimal('0.00'),
                        )

                        product.stock -= quantity
                        product.save(update_fields=['stock'])

                    # 11. CALCULATE ORDER TYPE AND COMMISSION

                    order.calculate_order_type()
                    order.calculate_commission()

                    created_orders.append({
                        'order_id': order.id,
                        'order_number': order.order_number,
                        'order_type': order.order_type,
                        'total_amount': str(order.total_amount),
                    })

            return Response({
                'success': True,
                'message': 'Order placed successfully.',
                'checkout_group_id': checkout_group_id,
                'orders': created_orders,
            }, status=201)

        except (ValueError, TypeError) as e:
            return Response({
                'success': False,
                'message': str(e),
            }, status=400)


# ==========================================
# CUSTOMER ORDER LIST API
# ==========================================

class CustomerOrderListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerOrderDetailSerializer

    def get_queryset(self):

        # GET LOGGED-IN CUSTOMER ORDERS ONLY

        return Order_db.objects.filter(
            customer_id=self.request.user_id
        ).prefetch_related(
            'items'
        ).order_by('-created_at')


# ==========================================
# CUSTOMER ORDER DETAIL API
# ==========================================

class CustomerOrderDetailView(RetrieveAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = CustomerOrderDetailSerializer
    lookup_field = 'id'
    lookup_url_kwarg = 'order_id'

    def get_queryset(self):

        # GET ORDER BELONGING TO LOGGED-IN CUSTOMER ONLY

        return Order_db.objects.filter(
            customer_id=self.request.user_id
        ).prefetch_related('items')


# ==========================================
# CUSTOMER ORDER CANCEL API
# ==========================================

class CustomerCancelOrderView(APIView):

    permission_classes = [TokenBasedAuthentication]

    def post(self, request, order_id):

        # 1. GET LOGGED-IN CUSTOMER ID FROM TOKEN

        customer_id = request.user_id

        serializer = CustomerOrderCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reason = serializer.validated_data['cancellation_reason'].strip()

        if not reason:
            return Response({
                'success': False,
                'message': 'Please provide a cancellation reason.'
            }, status=400)

        with transaction.atomic():

            # 2. GET ORDER BELONGING TO LOGGED-IN CUSTOMER

            order = get_object_or_404(
                Order_db.objects.select_for_update(),
                id=order_id,
                customer_id=customer_id
            )

            if order.order_status not in ['pending', 'confirmed']:
                return Response({
                    'success': False,
                    'message': 'This order cannot be cancelled at its current status.'
                }, status=400)

            restricted_shipping_statuses = [
                'dispatched',
                'in_transit',
                'out_for_delivery',
                'delivered',
            ]

            if order.shipping_status in restricted_shipping_statuses:
                return Response({
                    'success': False,
                    'message': 'This order has already entered shipping.'
                }, status=400)

            old_status = order.order_status

            order.order_status = 'cancelled'
            order.cancelled_at = timezone.now()
            order.cancellation_reason = reason

            order.save(update_fields=[
                'order_status',
                'cancelled_at',
                'cancellation_reason',
                'updated_at',
            ])

            # 3. CREATE ORDER STATUS HISTORY

            OrderStatusHistory_db.objects.create(
                order=order,
                old_status=old_status,
                new_status='cancelled',
                changed_by=None,
                note=f"Cancelled by customer. Reason: {reason}"
            )

            # 4. CHECK ORDER ITEMS

            order_items = list(
                order.items.select_related(
                    'product',
                    'vendor'
                ).all()
            )

            # 5. ADMIN PRODUCT REFUND REQUEST

            admin_items = [
                item for item in order_items
                if item.is_admin_product()
            ]

            if admin_items and order.payment_status == 'paid':

                admin_refund_amount = sum(
                    (item.line_total for item in admin_items),
                    Decimal('0.00')
                )

                OrderRefundRequest_db.objects.get_or_create(
                    order=order,
                    vendor=None,
                    defaults={
                        'refund_amount': admin_refund_amount,
                        'request_status': 'pending',
                        'refund_status': 'pending',
                        'refund_requested': True,
                        'request_note': (
                            f"Automatic Admin refund request. "
                            f"Customer cancellation reason: {reason}"
                        ),
                    }
                )

        return Response({
            'success': True,
            'message': 'Your order has been cancelled successfully.'
        }, status=200)

# ==========================================
# CUSTOMER ORDER TRACKING API
# ==========================================

class CustomerOrderTrackingView(APIView):

    permission_classes = [TokenBasedAuthentication]

    def post(self, request):

        # 1. GET LOGGED-IN CUSTOMER ID FROM TOKEN

        customer_id = request.user_id

        serializer = CustomerOrderTrackingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        entered_id = serializer.validated_data['order_id'].strip()
        entered_email = serializer.validated_data['billing_email'].strip().lower()

        # 2. VERIFY LOGGED-IN CUSTOMER

        customer = Customer_db.objects.filter(
            id=customer_id,
            is_active=True
        ).first()

        if not customer:
            return Response({
                'success': False,
                'message': 'Customer not found.'
            }, status=404)

        # 3. GET CUSTOMER ORDER

        order = Order_db.objects.filter(
            customer=customer
        ).filter(
            Q(order_id__iexact=entered_id) |
            Q(order_number__iexact=entered_id)
        ).first()

        if not order:
            return Response({
                'success': False,
                'message': 'Invalid Order ID or Billing Email.'
            }, status=404)

        # 4. VERIFY BILLING EMAIL

        allowed_emails = [
            (customer.email or '').lower(),
            (order.shipping_email or '').lower()
        ]

        if entered_email not in allowed_emails:
            return Response({
                'success': False,
                'message': 'Invalid Order ID or Billing Email.'
            }, status=400)

        # 5. GET ORDER STATUS HISTORY

        history = OrderStatusHistory_db.objects.filter(
            order=order
        ).order_by('changed_at')

        return Response({
            'success': True,
            'message': 'Order tracking details retrieved successfully.',
            'order_id': order.order_id,
            'order_number': order.order_number,
            'order_status': order.order_status,
            'shipping_status': order.shipping_status,
            'tracking_number': order.tracking_number,
            'shipping_carrier': order.shipping_carrier,
            'delivered_at': order.delivered_at,
            'status_history': [
                {
                    'old_status': item.old_status,
                    'new_status': item.new_status,
                    'note': item.note,
                    'changed_at': item.changed_at
                }
                for item in history
            ]
        }, status=200)




# ==========================================
# WISHLIST API
# ==========================================

class WishlistListView(APIView):

    def get(self, request):
        product_ids = request.session.get('wishlist_products', [])
        service_ids = request.session.get('wishlist_services', [])

        products = list(Product.objects.filter(id__in=product_ids))
        products.sort(key=lambda item: product_ids.index(item.id))

        services = list(
            Service_db.objects.filter(id__in=service_ids)
        )
        services.sort(key=lambda item: service_ids.index(item.id))

        return Response({
            'products': ProductSerializer(products, many=True).data,
            'services': ServiceSerializer(services, many=True).data,
            'wishlist_count': len(product_ids) + len(service_ids)
        })

class WishlistToggleView(APIView):

    def post(self, request):
        item_type = request.data.get('item_type')
        item_id = request.data.get('item_id')

        try:
            item_id = int(item_id)
        except (TypeError, ValueError):
            return Response(
                {'message': 'Invalid item ID'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if item_type == 'product':
            item = Product.objects.filter(
                id=item_id,
                status__in=['active', 'out_of_stock']
            ).first()
            session_key = 'wishlist_products'

        elif item_type == 'service':
            item = Service_db.objects.filter(
                id=item_id,
                status='active'
            ).first()
            session_key = 'wishlist_services'

        else:
            return Response(
                {'message': 'Invalid item type'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not item:
            return Response(
                {'message': 'Item not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        wishlist_items = request.session.get(session_key, [])

        if item_id in wishlist_items:
            wishlist_items.remove(item_id)
            action = 'removed'
            is_added = False
        else:
            wishlist_items.append(item_id)
            action = 'added'
            is_added = True

        request.session[session_key] = wishlist_items
        request.session.modified = True

        product_ids = request.session.get('wishlist_products', [])
        service_ids = request.session.get('wishlist_services', [])

        return Response({
            'success': True,
            'action': action,
            'is_added': is_added,
            'item_type': item_type,
            'item_id': item_id,
            'wishlist_count': len(product_ids) + len(service_ids),
            'message': f'Item {action} successfully.'
        })

# ==========================================
# DUMMY CART API
# ==========================================

# DUMMY CART LIST API

class DummyCartListView(ListAPIView):

    def list(self, request, *args, **kwargs):
        return Response({
            "success": True,
            "message": "Cart items fetched successfully.",
            "data": [
                {
                    "id": 1,
                    "product_id": 101,
                    "product_name": "Wireless Headphones",
                    "price": 1499.00,
                    "quantity": 2,
                    "subtotal": 2998.00
                },
                {
                    "id": 2,
                    "product_id": 102,
                    "product_name": "Smart Watch",
                    "price": 2499.00,
                    "quantity": 1,
                    "subtotal": 2499.00
                }
            ],
            "total_amount": 5497.00,
            "cart_count": 3
        }, status=status.HTTP_200_OK)


# DUMMY CART ADD API

class DummyCartAddView(CreateAPIView):

    def create(self, request, *args, **kwargs):
        product_id = request.data.get("product_id")
        quantity = request.data.get("quantity", 1)

        if not product_id:
            return Response({
                "success": False,
                "message": "Product ID is required."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            product_id = int(product_id)
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response({
                "success": False,
                "message": "Product ID and quantity must be valid integers."
            }, status=status.HTTP_400_BAD_REQUEST)

        if quantity < 1:
            return Response({
                "success": False,
                "message": "Quantity must be at least 1."
            }, status=status.HTTP_400_BAD_REQUEST)

        price = 1499.00

        return Response({
            "success": True,
            "message": "Product added to cart successfully.",
            "data": {
                "id": 1,
                "product_id": product_id,
                "product_name": "Wireless Headphones",
                "price": price,
                "quantity": quantity,
                "subtotal": price * quantity
            }
        }, status=status.HTTP_201_CREATED)

# DUMMY CART UPDATE API

class DummyCartUpdateView(UpdateAPIView):

    def update(self, request, *args, **kwargs):

        quantity = request.data.get("quantity")

        # Quantity validation
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response({
                "success": False,
                "message": "Quantity must be a valid integer."
            }, status=status.HTTP_400_BAD_REQUEST)

        if quantity < 1:
            return Response({
                "success": False,
                "message": "Quantity must be at least 1."
            }, status=status.HTTP_400_BAD_REQUEST)

        price = 1499.00

        return Response({
            "success": True,
            "message": "Cart quantity updated successfully.",
            "data": {
                "id": kwargs.get("pk"),
                "product_id": 101,
                "product_name": "Wireless Headphones",
                "price": price,
                "quantity": quantity,
                "subtotal": price * quantity
            }
        }, status=status.HTTP_200_OK)

# DUMMY CART REMOVE API

class DummyCartRemoveView(DestroyAPIView):

    def destroy(self, request, *args, **kwargs):
        return Response({
            "success": True,
            "message": "Product removed from cart successfully."
        }, status=status.HTTP_200_OK)
    

# ==========================================
# PRODUCT AND SERVICE REVIEWS APIs
# ==========================================

# API to retrieve all published reviews for a specific product

class ProductReviewListView(ListAPIView):
    
    permission_classes = [TokenBasedAuthentication]

    # Serializer used to return review details
    serializer_class = ReviewSerializer

    def get_queryset(self):

        # Get product ID from URL
        product_id = self.kwargs['pk']

        # Fetch published reviews for the selected product
        return Review.objects.filter(
            product_id=product_id,
            status='published'
        )

# API to retrieve all published reviews for a specific service
class ServiceReviewListView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    # Serializer used to return review details
    serializer_class = ReviewSerializer

    def get_queryset(self):

        # Get service ID from URL
        service_id = self.kwargs['pk']

        # Fetch published reviews for the selected service
        return Review.objects.filter(
            service_id=service_id,
            status='published'
        )

# ==========================================
# WEEKLY BEST-SELLING CATEGORIES API
# ==========================================

def attach_latest_offers(items, item_type, today, today_name, discounts=None, banners=None):
    items = list(items)
    if not items:
        return items

    relation = 'products' if item_type == 'product' else 'services'

    if discounts is None:
        discounts = Discount.objects.filter(
            is_active=True, valid_from__lte=today, valid_till__gte=today
        ).prefetch_related(relation)

    if banners is None:
        banners = Banner_db.objects.filter(
            status='approved',
            start_date__lte=today,
            end_date__gte=today
        ).prefetch_related(relation)

    offers_map = {}

    for discount in discounts:
        days = discount.get_valid_days_list()
        if days and today_name.lower() not in [d.lower() for d in days]:
            continue

        for item in getattr(discount, relation).all():
            vendor_id = (item.vendor_id if not item.added_by_admin else None) if item_type == 'product' else item.vendor_id
            if discount.vendor_id == vendor_id:
                offers_map.setdefault(item.id, []).append((discount.created_at, discount.id, 'discount', discount))

    for banner in banners:
        for item in getattr(banner, relation).all():
            offers_map.setdefault(item.id, []).append((banner.created_at, banner.id, 'banner', banner))

    for item in items:
        item.offer_source = item.offer_id = item.offer_name = item.offer_badge = ''
        item.offer_discount_amount = Decimal('0.00')
        item.offer_final_price = item.price

        offers = offers_map.get(item.id, [])
        if not offers:
            continue

        banner_offers = [o for o in offers if o[2] == 'banner']
        if banner_offers:
            _, _, source, offer = max(banner_offers, key=lambda x: (x[0], x[1]))
        else:
            _, _, source, offer = max(offers, key=lambda x: (x[0], x[1]))

        if source == 'banner':
            value, offer_type, offer_name = offer.offer_amount, offer.offer_type, offer.title
            discount_amount = item.price * value / Decimal('100') if offer_type == 'percentage' else value
        else:
            result = offer.calculate_discount(item.price)
            discount_amount, offer_type, value, offer_name = result['discount_amount'], offer.discount_type, offer.value, offer.name

        item.offer_source, item.offer_id, item.offer_name = source, offer.id, offer_name
        item.offer_discount_amount = min(discount_amount, item.price)
        item.offer_final_price = item.price - item.offer_discount_amount
        item.offer_badge = f'{value:.0f}%' if offer_type == 'percentage' else f'₹{value:.0f}'
    return items


class WeeklyBestSellingCategoriesView(APIView):

    permission_classes = [TokenBasedAuthentication]

    def get(self, request):

        today = timezone.localdate()
        today_name = today.strftime('%A')

        valid_discounts = list(
            Discount.objects.filter(
                is_active=True,
                valid_from__lte=today,
                valid_till__gte=today
            ).prefetch_related('products', 'services')
        )
        random.shuffle(valid_discounts)

        offer_banners = list(
            Banner_db.objects.filter(
                status='approved',
                start_date__lte=today,
                end_date__gte=today
            ).prefetch_related('products', 'services')
        )

        valid_order_statuses = [
            'pending', 'confirmed', 'processing',
            'shipped', 'delivered'
        ]
        valid_payment_statuses = [
            'unpaid', 'paid', 'partial'
        ]

        popular_categories = Category_db.objects.filter(
            is_active=True
        ).annotate(
            total_orders=Sum(
                'products__order_items__quantity',
                filter=Q(
                    products__order_items__order__order_status__in=valid_order_statuses,
                    products__order_items__order__payment_status__in=valid_payment_statuses
                )
            )
        ).filter(
            total_orders__gt=0
        ).order_by(
            '-total_orders', 'name'
        )[:4]

        for category in popular_categories:

            weekly_products = Product.objects.filter(
                category=category,
                status='active',
                stock__gt=0
            ).annotate(
                total_sold=Sum(
                    'order_items__quantity',
                    filter=Q(
                        order_items__order__order_status__in=valid_order_statuses,
                        order_items__order__payment_status__in=valid_payment_statuses
                    )
                )
            ).filter(
                total_sold__gt=0
            ).select_related(
                'category',
                'subcategory',
                'unit',
                'vendor'
            ).order_by(
                '-total_sold'
            )[:6]

            category.weekly_products = attach_latest_offers(
                weekly_products,
                'product',
                today,
                today_name,
                valid_discounts,
                offer_banners
            )

        serializer = WeeklyBestSellingCategorySerializer(
            popular_categories,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

# ==========================================
# TRENDING PRODUCTS API
# ==========================================

class TrendingProductsView(APIView):

    permission_classes = [TokenBasedAuthentication]

    def get(self, request):

        today = timezone.localdate()
        today_name = today.strftime('%A')

        valid_discounts = list(
            Discount.objects.filter(
                is_active=True,
                valid_from__lte=today,
                valid_till__gte=today
            ).prefetch_related('products', 'services')
        )
        random.shuffle(valid_discounts)

        offer_banners = list(
            Banner_db.objects.filter(
                status='approved',
                start_date__lte=today,
                end_date__gte=today
            ).prefetch_related('products', 'services')
        )

        trending_products = Product.objects.filter(
            status='active',
            stock__gt=0
        ).annotate(
            total_sold=Sum(
                'order_items__quantity',
                filter=Q(
                    order_items__order__order_status__in=[
                        'confirmed',
                        'processing',
                        'shipped',
                        'delivered'
                    ],
                    order_items__order__payment_status__in=[
                        'paid',
                        'partial'
                    ]
                )
            )
        ).filter(
            total_sold__gt=0
        ).select_related(
            'category',
            'subcategory',
            'unit',
            'vendor'
        ).order_by(
            '-total_sold'
        )[:8]

        trending_products = attach_latest_offers(
            trending_products,
            'product',
            today,
            today_name,
            valid_discounts,
            offer_banners
        )

        serializer = HomeProductSerializer(
            trending_products,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

# ==========================================
# TOP BANNERS API
# ==========================================

class TopBannersView(ListAPIView):

    # Customer authentication
    permission_classes = [TokenBasedAuthentication]

    # Reuse existing BannerSerializer
    serializer_class = BannerSerializer

    def get_queryset(self):

        # Get current local date
        today = timezone.localdate()

        # Fetch approved banners that are currently valid
        # Only banners with order_id 1 or 2 and linked services
        top_banners = Banner_db.objects.filter(
            status='approved',
            payment_status__in=['paid', 'not_required'],
            order_id__in=[1, 2],
            start_date__lte=today,
            end_date__gte=today,
            services__isnull=False
        ).distinct().order_by('order_id')[:2]

        return top_banners

# ==========================================
# HOME PRIORITY BANNERS API
# ==========================================

class HomePriorityBannersView(APIView):

    # Allow access only through token-based authentication.
    permission_classes = [TokenBasedAuthentication]

    def get(self, request):

        # Get today's date for banner validity checking.
        today = timezone.localdate()

        # Store the selected priority banners.
        home_priority_banners = []

        # Fetch priority banners for positions 1, 2 and 3.
        for position in [1, 2, 3]:

            banner = Banner_db.objects.filter(
                status='approved',  # Only approved banners.
                banner_type='priority',  # Only priority banners.
                order_id=position,  # Match the current position.
                start_date__lte=today,  # Banner should have started.
                end_date__gte=today  # Banner should not have expired.
            ).order_by(
                'approved_at', 'created_at', 'id'
            ).first()  

            # Add the banner only if a matching banner exists.
            if banner:
                home_priority_banners.append(banner)

        # Convert the selected banners into JSON response.
        serializer = BannerSerializer(
            home_priority_banners,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# ==========================================
# HOME NORMAL BANNERS API
# ==========================================

class HomeNormalBannersView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    # Use the existing banner serializer.
    serializer_class = BannerSerializer

    def get_queryset(self):

        # Get today's date.
        today = timezone.localdate()

        # Fetch only approved and currently valid normal banners.
        home_normal_banners = Banner_db.objects.filter(
            status='approved',
            banner_type='normal',
            start_date__lte=today,
            end_date__gte=today
        ).order_by('-created_at')

        return home_normal_banners

# ==========================================
# HOME BANNERS COMBINATION API
# ==========================================

class HomeBannersView(APIView):

    permission_classes = [TokenBasedAuthentication]

    def get(self, request):

        # Get today's date for banner validity checking.
        today = timezone.localdate()

        # Fetch priority banners for positions 1, 2 and 3.
        home_priority_banners = []

        for position in [1, 2, 3]:

            banner = Banner_db.objects.filter(
                status='approved',
                banner_type='priority',
                order_id=position,
                start_date__lte=today,
                end_date__gte=today
            ).order_by(
                'approved_at', 'created_at', 'id'
            ).first()

            # Add the banner if a matching banner exists.
            if banner:
                home_priority_banners.append(banner)

        # Fetch all valid normal banners.
        home_normal_banners = Banner_db.objects.filter(
            status='approved',
            banner_type='normal',
            start_date__lte=today,
            end_date__gte=today
        ).order_by('-created_at')

        # Combine priority banners first, followed by normal banners.
        home_banners = home_priority_banners + list(home_normal_banners)

        # Serialize the combined banner list.
        serializer = BannerSerializer(
            home_banners,
            many=True
        )

        # Return the combined banner response.
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

# ==========================================
# ACTIVE COLLECTIONS API
# ==========================================

class ActiveCollectionsView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]

    serializer_class = CollectionHomeSerializer

    def get_queryset(self):

        # Get today's date for expiry validation.
        today = timezone.localdate()

        # Fetch only active collections created by admin.
        collections = Collection_db.objects.filter(
            created_by='admin',
            vendor__isnull=True,
            status='show'
        ).filter(
            # Include collections without expiry or with valid expiry.
            Q(expiry_date__isnull=True) |
            Q(expiry_date__gte=today)
        ).order_by('order_id')

        return collections

# ==========================================
# ACTIVE DISCOUNTS / OFFERS API
# ==========================================

class ActiveDiscountsView(APIView):

    permission_classes = [TokenBasedAuthentication]

    def get(self, request):

        # Get today's date and weekday.
        today = timezone.localdate()
        today_name = today.strftime('%A')

        # Fetch active discounts within the valid date range.
        valid_discounts = list(
            Discount.objects.filter(
                is_active=True,
                valid_from__lte=today,
                valid_till__gte=today
            ).prefetch_related(
                'products',
                'services'
            )
        )

        # Shuffle discounts as in the original index() function.
        random.shuffle(valid_discounts)

        # ------------------------------------------
        # VALIDATE APPLICABLE WEEKDAYS
        # ------------------------------------------

        applicable_discounts = []

        for discount in valid_discounts:

            # Include discounts available on all days.
            # Otherwise, check whether today is an applicable day.
            days = discount.get_valid_days_list()

            if days and today_name.lower() not in [
                day.lower() for day in days
            ]:
                continue

            applicable_discounts.append(discount)

        # ------------------------------------------
        # FETCH PRODUCT DISCOUNTS
        # ------------------------------------------

        product_discounts = [
            discount
            for discount in applicable_discounts
            if discount.products.all()
        ][:3]

        # ------------------------------------------
        # FETCH SERVICE DISCOUNTS
        # ------------------------------------------

        service_discounts = [
            discount
            for discount in applicable_discounts
            if discount.services.all()
        ]

        # ------------------------------------------
        # COMBINE PRODUCT AND SERVICE DISCOUNTS
        # MAXIMUM 4 DISCOUNTS
        # ------------------------------------------

        discounts = (
            product_discounts +
            service_discounts[:4 - len(product_discounts)]
        )

        # ------------------------------------------
        # FILL REMAINING SLOTS WITH PRODUCT DISCOUNTS
        # ------------------------------------------

        if len(discounts) < 4:

            extra_products = [
                discount
                for discount in applicable_discounts
                if discount not in discounts
                and discount.products.all()
            ]

            discounts += extra_products[:4 - len(discounts)]

        # ------------------------------------------
        # SERIALIZE AND RETURN DISCOUNTS
        # ------------------------------------------

        serializer = DiscountHomeSerializer(
            discounts,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# ==========================================
# HOME CATEGORIES API
# ==========================================

class HomeCategoriesView(APIView):
    permission_classes = [TokenBasedAuthentication]

    def get(self, request):

        # Get active product categories with images
        product_categories = list(
            Category_db.objects.filter(
                is_active=True
            ).exclude(
                Q(image__isnull=True) | Q(image='')
            ).order_by('?')[:10]
        )

        # Get active service categories with icons
        service_categories = list(
            ServiceCategory_db.objects.filter(
                is_active=True
            ).exclude(
                Q(icon__isnull=True) | Q(icon='')
            ).order_by('?')[:10]
        )

        # Add category type to identify product and service categories
        for category in product_categories:
            category.category_type = 'product'

        for category in service_categories:
            category.category_type = 'service'

        # Combine product and service categories
        home_categories = product_categories + service_categories

        # Shuffle combined categories
        random.shuffle(home_categories)

        # Serialize combined category data
        product_data = CategorySerializer(
            product_categories, many=True
        ).data

        service_data = ServiceCategorySerializer(
            service_categories, many=True
        ).data

        # Add category type to serialized data
        for item in product_data:
            item['category_type'] = 'product'

        for item in service_data:
            item['category_type'] = 'service'

        # Combine and shuffle serialized data
        response_data = product_data + service_data
        random.shuffle(response_data)

        return Response({
            'success': True,
            'message': 'Home categories fetched successfully.',
            'data': response_data
        }, status=status.HTTP_200_OK)


# ==========================================
# LATEST PRODUCTS API
# ==========================================

class LatestProductsView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = HomeProductSerializer

    def get_queryset(self):

        # Get today's date and weekday
        today = timezone.localdate()
        today_name = today.strftime('%A')

        # Fetch valid discounts
        valid_discounts = list(
            Discount.objects.filter(
                is_active=True,
                valid_from__lte=today,
                valid_till__gte=today
            ).prefetch_related(
                'products',
                'services'
            )
        )

        random.shuffle(valid_discounts)

        # Fetch valid offer banners
        offer_banners = list(
            Banner_db.objects.filter(
                status='approved',
                start_date__lte=today,
                end_date__gte=today
            ).prefetch_related(
                'products',
                'services'
            )
        )

        # Get active products with available stock
        products = Product.objects.filter(
            status='active',
            stock__gt=0
        ).select_related(
            'category',
            'subcategory',
            'unit',
            'vendor'
        ).order_by('?')[:15]

        # Convert queryset into list
        products = list(products)

        # Attach latest offers to products
        products = attach_latest_offers(
            products,
            'product',
            today,
            today_name,
            valid_discounts,
            offer_banners
        )

        return products

# ==========================================
# HOME SERVICES API
# ==========================================

class HomeServicesView(ListAPIView):

    permission_classes = [TokenBasedAuthentication]
    serializer_class = ServiceSerializer

    def get_queryset(self):

        # Get today's date and weekday
        today = timezone.localdate()
        today_name = today.strftime('%A')

        # Fetch valid discounts
        valid_discounts = list(
            Discount.objects.filter(
                is_active=True,
                valid_from__lte=today,
                valid_till__gte=today
            ).prefetch_related(
                'products',
                'services'
            )
        )

        random.shuffle(valid_discounts)

        # Fetch valid offer banners
        offer_banners = list(
            Banner_db.objects.filter(
                status='approved',
                start_date__lte=today,
                end_date__gte=today
            ).prefetch_related(
                'products',
                'services'
            )
        )

        # Get active services
        services = Service_db.objects.filter(
            status='active'
        ).select_related(
            'service_category',
            'vendor'
        ).prefetch_related(
            'standalone_discounts'
        ).order_by('?')[:6]

        # Convert queryset into list
        services = list(services)

        # Attach latest offers to services
        services = attach_latest_offers(
            services,
            'service',
            today,
            today_name,
            valid_discounts,
            offer_banners
        )

        return services