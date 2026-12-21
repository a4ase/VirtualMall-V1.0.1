from django.shortcuts import render,get_object_or_404
from django.db.models import Q
from django.utils import timezone
from django.db import transaction
from django.db.models import Sum

import uuid
from decimal import Decimal

from app.models import *
from app.views import *

from rest_framework.views import APIView
from rest_framework import status
from rest_framework.generics import *
from rest_framework.response import Response
from rest_framework import status
from rest_framework.filters import SearchFilter

from .serializers import *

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

        set_customer_session(request, customer)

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

        set_customer_session(request, customer)

        return Response({
            "success": True,
            "message": "Login successful"
        }, status=status.HTTP_200_OK)


# Customer List API

class CustomerListView(ListAPIView):

    queryset = Customer_db.objects.all()
    serializer_class = CustomerRegisterSerializer

# Customer Profile List

class CustomerProfileListView(ListAPIView):
    queryset = Customer_db.objects.filter(is_active=True)
    serializer_class = CustomerProfileSerializer


# Customer Profile Detail

class CustomerProfileView(RetrieveAPIView):
    queryset = Customer_db.objects.filter(is_active=True)
    serializer_class = CustomerProfileSerializer

# Customer Profile Update API

class CustomerProfileUpdateView(UpdateAPIView):
    queryset = Customer_db.objects.filter(is_active=True)
    serializer_class = CustomerProfileSerializer


# Customer Address List API

class CustomerAddressListView(ListAPIView):
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        customer_id = self.request.query_params.get('customer_id')

        if not customer_id:
            raise ValidationError({
                "customer_id": "Customer ID is required."
            })

        return CustomerAddress_db.objects.filter(
            customer_id=customer_id
        )
    


# Customer Address Detail API
class CustomerAddressDetailView(RetrieveAPIView):
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        customer_id = self.request.query_params.get('customer_id')

        if not customer_id:
            raise ValidationError({
                "customer_id": "Customer ID is required."
            })

        return CustomerAddress_db.objects.filter(
            customer_id=customer_id
        )

# Add Customer Address API

class CustomerAddressCreateView(CreateAPIView):
    queryset = CustomerAddress_db.objects.all()
    serializer_class = CustomerAddressSerializer

# Update Customer Address API
class CustomerAddressUpdateView(RetrieveUpdateAPIView):
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        customer_id = self.request.query_params.get('customer_id')

        if not customer_id:
            raise ValidationError({
                "customer_id": "Customer ID is required."
            })

        return CustomerAddress_db.objects.filter(
            customer_id=customer_id
        )

# Delete Customer Address API

class CustomerAddressDeleteView(DestroyAPIView):
    serializer_class = CustomerAddressSerializer

    def get_queryset(self):
        customer_id = self.request.query_params.get('customer_id')

        if not customer_id:
            raise ValidationError({
                "customer_id": "Customer ID is required."
            })

        return CustomerAddress_db.objects.filter(
            customer_id=customer_id
        )


# ==========================================
# CATEGORY APIs
# ==========================================

# Category List API

class CategoryListView(ListAPIView):

    queryset = Category_db.objects.filter(is_active = True)
    serializer_class = CategorySerializer

# Category Retrieve API

class CategoryRetrieveView(RetrieveAPIView):

    queryset = Category_db.objects.filter(is_active = True)
    serializer_class = CategorySerializer

 # Subcategory List API

class SubCategoryListView(ListAPIView):

    queryset = SubCategory_db.objects.filter(is_active = True)
    serializer_class = SubCategorySerializer

# Subcategory Retrieve API

class SubCategoryRetrieveView(RetrieveAPIView):

    queryset = SubCategory_db.objects.filter(is_active = True)
    serializer_class = SubCategorySerializer


# ==========================================
# PRODUCT APIs
# ==========================================


# Product List, Category Filter, Subcategory Filter and Search API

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

# Product Detail API

class ProductDetailView(RetrieveAPIView):

    queryset = Product.objects.filter(status='active')
    serializer_class = ProductSerializer

    filter_backends = [SearchFilter]
    search_fields = ['name']

