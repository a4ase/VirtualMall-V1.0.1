from rest_framework import serializers

from app.models import *
from app.views import *

from django.contrib.auth.hashers import make_password,check_password
from django.utils import timezone
from django.db.models import Q
from django.db.models import Avg, Count
from datetime import datetime, timedelta
from decimal import Decimal

# ==========================================
# CUSTOMER BASED SERIALIZERS
# ==========================================

# ================== Customer Register Serializer ====================

class CustomerRegisterSerializer(serializers.ModelSerializer):

    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True
    )

    class Meta:
        model = Customer_db

        fields = [
            'first_name',
            'last_name',
            'email',
            'password',
            'phone',
        ]

        extra_kwargs = {
            'password': {'write_only': True}
        }

    def validate(self, attrs):

        first_name = attrs.get('first_name', '').strip()
        last_name = attrs.get('last_name', '').strip()

        # First name validation
        if not first_name:
            raise serializers.ValidationError({
                'first_name': 'First name is required.'
            })

        # Password validation
        password = attrs.get('password')

        if len(password) < 6:
            raise serializers.ValidationError({
                'password': 'Password must contain at least 6 characters.'
            })

        if not any(not char.isalnum() for char in password):
            raise serializers.ValidationError({
                'password': 'Password must contain a special character.'
            })

        # Combine first name and last name
        attrs['full_name'] = f"{first_name} {last_name}".strip()

        attrs.pop('first_name')
        attrs.pop('last_name')

        # Username from unique phone number
        attrs['username'] = attrs['email']

        return attrs

    def create(self, validated_data):

        validated_data['password'] = make_password(
            validated_data['password']
        )

        return super().create(validated_data)
    
# ================== Customer Login Serializer ====================

class CustomerLoginSerializer(serializers.ModelSerializer):

    email = serializers.EmailField()

    class Meta:
        model = Customer_db
        fields = ['email', 'password']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def validate(self, attrs):

        customer = Customer_db.objects.filter(
            email__iexact=attrs['email'],
            is_active=True
        ).first()

        if customer and check_password(
            attrs['password'], customer.password
        ):
            attrs['customer'] = customer
            return attrs

        raise serializers.ValidationError(
            "Invalid email or password"
        )

# ================== Customer Profile Serializer ====================

class CustomerProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = Customer_db
        fields = [
            'id',
            'full_name',
            'email',
            'phone',
            'username',
            'address',
            'city',
            'state',
            'pincode',
            'landmark',
            'preferred_currency',
        ]
        read_only_fields = ['id']


# ================== Customer Address Serializer ====================

class CustomerAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress_db
        fields = "__all__"
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_customer(self, value):
        if not Customer_db.objects.filter(id=value.id, is_active=True).exists():
            raise serializers.ValidationError("Invalid customer.")
        return value

# ==========================================
# CATEGORY BASED SERIALIZERS
# ==========================================

    # products,category,subcategory,variants

class CategorySerializer(serializers.ModelSerializer):
    weekly_products = serializers.SerializerMethodField()

    class Meta:
        model = Category_db
        fields = "__all__"

    def get_weekly_products(self, obj):
        products = getattr(obj, 'weekly_products', [])
        return ProductSerializer(products, many=True).data


class SubCategorySerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source='category.name',
        read_only=True
    )

    class Meta:
        model = SubCategory_db
        fields = "__all__"

# ==========================================
# PRODUCT IMAGE SERIALIZER
# ==========================================

class ProductImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductImage
        fields = ['id', 'product', 'image', 'created_at']

# ==========================================
# PRODUCT SERIALIZER
# ==========================================

