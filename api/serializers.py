from rest_framework import serializers
from app.models import *
from django.contrib.auth.hashers import make_password,check_password


class CustomerRegisterSerializer(serializers.ModelSerializer):

    class Meta:
        model = Customer_db
        fields = '__all__'

        read_only_fields = ['id','is_active''is_verified','created_at','updated_at']

        extra_kwargs = {'password':{'write_only': True}}

    def create(self, validated_data):
        validated_data['password'] = make_password(
            validated_data['password']
        )
        return super().create(validated_data)


class CustomerLoginSerializer(serializers.ModelSerializer):

    email = serializers.EmailField()

    class Meta:
        model = Customer_db
        fields = ['email', 'password']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def validate(self,attrs):

        customer = Customer_db.objects.filter(
            email__iexact=attrs['email'],
            is_active=True
        ).first()

        if customer and check_password(
            attrs['password'], customer.password
        ):
            return attrs

        raise serializers.ValidationError(
            "Invalid email or password"
        )

    # products ,category,subcategory,variants

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category_db
        fields = "__all__"


class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubCategory_db
        fields = "__all__"


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"


class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubCategory_db
        fields = "__all__"


class ProductVariantValueSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariantValue_db
        fields = ['id', 'product_id', 'variant', 'name', 'value']


                # customer profile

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

        # Banner

class BannerSerializer(serializers.ModelSerializer):

    display_status = serializers.CharField(read_only=True)

    class Meta:
        model = Banner_db
        fields = "__all__"

                    # Service section

class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service_db
        fields = "__all__"
        

class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory_db
        fields = ['id','name','slug', 'description','icon','is_active','order',]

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
        fields = ['id', 'service', 'package_name', 'amount', 'pricing_unit']

# Serializer for Service Package Points

class ServicePackagePointSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServicePackagePoint
        fields = '__all__'


# Serializer for service booking list

class ServiceBookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceBooking_db
        fields = '__all__'

#   service booking progress

class ServiceBookingProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceBookingProgress_db
        fields = '__all__'

        