# Related products View

class RelatedProductsView(ListAPIView):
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

# Product Variant Values API

class ProductVariantValueListView(ListAPIView):

    # queryset = ProductVariantValue_db.objects.filter(product_id__status='active')

    serializer_class = ProductVariantValueSerializer
    def get_queryset(self):
        product_id = self.kwargs['product_id']

        return ProductVariantValue_db.objects.filter(
            product_id=product_id,
            product_id__status='active'
        )

# Product Images List API

class ProductImageListView(ListAPIView):
    serializer_class = ProductImageSerializer

    def get_queryset(self):
        product_id = self.kwargs['product_id']
        return ProductImage.objects.filter(product_id=product_id)

# ==========================================
# BANNER APIs
# ==========================================

# Banner List API

class BannerListView(ListAPIView):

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
        

# Service Images List API

class ServiceImageListView(ListAPIView):
    serializer_class = ServiceImageSerializer

    def get_queryset(self):
        service_id = self.kwargs['service_id']
        return ServiceImage.objects.filter(service_id=service_id)
        
# Service Locations List API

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




# ==========================================
# CUSTOMER SERVICE BOOKING APIs
# ==========================================

# 1. CREATE SERVICE BOOKING API

class ServiceBookingCreateView(CreateAPIView):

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

    serializer_class = ServiceBookingSerializer

    def get_queryset(self):

        customer_id = self.kwargs['customer_id']

        return ServiceBooking_db.objects.filter(
            customer_id=customer_id
        ).order_by('-created_at')


# 3. CUSTOMER SERVICE BOOKING DETAIL API

class ServiceBookingRetrieveView(RetrieveAPIView):

    serializer_class = ServiceBookingSerializer

    lookup_field = 'booking_id'
    lookup_url_kwarg = 'booking_id'

    def get_queryset(self):

        customer_id = self.kwargs['customer_id']

        return ServiceBooking_db.objects.filter(
            customer_id=customer_id
        )


# 4. CUSTOMER SERVICE BOOKING UPDATE API