class ProductSerializer(serializers.ModelSerializer):

    original_price = serializers.DecimalField(
        source='price',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    gallery_images = ProductImageSerializer(source='images', many=True, read_only=True)
    discount_amount = serializers.SerializerMethodField()
    final_price = serializers.SerializerMethodField()
    discount_applied = serializers.SerializerMethodField()

    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()

    offer_source = serializers.CharField(read_only=True, default='')
    offer_id = serializers.CharField(read_only=True, allow_null=True, default='')
    offer_name = serializers.CharField(read_only=True, default='')
    offer_badge = serializers.CharField(read_only=True, default='')

    offer_discount_amount = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True,
        default=Decimal('0.00')
    )
    offer_final_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, default=None
    )

    unit_display = serializers.SerializerMethodField()
    category_name = serializers.CharField(source='category.name', read_only=True, default='')

    def get_unit_display(self, obj):
        return obj.unit.name if obj.unit else ''

    def get_best_discount(self, obj):
        if hasattr(obj, '_best_discount_cache'):
            return obj._best_discount_cache

        today = timezone.localdate()

        banner = Banner_db.objects.filter(
            products=obj,
            status='approved',
            start_date__lte=today,
            end_date__gte=today
        ).filter(
            Q(banner_type='normal') |
            Q(banner_type='priority', payment_status__in=['paid', 'not_required'])
        ).order_by('-created_at').first()

        banner_discount = Decimal('0.00')

        if banner:
            if banner.offer_type == 'percentage':
                banner_discount = (obj.price * banner.offer_amount) / Decimal('100')
            else:
                banner_discount = banner.offer_amount

        standalone = get_product_discount(obj)
        standalone_discount = Decimal('0.00')

        if standalone:
            standalone_discount = standalone.calculate_discount(
                obj.price
            )['discount_amount']

        obj._best_discount_cache = min(
            max(banner_discount, standalone_discount),
            obj.price
        ).quantize(Decimal('0.01'))

        return obj._best_discount_cache

    def get_discount_amount(self, obj):
        return self.get_best_discount(obj)

    def get_final_price(self, obj):
        return obj.price - self.get_best_discount(obj)

    def get_discount_applied(self, obj):
        return self.get_best_discount(obj) > 0

    def get_review_data(self, obj):
        if not hasattr(obj, '_review_data_cache'):
            obj._review_data_cache = Review.objects.filter(
                product=obj, status='published'
            ).aggregate(
                avg_rating=Avg('rating'),
                count=Count('id')
            )
        return obj._review_data_cache

    def get_average_rating(self, obj):
        avg = self.get_review_data(obj)['avg_rating']
        return round(avg, 1) if avg else 0

    def get_review_count(self, obj):
        return self.get_review_data(obj)['count']

    def get_reviews(self, obj):
        reviews = Review.objects.filter(
            product=obj, status='published'
        )
        return ReviewSerializer(reviews, many=True).data

    def get_fields(self):
        fields = super().get_fields()

        if self.context.get('shop_list'):
            for field in [
                'discount_amount', 'final_price', 'discount_applied',
                'average_rating', 'review_count', 'reviews',
            ]:
                fields.pop(field, None)

        if self.context.get('quick_view'):
            fields.pop('reviews', None)

        return fields

    class Meta:
        model = Product
        fields = "__all__"



# ==========================================
# PRODUCT VARIANT VALUE SERIALIZER
# ==========================================

class ProductVariantValueSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductVariantValue_db
        fields = ['id', 'product_id', 'variant', 'name', 'value']

# ==========================================
# BANNER SERIALIZER
# ==========================================

class BannerSerializer(serializers.ModelSerializer):
    display_status = serializers.CharField(read_only=True)

    class Meta:
        model = Banner_db
        fields = "__all__"

# ==========================================
# DISCOUNT HOME SERIALIZER
# ==========================================

class DiscountHomeSerializer(serializers.ModelSerializer):

    product_names = serializers.SerializerMethodField()
    service_names = serializers.SerializerMethodField()

    class Meta:
        model = Discount
        fields = "__all__"

    def get_product_names(self, obj):
        return [
            product.name for product in obj.products.all()
        ]

    def get_service_names(self, obj):
        return [
            service.name for service in obj.services.all()
        ]

# ==========================================
# COLLECTION HOME SERIALIZER
# ==========================================

class CollectionHomeSerializer(serializers.ModelSerializer):

    class Meta:
        model = Collection_db
        fields = "__all__"

# ==========================================
# SERVICE SERIALIZERS
# ==========================================