class ServiceBookingUpdateView(UpdateAPIView):

    serializer_class = ServiceBookingSerializer

    lookup_field = 'booking_id'
    lookup_url_kwarg = 'booking_id'

    http_method_names = ['patch', 'head', 'options']

    def get_queryset(self):

        customer_id = self.kwargs['customer_id']

        return ServiceBooking_db.objects.filter(
            customer_id=customer_id,
            booking_status='pending'
        )

    def get_serializer(self, *args, **kwargs):

        kwargs['partial'] = True

        return super().get_serializer(*args, **kwargs)

    def get_serializer_class(self):

        return ServiceBookingSerializer

    def update(self, request, *args, **kwargs):

        booking = self.get_object()

        allowed_fields = [
            'customer_note',
        ]

        invalid_fields = set(request.data.keys()) - set(allowed_fields)

        if invalid_fields:

            return Response(
                {
                    "success": False,
                    "message": "Only customer_note can be updated."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(
            booking,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            "success": True,
            "message": "Service booking updated successfully.",
            "data": serializer.data
        })


# 5. CUSTOMER SERVICE BOOKING CANCELLATION API

class ServiceBookingCancelView(GenericAPIView):

    serializer_class = ServiceBookingCancelSerializer

    lookup_field = 'booking_id'
    lookup_url_kwarg = 'booking_id'

    def get_queryset(self):

        customer_id = self.kwargs['customer_id']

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

        serializer = self.get_serializer(
            data=request.data
        )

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

# 6. CUSTOMER SERVICE BOOKING PROGRESS API

class ServiceBookingProgressListView(ListAPIView):

    serializer_class = ServiceBookingProgressSerializer

    def get_queryset(self):

        customer_id = self.kwargs['customer_id']
        booking_id = self.kwargs['booking_id']

        return ServiceBookingProgress_db.objects.filter(
            booking__booking_id=booking_id,
            booking__customer_id=customer_id
        ).order_by('-created_at')



# ==========================================
# CUSTOMER ORDER CREATE API
# ==========================================

class CustomerOrderCreateView(APIView):

    # CREATE CUSTOMER ORDER
    def post(self, request, customer_id):

        # CHECK ACTIVE CUSTOMER
        customer = get_active_customer(request)

        if not customer:
            return Response(
                {'message': 'Please login first.'},
                status=401
            )

        # GET CHECKOUT DETAILS
        data = request.data

        email = data.get('email', '').strip()
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        phone = data.get('phone', '').strip()
        address = data.get('address', '').strip()
        landmark = data.get('landmark', '').strip()
        city = data.get('city', '').strip()
        state = data.get('state', '').strip()
        pincode = data.get('pincode', '').strip()
        notes = data.get('order_notes', '').strip()

        # VALIDATE CHECKOUT DETAILS
        if not all([email, first_name, phone, address, city, state, pincode]):
            return Response(
                {'message': 'Please fill all required details.'},
                status=400
            )

        # CHECK TERMS AND CONDITIONS
        if data.get('terms') is not True:
            return Response(
                {'message': 'Please accept terms and conditions.'},
                status=400
            )

        # VALIDATE PAYMENT METHOD
        if data.get('payment_method', 'cod') != 'cod':
            return Response(
                {'message': 'Invalid payment method.'},
                status=400
            )

        # GET PRODUCTS FROM SESSION CART
        cart = request.session.get('cart', {}).get('products', {})

        if not cart:
            return Response(
                {'message': 'Cart is empty.'},
                status=400
            )

        try:
            with transaction.atomic():

                # GROUP PRODUCTS BY ADMIN AND VENDOR
                groups = {}

                # VALIDATE PRODUCTS AND STOCK
                for product_id, quantity in cart.items():

                    product = Product.objects.select_for_update(of=('self',)).select_related('vendor').get(id=product_id,status='active')

                    quantity = int(quantity)

                    if quantity < 1 or product.stock < quantity:
                        raise ValueError(
                            f'Invalid quantity or insufficient stock for {product.name}.'
                        )

                    # CHECK VENDOR DETAILS
                    if not product.added_by_admin and not product.vendor:
                        raise ValueError(
                            f'Vendor missing for {product.name}.'
                        )

                    # GET PRODUCT DISCOUNT
                    discount = get_product_discount(product)
                    unit_discount = Decimal('0.00')

                    if discount:
                        unit_discount = discount.calculate_discount(
                            product.price
                        )['discount_amount'].quantize(Decimal('0.01'))

                    # IDENTIFY ADMIN OR VENDOR GROUP
                    key = 'admin' if product.added_by_admin else product.vendor_id

                    groups.setdefault(key, []).append({
                        'product': product,
                        'quantity': quantity,
                        'discount': unit_discount * quantity
                    })

                # PREPARE ORDER DETAILS
                shipping_name = f'{first_name} {last_name}'.strip()
                checkout_id = f'CHK-{uuid.uuid4().hex.upper()}'
                created_orders = []

                # SAVE CUSTOMER ADDRESS
                has_address = CustomerAddress_db.objects.filter(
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
                        'is_default': not has_address
                    }
                )

                # CREATE SEPARATE ORDERS FOR EACH GROUP
                for key, items in groups.items():

                    # CALCULATE ORDER TOTALS
                    subtotal = sum(
                        (i['product'].price * i['quantity'] for i in items),
                        Decimal('0.00')
                    )

                    total_discount = sum(
                        (i['discount'] for i in items),
                        Decimal('0.00')
                    )

                    # GET VENDOR DETAILS
                    vendor = None if key == 'admin' else items[0]['product'].vendor

                    # CREATE ORDER
                    order = Order_db.objects.create(
                        checkout_group_id=checkout_id,
                        customer=customer,
                        order_type='admin' if key == 'admin' else 'vendor',
                        vendor=vendor,
                        subtotal=subtotal,
                        discount_amount=total_discount,
                        shipping_charge=Decimal('0.00'),
                        total_amount=subtotal - total_discount,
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
                        customer_note=notes
                    )

                    # CREATE ORDER ITEMS AND UPDATE STOCK
                    for item in items:

                        product = item['product']
                        quantity = item['quantity']

                        OrderItem_db.objects.create(
                            order=order,
                            product=product,
                            vendor=vendor,
                            product_name=product.name,
                            product_sku=getattr(product, 'sku', ''),
                            product_image=(
                                product.cover_image.url
                                if product.cover_image else ''
                            ),
                            unit_price=product.price,
                            quantity=quantity,
                            discount_amount=item['discount'],
                            tax_amount=Decimal('0.00')
                        )

                        # REDUCE PRODUCT STOCK
                        product.stock -= quantity
                        product.save(update_fields=['stock'])

                    # CALCULATE ORDER TYPE AND COMMISSION
                    order.calculate_order_type()
                    order.calculate_commission()

                    # STORE CREATED ORDER DETAILS
                    created_orders.append({
                        'order_id': order.order_id,
                        'order_number': order.order_number,
                        'total_amount': str(order.total_amount)
                    })

                # CLEAR CART AFTER SUCCESSFUL ORDER
                request.session['cart'] = {}
                request.session.modified = True

            # RETURN SUCCESS RESPONSE
            return Response({
                'success': True,
                'message': 'Order placed successfully.',
                'checkout_group_id': checkout_id,
                'orders': created_orders
            }, status=201)

        # HANDLE VALIDATION ERRORS
        except (ValueError, TypeError) as e:
            return Response(
                {'message': str(e)},
                status=400
            )

        # HANDLE PRODUCT NOT FOUND
        except Product.DoesNotExist:
            return Response(
                {'message': 'Product not available.'},
                status=400
            )   
        