class ServiceSerializer(serializers.ModelSerializer):

    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()

    offer_source = serializers.CharField(read_only=True, default='')
    offer_id = serializers.CharField(read_only=True, allow_null=True, default='')
    offer_name = serializers.CharField(read_only=True, default='')
    offer_badge = serializers.CharField(read_only=True, default='')
    location_type_display = serializers.CharField(source='get_location_type_display', read_only=True)
    service_mode_display = serializers.CharField(source='get_service_mode_display', read_only=True)
    availability_type_display = serializers.CharField(source='get_availability_type_display', read_only=True)
    service_category_name = serializers.CharField(
        source='service_category.name',
        read_only=True,
        default=''
    )
    offer_discount_amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
        default=Decimal('0.00')
    )

    offer_final_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
        default=None
    )

    def get_average_rating(self, obj):
        result = Review.objects.filter(
            service=obj,
            status='published'
        ).aggregate(avg_rating=Avg('rating'))

        return round(result['avg_rating'], 1) if result['avg_rating'] else 0

    def get_review_count(self, obj):
        return Review.objects.filter(
            service=obj,
            status='published'
        ).count()

    # Fetch all published reviews for the service
    def get_reviews(self, obj):

        reviews = Review.objects.filter(
            service=obj,
            status='published'
        )

        return ReviewSerializer(
            reviews,
            many=True
        ).data
    def get_fields(self):
        fields = super().get_fields()
        if self.context.get('service_list'):
            for field in ['average_rating', 'review_count', 'reviews']:
                fields.pop(field, None)
        return fields
    class Meta:
        model = Service_db
        fields = "__all__"

class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory_db
        fields = [
            'id',
            'name',
            'slug',
            'description',
            'icon',
            'is_active',
            'order',
        ]

class ServiceImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceImage
        fields = ['id', 'service', 'image', 'created_at']

class ServiceLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceLocation_db
        fields = ['id', 'service', 'location_name']

class ServicePackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServicePackage
        fields = [
            'id',
            'service',
            'package_name',
            'amount',
            'pricing_unit',
        ]

class ServicePackagePointSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServicePackagePoint
        fields = '__all__'

# ==========================================
# SERVICE BOOKING CREATE SERIALIZER
# ==========================================