class CustomerOrderListView(ListAPIView):
    serializer_class = CustomerOrderDetailSerializer

    def get_queryset(self):
        return Order_db.objects.filter(
            customer_id=self.kwargs['customer_id']
        ).prefetch_related(
            'items'
        ).order_by('-created_at')


class CustomerOrderDetailView(RetrieveAPIView):
    serializer_class = CustomerOrderDetailSerializer
    lookup_field = 'order_id'

    def get_queryset(self):
        return Order_db.objects.filter(
            customer_id=self.kwargs['customer_id']
        ).prefetch_related('items')


class CustomerCancelOrderView(APIView):

    def post(self, request, customer_id, order_id):

        serializer = CustomerOrderCancelSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        reason = serializer.validated_data[
            'cancellation_reason'
        ].strip()

        if not reason:
            return Response({
                'success': False,
                'message': 'Cancellation reason is required.'
            }, status=400)

        with transaction.atomic():

            order = get_object_or_404(
                Order_db.objects.select_for_update(),
                order_id=order_id,
                customer_id=customer_id
            )

            if order.order_status not in ['pending', 'confirmed']:
                return Response({
                    'success': False,
                    'message': 'This order cannot be cancelled.'
                }, status=400)

            if order.shipping_status in [
                'dispatched',
                'in_transit',
                'out_for_delivery',
                'delivered'
            ]:
                return Response({
                    'success': False,
                    'message': 'Order cannot be cancelled after shipping.'
                }, status=400)

            old_status = order.order_status

            order.order_status = 'cancelled'
            order.cancelled_at = timezone.now()
            order.cancellation_reason = reason

            order.save(update_fields=[
                'order_status',
                'cancelled_at',
                'cancellation_reason',
                'updated_at'
            ])

            OrderStatusHistory_db.objects.create(
                order=order,
                old_status=old_status,
                new_status='cancelled',
                changed_by=None,
                note=f'Cancelled by customer. Reason: {reason}'
            )

        return Response({
            'success': True,
            'message': 'Order cancelled successfully.'
        }, status=200)



# ==========================================
# CUSTOMER ORDER TRACKING API
# ==========================================

class CustomerOrderTrackingView(APIView):

    def post(self, request, customer_id):

        serializer = CustomerOrderTrackingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        entered_id = serializer.validated_data['order_id'].strip()
        entered_email = serializer.validated_data['billing_email'].strip().lower()

        try:
            customer = Customer_db.objects.get(id=customer_id)
        except Customer_db.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Customer not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        print("TRACKING API CALLED")
        print("Customer ID:", customer_id)

        print(list(Order_db.objects.filter(
            customer_id=customer_id
        ).values('order_id', 'order_number')))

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
            }, status=status.HTTP_404_NOT_FOUND)

        allowed_emails = [
            (customer.email or '').lower(),
            (order.shipping_email or '').lower()
        ]

        if entered_email not in allowed_emails:
            return Response({
                'success': False,
                'message': 'Invalid Order ID or Billing Email.'
            }, status=status.HTTP_400_BAD_REQUEST)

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
        }, status=status.HTTP_200_OK)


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
# CART API
# ==========================================


# GET ACTIVE LOGGED-IN CUSTOMER
def get_active_customer(request):

    return Customer_db.objects.filter(
        id=request.session.get('customer_id'),
        is_active=True
    ).first()


# GET CART SUMMARY WITH PRODUCT AND DISCOUNT DETAILS

def get_cart_summary(request):

    product_cart = request.session.get('cart', {}).get('products', {})

    cart_items = []

    cart_total = Decimal('0.00')
    original_cart_total = Decimal('0.00')
    total_discount = Decimal('0.00')

    today = timezone.localdate()

    for product_id, quantity in product_cart.items():

        try:
            product = Product.objects.get(
                id=product_id,
                status='active'
            )

            quantity = int(quantity)

            if quantity < 1:
                continue

            # BANNER DISCOUNT
            banner = Banner_db.objects.filter(
                products=product,
                status='approved',
                start_date__lte=today,
                end_date__gte=today
            ).filter(
                Q(banner_type='normal') |
                Q(
                    banner_type='priority',
                    payment_status__in=['paid', 'not_required']
                )
            ).order_by('-created_at').first()

            banner_discount = Decimal('0.00')

            if banner:
                if banner.offer_type == 'percentage':
                    banner_discount = (
                        product.price * banner.offer_amount
                    ) / Decimal('100')
                else:
                    banner_discount = banner.offer_amount

            # STANDALONE DISCOUNT
            standalone = get_product_discount(product)

            standalone_discount = Decimal('0.00')

            if standalone:
                standalone_discount = standalone.calculate_discount(
                    product.price
                )['discount_amount']

            # APPLY ONLY THE HIGHER DISCOUNT
            discount_per_item = min(
                max(banner_discount, standalone_discount),
                product.price
            ).quantize(Decimal('0.01'))

            discount_amount = discount_per_item * quantity

            original_subtotal = product.price * quantity
            subtotal = original_subtotal - discount_amount

            # UPDATE CART TOTALS
            original_cart_total += original_subtotal
            total_discount += discount_amount
            cart_total += subtotal

            # DISCOUNT SOURCE
            if discount_per_item > 0:
                if banner_discount >= standalone_discount:
                    discount_source = 'banner'
                    discount_name = 'Banner Offer'
                else:
                    discount_source = 'standalone'
                    discount_name = standalone.name
            else:
                discount_source = ''
                discount_name = ''

            cart_items.append({
                'id': product.id,
                'name': product.name,
                'slug': product.slug,
                'image': product.cover_image.url if product.cover_image else '',
                'quantity': quantity,
                'original_subtotal': float(original_subtotal),
                'discount_amount': float(discount_amount),
                'subtotal': float(subtotal),
                'discount_applied': discount_per_item > 0,
                'discount_name': discount_name,
                'discount_source': discount_source,
            })

        except (Product.DoesNotExist, ValueError, TypeError):
            continue

    return {
        'cart_items': cart_items,
        'cart_total': float(cart_total),
        'original_cart_total': float(original_cart_total),
        'total_discount': float(total_discount),
        'cart_count': sum(item['quantity'] for item in cart_items)
    }



# ==========================================
# CART VIEW - GET AND ADD PRODUCTS
# ==========================================