class ServiceBookingCreateSerializer(serializers.ModelSerializer):

    # Customer-side input fields

    customer = serializers.PrimaryKeyRelatedField(
        read_only=True
    )

    service = serializers.PrimaryKeyRelatedField(
        queryset=Service_db.objects.filter(status='active')
    )

    package_id = serializers.IntegerField(write_only=True)

    address_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        write_only=True
    )

    location_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        write_only=True
    )

    location_choice = serializers.ChoiceField(
        choices=[
            ('home', 'Home'),
            ('provider_location', 'Provider Location'),
        ],
        required=False,
        write_only=True
    )

    class Meta:
        model = ServiceBooking_db

        fields = [
            'customer',
            'service',
            'package_id',
            'service_date',
            'preferred_time_from',
            'preferred_time_to',
            'address_id',
            'location_id',
            'location_choice',
            'customer_note',
        ]

    # ======================================
    # VALIDATIONS
    # ======================================

    def validate(self, attrs):

        # Get customer from token

        customer_id = self.context['request'].user_id

        customer = Customer_db.objects.filter(
            id=customer_id,
            is_active=True
        ).first()

        if not customer:
            raise serializers.ValidationError(
                "Customer account is inactive or not found."
            )

        attrs['customer'] = customer

        service = attrs['service']
        booking_date = attrs['service_date']

        time_from = attrs['preferred_time_from']
        time_to = attrs['preferred_time_to']

        package_id = attrs['package_id']

        address_id = attrs.get('address_id')
        location_id = attrs.get('location_id')
        location_choice = attrs.get('location_choice')

        # 1. Customer validation

        if not customer.is_active:
            raise serializers.ValidationError(
                "Customer account is inactive."
            )

        # 2. Service availability validation

        if service.status != 'active':
            raise serializers.ValidationError(
                "Service not found or unavailable."
            )

        # 3. Date and time validation

        if time_from >= time_to:
            raise serializers.ValidationError(
                "Preferred To time must be later than From time."
            )

        # 4. Minimum booking notice validation

        booking_datetime = timezone.make_aware(
            datetime.combine(booking_date, time_from),
            timezone.get_current_timezone()
        )

        minimum_booking_time = (
            timezone.now() +
            timedelta(hours=service.min_notice)
        )

        if booking_datetime < minimum_booking_time:
            raise serializers.ValidationError(
                f"Please book at least {service.min_notice} "
                "hours in advance."
            )

        # 5. Service availability day validation

        day_name = booking_date.strftime('%A').lower()

        if service.availability_type == 'weekdays':

            if booking_date.weekday() >= 5:
                raise serializers.ValidationError(
                    "This service is available only on weekdays."
                )

        elif service.availability_type == 'weekends':

            if booking_date.weekday() < 5:
                raise serializers.ValidationError(
                    "This service is available only on weekends."
                )

        elif service.availability_type == 'custom':

            if day_name not in service.available_days:
                raise serializers.ValidationError(
                    "This service is not available on the selected day."
                )

        # 6. Service operating time validation

        if (
            service.start_time and
            time_from < service.start_time
        ):
            raise serializers.ValidationError(
                "Preferred From time is before service opening time."
            )

        if (
            service.end_time and
            time_to > service.end_time
        ):
            raise serializers.ValidationError(
                "Preferred To time exceeds service closing time."
            )

        # 7. Package validation

        selected_package = ServicePackage.objects.filter(
            pk=package_id,
            service=service
        ).first()

        if not selected_package:
            raise serializers.ValidationError(
                "Selected package is invalid."
            )

        attrs['selected_package'] = selected_package

        # 8. Service location validation

        selected_location = None
        selected_address = None

        # Online service does not require a location

        if service.service_mode == 'online':
            pass

        # Customer home service

        elif service.location_type == 'customer_home':

            if not address_id:
                raise serializers.ValidationError(
                    "Please select your service address."
                )

            selected_address = CustomerAddress_db.objects.filter(
                pk=address_id,
                customer=customer
            ).first()

            if not selected_address:
                raise serializers.ValidationError(
                    "Selected address is invalid."
                )

        # Service provider location

        elif service.location_type == 'vendor_shop':

            if not location_id:
                raise serializers.ValidationError(
                    "Please select a service location."
                )

            selected_location = ServiceLocation_db.objects.filter(
                pk=location_id,
                service=service
            ).first()

            if not selected_location:
                raise serializers.ValidationError(
                    "Selected service location is invalid."
                )

        # Customer home or provider location

        elif service.location_type == 'both':

            if location_choice == 'home':

                if not address_id:
                    raise serializers.ValidationError(
                        "Please select your service address."
                    )

                selected_address = CustomerAddress_db.objects.filter(
                    pk=address_id,
                    customer=customer
                ).first()

                if not selected_address:
                    raise serializers.ValidationError(
                        "Selected address is invalid."
                    )

            elif location_choice == 'provider_location':

                if not location_id:
                    raise serializers.ValidationError(
                        "Please select a service location."
                    )

                selected_location = ServiceLocation_db.objects.filter(
                    pk=location_id,
                    service=service
                ).first()

                if not selected_location:
                    raise serializers.ValidationError(
                        "Selected service location is invalid."
                    )

            else:
                raise serializers.ValidationError(
                    "Please select where you want the service."
                )

        else:
            raise serializers.ValidationError(
                "Invalid service location configuration."
            )

        attrs['selected_location'] = selected_location
        attrs['selected_address'] = selected_address

        return attrs

    # ======================================
    # CREATE BOOKING
    # ======================================

    def create(self, validated_data):

        customer = validated_data.pop('customer')
        service = validated_data.pop('service')

        selected_package = validated_data.pop('selected_package')
        selected_location = validated_data.pop('selected_location')
        selected_address = validated_data.pop('selected_address')

        # Remove input-only fields

        validated_data.pop('package_id')
        validated_data.pop('address_id', None)
        validated_data.pop('location_id', None)
        validated_data.pop('location_choice', None)

        # 9. Package details and original amount

        package_price = selected_package.amount

        booking_amount = package_price
        discount_amount = Decimal('0.00')

        # 10. Apply service discount

        booking_today = timezone.localdate()

        applicable_discounts = Discount.objects.filter(
            services=service,
            is_active=True,
            valid_from__lte=booking_today,
            valid_till__gte=booking_today
        ).distinct().order_by('-created_at')

        booking_day = booking_today.strftime('%A').lower()

        selected_discount = None

        # Find the first applicable discount

        for discount in applicable_discounts:

            valid_days = discount.get_valid_days_list()

            if not valid_days or booking_day in [
                day.lower() for day in valid_days
            ]:
                selected_discount = discount
                break

        # Calculate discount on package amount

        if selected_discount:

            discount_result = selected_discount.calculate_discount(
                package_price
            )

            discount_amount = discount_result['discount_amount']
            booking_amount = discount_result['final_price']

        # 11. Prepare customer address

        service_address = ''

        if selected_address:

            service_address = (
                f"Name: {selected_address.full_name}\n"
                f"Phone: {selected_address.phone}\n"
                f"Address: {selected_address.address}\n"
                f"Landmark: {selected_address.landmark}\n"
                f"City: {selected_address.city}\n"
                f"State: {selected_address.state}\n"
                f"Pincode: {selected_address.pincode}"
            )

        # 12. Create service booking

        booking = ServiceBooking_db.objects.create(

            customer=customer,
            service=service,

            service_name=service.name,
            service_price=service.price,

            package=selected_package,
            package_name=selected_package.package_name,
            package_price=package_price,
            pricing_unit=selected_package.pricing_unit,

            discount_amount=discount_amount,
            total_amount=booking_amount,

            service_date=validated_data['service_date'],

            service_time=validated_data['preferred_time_from'],
            preferred_time_from=validated_data['preferred_time_from'],
            preferred_time_to=validated_data['preferred_time_to'],

            service_location=selected_location,
            service_address=service_address,

            customer_note=validated_data.get('customer_note', ''),

            booking_status='pending',
            payment_status='unpaid',
        )

        # 13. Calculate commission

        booking.calculate_commission()

        return booking