class CartView(APIView):

    # GET CART DETAILS
    def get(self, request):

        # CHECK ACTIVE CUSTOMER
        if not get_active_customer(request):
            return Response(
                {'message': 'Please login with an active customer account.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # RETURN CART SUMMARY
        return Response(get_cart_summary(request))

    # ADD PRODUCT TO CART
    def post(self, request):

        # CHECK ACTIVE CUSTOMER
        if not get_active_customer(request):
            return Response(
                {'message': 'Please login with an active customer account.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # VALIDATE REQUEST DATA
        serializer = CartAddSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        # GET VALIDATED PRODUCT AND QUANTITY
        product_id = serializer.validated_data['product_id']
        quantity = serializer.validated_data['quantity']

        # CHECK PRODUCT AVAILABILITY
        product = Product.objects.filter(
            id=product_id,
            status='active'
        ).first()

        if not product:
            return Response(
                {'message': 'Product not available.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # GET EXISTING SESSION CART
        cart_data = request.session.get('cart', {'products': {}})
        product_cart = cart_data.setdefault('products', {})

        # CALCULATE UPDATED QUANTITY
        current_quantity = int(product_cart.get(str(product_id), 0))
        new_quantity = current_quantity + quantity

        # CHECK AVAILABLE STOCK
        if new_quantity > product.stock:
            return Response(
                {'message': f'Only {product.stock} items are available in stock.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # SAVE PRODUCT IN SESSION CART
        product_cart[str(product_id)] = new_quantity

        request.session['cart'] = cart_data
        request.session.modified = True

        # RETURN UPDATED CART DETAILS
        return Response({
            'success': True,
            'message': 'Product added to cart successfully.',
            'product_id': product.id,
            'quantity': new_quantity,
            **get_cart_summary(request)
        })

# ==========================================
# CART PRODUCT DETAIL - UPDATE AND REMOVE
# ==========================================

class CartProductDetailView(APIView):

    # UPDATE CART PRODUCT QUANTITY
    def patch(self, request, product_id):

        # CHECK ACTIVE CUSTOMER
        if not get_active_customer(request):
            return Response(
                {'message': 'Please login with an active customer account.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # VALIDATE QUANTITY

        serializer = CartQuantitySerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        quantity = serializer.validated_data['quantity']

        # CHECK PRODUCT AVAILABILITY
        product = Product.objects.filter(
            id=product_id,
            status='active'
        ).first()

        if not product:
            return Response(
                {'message': 'Product not available.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # GET SESSION CART
        cart_data = request.session.get('cart', {})
        product_cart = cart_data.get('products', {})

        # CHECK PRODUCT EXISTS IN CART
        if str(product_id) not in product_cart:
            return Response(
                {'message': 'Product not found in cart.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # CHECK AVAILABLE STOCK
        if quantity > product.stock:
            return Response(
                {'message': f'Only {product.stock} items are available in stock.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # UPDATE PRODUCT QUANTITY
        product_cart[str(product_id)] = quantity

        request.session['cart'] = cart_data
        request.session.modified = True

        # RETURN UPDATED CART
        return Response({
            'success': True,
            'message': 'Cart quantity updated successfully.',
            'quantity': quantity,
            **get_cart_summary(request)
        })

    # REMOVE PRODUCT FROM CART
    def delete(self, request, product_id):

        # CHECK ACTIVE CUSTOMER
        if not get_active_customer(request):
            return Response(
                {'message': 'Please login with an active customer account.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # GET SESSION CART
        cart_data = request.session.get('cart', {})
        product_cart = cart_data.get('products', {})

        # CHECK PRODUCT EXISTS IN CART
        if str(product_id) not in product_cart:
            return Response(
                {'message': 'Product not found in cart.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # REMOVE PRODUCT FROM CART
        del product_cart[str(product_id)]

        request.session['cart'] = cart_data
        request.session.modified = True

        # RETURN UPDATED CART DETAILS
        return Response({
            'success': True,
            'message': 'Product removed from cart successfully.',
            **get_cart_summary(request)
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
        quantity = int(request.data.get("quantity", 1))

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
        quantity = int(request.data.get("quantity", 1))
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