# ==========================================
# SERVICE BOOKING DISPLAY SERIALIZER
# ==========================================

class ServiceBookingSerializer(serializers.ModelSerializer):

    class Meta:
        model = ServiceBooking_db
        fields = '__all__'

# ==========================================
# SERVICE BOOKING PROGRESS SERIALIZER
# ==========================================

class ServiceBookingProgressSerializer(serializers.ModelSerializer):

    class Meta:
        model = ServiceBookingProgress_db
        fields = '__all__'

# ==========================================
# SERVICE BOOKING CANCELLATION SERIALIZER
# ==========================================

class ServiceBookingCancelSerializer(serializers.ModelSerializer):

    class Meta:
        model = ServiceBooking_db

        fields = [
            'cancellation_note',
            'cancellation_status',
            'booking_status',
            'cancellation_requested_at',
        ]

        read_only_fields = [
            'cancellation_status',
            'booking_status',
            'cancellation_requested_at',
        ]

# ==========================================
# PRODUCT ORDER SERIALIZERS
# ==========================================

# 1. CUSTOMER ORDER CREATE SERIALIZER

class OrderItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = OrderItem_db
        fields = ['product', 'quantity']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Quantity must be at least 1."
            )
        return value

class CustomerOrderCreateSerializer(serializers.ModelSerializer):

    items = OrderItemSerializer(many=True)

    first_name = serializers.CharField()
    last_name = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField()
    phone = serializers.CharField()
    address = serializers.CharField()
    landmark = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField()
    state = serializers.ChoiceField(choices=INDIA_STATES)
    pincode = serializers.CharField()
    order_notes = serializers.CharField(required=False, allow_blank=True)
    terms = serializers.BooleanField()

    payment_method = serializers.ChoiceField(
        choices=Order_db.PAYMENT_METHOD_CHOICES,
        default='cod',
        required=False
    )

    class Meta:
        model = Order_db
        fields = [
            'first_name', 'last_name',
            'email', 'phone', 'address', 'landmark',
            'city', 'state', 'pincode', 'order_notes',
            'payment_method', 'terms', 'items'
        ]

    def validate(self, attrs):

        if not attrs['terms']:
            raise serializers.ValidationError({
                'terms': 'Please accept the terms and conditions.'
            })

        if not attrs['items']:
            raise serializers.ValidationError({
                'items': 'Please provide at least one product.'
            })

        product_ids = [
            item['product'].id for item in attrs['items']
        ]

        if len(product_ids) != len(set(product_ids)):
            raise serializers.ValidationError({
                'items': 'Duplicate products are not allowed.'
            })

        if attrs.get('payment_method', 'cod') != 'cod':
            raise serializers.ValidationError({
                'payment_method': 'Only COD is supported.'
            })

        return attrs

# 3. CUSTOMER ORDER ITEM READ SERIALIZER
class CustomerOrderItemReadSerializer(serializers.ModelSerializer):

    class Meta:
        model = OrderItem_db
        fields = '__all__'

# 4. CUSTOMER ORDER DETAIL SERIALIZER
class CustomerOrderDetailSerializer(serializers.ModelSerializer):

    items = CustomerOrderItemReadSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Order_db
        fields = '__all__'

# 5. CUSTOMER ORDER CANCEL SERIALIZER
class CustomerOrderCancelSerializer(serializers.Serializer):

    cancellation_reason = serializers.CharField(required=True)


# 6. CUSTOMER ORDER TRACKING SERIALIZER
class CustomerOrderTrackingSerializer(serializers.Serializer):

    order_id = serializers.CharField(required=True)
    billing_email = serializers.EmailField(required=True)

# # ==========================================
# # CART SERIALIZERS
# # ==========================================

# class CartAddSerializer(serializers.Serializer):
#     product_id = serializers.IntegerField()
#     quantity = serializers.IntegerField(
#         required=False,
#         default=1,
#         min_value=1
#     )

# class CartQuantitySerializer(serializers.Serializer):
#     quantity = serializers.IntegerField(min_value=1)

# ==========================================
# PRODUCT AND SERVICE REVIEWS SERIALIZERS
# ==========================================

# SERIALIZER FOR PRODUCT AND SERVICE REVIEWS

class ReviewSerializer(serializers.ModelSerializer):

    class Meta:
        model = Review
        fields = ['id','product','service','reviewer_name','rating','title','body','admin_reply','is_recommended','created_at',]
        read_only_fields = ['id','reviewer_name','admin_reply','created_at',]

    def validate(self, attrs):

        product = attrs.get('product')
        service = attrs.get('service')

        # A review must belong to either a product or a service
        if bool(product) == bool(service):
            raise serializers.ValidationError(
                "Select either a product or a service."
            )

        return attrs

# ==========================================
# HOME PAGE SERIALIZERS
# ==========================================
class HomeProductSerializer(ProductSerializer):

    class Meta(ProductSerializer.Meta):
        fields = '__all__'

    def get_discount_amount(self, obj):
        return getattr(obj, 'offer_discount_amount', Decimal('0.00'))

    def get_final_price(self, obj):
        return getattr(obj, 'offer_final_price', obj.price)

    def get_discount_applied(self, obj):
        return self.get_discount_amount(obj) > 0
    
# WEEKLY BEST SELLING PRODUCT CATEGORY SERIALIZER

class WeeklyBestSellingCategorySerializer(serializers.ModelSerializer):

    products = HomeProductSerializer(
        source='weekly_products',
        many=True,
        read_only=True
    )

    class Meta:
        model = Category_db
        fields = [
            'id',
            'name',
            'image',
            'products'
        ]

# ==========================================
# GIFT CARD SERIALIZERS
# ==========================================

class GiftCardSerializer(serializers.ModelSerializer):

    class Meta:
        model = GiftCard
        fields = [
            'id',
            'code',
            'amount',
            'balance',
            'issued_date',
            'expiry_date',
            'status',
            'min_purchase_amount',
        ]

        read_only_fields = fields