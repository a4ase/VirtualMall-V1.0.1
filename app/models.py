from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.conf import settings
import uuid
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Sum as DSum
from django.utils import timezone
from django.db.models import Q
from django.core.exceptions import ValidationError
from .fields import WebPImageField

# Create your models here.
class AdminUser_db(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    username = models.CharField(max_length=100, unique=True)
    password = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Category_db(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    image = WebPImageField(upload_to='category_images/', blank=True, null=True)
    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class BusinessCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, help_text="Brief description of the business type")
    icon = WebPImageField(upload_to='category_icons/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0, help_text="Display order on the frontend")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        verbose_name = "Business Category"
        verbose_name_plural = "Business Categories"
        ordering = ['order', 'name']
    def __str__(self):
        return self.name
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
INDIA_STATES = [
    ("Andhra Pradesh", "Andhra Pradesh"),
    ("Arunachal Pradesh", "Arunachal Pradesh"),
    ("Assam", "Assam"),
    ("Bihar", "Bihar"),
    ("Chhattisgarh", "Chhattisgarh"),
    ("Goa", "Goa"),
    ("Gujarat", "Gujarat"),
    ("Haryana", "Haryana"),
    ("Himachal Pradesh", "Himachal Pradesh"),
    ("Jharkhand", "Jharkhand"),
    ("Karnataka", "Karnataka"),
    ("Kerala", "Kerala"),
    ("Madhya Pradesh", "Madhya Pradesh"),
    ("Maharashtra", "Maharashtra"),
    ("Manipur", "Manipur"),
    ("Meghalaya", "Meghalaya"),
    ("Mizoram", "Mizoram"),
    ("Nagaland", "Nagaland"),
    ("Odisha", "Odisha"),
    ("Punjab", "Punjab"),
    ("Rajasthan", "Rajasthan"),
    ("Sikkim", "Sikkim"),
    ("Tamil Nadu", "Tamil Nadu"),
    ("Telangana", "Telangana"),
    ("Tripura", "Tripura"),
    ("Uttar Pradesh", "Uttar Pradesh"),
    ("Uttarakhand", "Uttarakhand"),
    ("West Bengal", "West Bengal"),
    ("Delhi", "Delhi"),
    ("Jammu & Kashmir", "Jammu & Kashmir"),
    ("Ladakh", "Ladakh"),
    ("Puducherry", "Puducherry"),
    ("Chandigarh", "Chandigarh"),
]
SHIPPING_SCOPE = [
    ("local", "Local (City/District)"),
    ("state", "State-wide"),
    ("national", "Pan-India"),
    ("international", "International"),
]


class Plan_db(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('draft', 'Draft'),
    )
    BRANDING_CHOICES = (
        ('standard', 'Standard Theme'),
        ('custom', 'Custom Theme'),
        ('whitelabel', 'White-label'),
    )
    SUPPORT_CHOICES = (
        ('email', 'Email'),
        ('priority_chat', 'Priority Chat'),
        ('dedicated', '24/7 Dedicated'),
    )
    name             = models.CharField(max_length=100)
    description      = models.TextField(blank=True)
    price            = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    duration_days    = models.PositiveIntegerField(default=30, help_text="Plan validity in days (e.g. 30, 90, 365)")
    commission_rate  = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    product_limit    = models.PositiveIntegerField(default=0)
    free_trial_days  = models.PositiveIntegerField(default=0)
    branding         = models.CharField(max_length=20, choices=BRANDING_CHOICES, default='standard')
    logo_upload      = models.BooleanField(default=False)
    support          = models.CharField(max_length=20, choices=SUPPORT_CHOICES, default='email')
    status           = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    is_featured      = models.BooleanField(default=False)
    features         = models.TextField(blank=True, help_text="Comma-separated features")
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['price']

    def __str__(self):
        return str(self.name)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_featured:
            Plan_db.objects.exclude(id=self.id).update(is_featured=False)

VENDOR_TYPES = (
    ('product', 'Product-Based (Retail/Store)'),
    ('service', 'Service-Based (Professional Services)'),
    ('both', 'Hybrid (Products & Services)'),
)

class Vendor_db(models.Model):
    legal_name      = models.CharField(max_length=200, blank=True)
    name            = models.CharField(max_length=200)
    store_slug      = models.SlugField(max_length=100, unique=True, blank=True, null=True)
    shop_name       = models.CharField(max_length=200, blank=True)
    logo            = WebPImageField(upload_to='vendor_logos/', blank=True, null=True)
    tagline         = models.CharField(max_length=300, blank=True)
    contact_person  = models.CharField(max_length=200, blank=True)
    email           = models.EmailField(unique=True)
    support_email   = models.EmailField(blank=True)
    phone           = models.CharField(max_length=15)
    whatsapp        = models.CharField(max_length=15, blank=True)
    address         = models.TextField(blank=True)
    city            = models.CharField(max_length=100, blank=True)
    state           = models.CharField(max_length=100, choices=INDIA_STATES, blank=True)
    pincode         = models.CharField(max_length=10, blank=True)
    gstin           = models.CharField(max_length=20, blank=True)
    bank_name       = models.CharField(max_length=200, blank=True)
    pan             = models.CharField(max_length=15, blank=True)
    bank_holder     = models.CharField(max_length=200, blank=True)
    bank_account    = models.CharField(max_length=30, blank=True)
    ifsc            = models.CharField(max_length=15, blank=True)
    bank_name       = models.CharField(max_length=200, blank=True)
    bank_branch     = models.CharField(max_length=200, blank=True)
    plan                = models.ForeignKey(
                              'Plan_db', null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='vendors'
                          )
    subscription_start  = models.DateField(null=True, blank=True)
    subscription_expiry = models.DateField(null=True, blank=True)
    max_products        = models.PositiveIntegerField(default=10)
    shipping_scope      = models.CharField(max_length=20, choices=SHIPPING_SCOPE, default='national')
    tos_agreed          = models.BooleanField(default=False)
    username            = models.CharField(max_length=100, unique=True)
    password            = models.CharField(max_length=100)
    is_active           = models.BooleanField(default=True)
    created_at          = models.DateTimeField(auto_now_add=True)
    updated_at          = models.DateTimeField(auto_now=True)
    business_category   = models.ForeignKey(
                              BusinessCategory,
                              on_delete=models.SET_NULL,
                              null=True, blank=True,
                              related_name='vendors'
                          )
    vendor_address      = models.TextField(blank=True)
    vendor_city         = models.CharField(max_length=100, blank=True)
    vendor_state        = models.CharField(max_length=100, choices=INDIA_STATES, blank=True)
    vendor_pincode      = models.CharField(max_length=10, blank=True)
    preferred_currency  = models.CharField(max_length=10, default='INR')
    cancelled_cheque    = models.FileField(upload_to='vendor_cheques/', blank=True, null=True)
    vendor_type = models.CharField(
        max_length=20, 
        choices=VENDOR_TYPES, 
        help_text="Does this vendor sell physical products or provide services?")
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Vendor"
        verbose_name_plural = "Vendors"

    def __str__(self):
        return f"{self.name} ({self.username})"
    def is_subscription_expired(self):
        from django.utils import timezone
        if not self.subscription_expiry:
            return False
        return self.subscription_expiry < timezone.now().date()

    def save(self, *args, **kwargs):
        # Auto-generate slug
        if not self.store_slug and self.name:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Vendor_db.objects.filter(store_slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.store_slug = slug

        # Auto-calculate subscription expiry when plan is assigned
        if self.plan and self.plan.duration_days:
            from django.utils import timezone
            from datetime import timedelta
            if not self.subscription_start:
                self.subscription_start = timezone.now().date()
            self.subscription_expiry = self.subscription_start + timedelta(days=self.plan.duration_days)
        else:
            self.subscription_start  = None
            self.subscription_expiry = None

        super().save(*args, **kwargs)

class PlanHistory_db(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    )

    vendor          = models.ForeignKey(Vendor_db, on_delete=models.CASCADE, related_name='plan_histories')
    plan            = models.ForeignKey(Plan_db, on_delete=models.SET_NULL, null=True, blank=True)
    plan_name       = models.CharField(max_length=100)
    plan_price      = models.DecimalField(max_digits=10, decimal_places=2)
    status          = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    started_at      = models.DateTimeField(auto_now_add=True)
    ended_at        = models.DateTimeField(null=True, blank=True)
    changed_by      = models.ForeignKey(
                          User, on_delete=models.SET_NULL,
                          null=True, blank=True, related_name='plan_changes'
                      )
    notes           = models.TextField(blank=True)

    class Meta:
        ordering = ['-started_at']
        verbose_name = "Plan History"
        verbose_name_plural = "Plan Histories"

    def __str__(self):
        return f"{self.vendor.name} — {self.plan_name} ({self.status})"


class Unit_db(models.Model):
    """Product measurement units like kg, liters, pieces, etc."""
    name = models.CharField(max_length=100, unique=True, help_text="e.g., Kilograms, Liters")
    short_name = models.CharField(max_length=20, unique=True, help_text="e.g., kg, L, pcs")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Unit"
        verbose_name_plural = "Units"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.short_name})"

    @property
    def product_count(self):
        return 0


# ─────────────────────────────────────────────────────────────────────────────
# PRODUCT MODEL — with barcode support
# ─────────────────────────────────────────────────────────────────────────────




class Product(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('out_of_stock', 'Out of Stock'),
    )
    PRODUCT_TYPE_CHOICES = (
        ('physical', 'Physical'),
        ('digital', 'Digital'),
        ('service', 'Service'),
    )
    SELLING_TYPE_CHOICES = (
        ('b2c', 'B2C'),
        ('b2b', 'B2B'),
    )

    product_id        = models.CharField(max_length=20, unique=True, blank=True)
    name              = models.CharField(max_length=255)
    slug              = models.SlugField(max_length=300, unique=True, blank=True)
    brand             = models.CharField(max_length=200, blank=True)
    short_description = models.TextField(blank=True)
    description       = models.TextField(blank=True)
    category          = models.ForeignKey(
                            Category_db, on_delete=models.SET_NULL,
                            null=True, blank=True, related_name='products'
                        )
    vendor            = models.ForeignKey(
                            Vendor_db, on_delete=models.SET_NULL,
                            null=True, blank=True, related_name='products'
                        )
    price             = models.DecimalField(max_digits=10, decimal_places=2)
    compare_price     = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock             = models.PositiveIntegerField(default=0)
    sku               = models.CharField(max_length=100, blank=True)
    cover_image       = WebPImageField(upload_to='product_covers/', blank=True, null=True)
    tags              = models.CharField(max_length=500, blank=True, help_text="Comma-separated tags")
    product_type      = models.CharField(max_length=20, choices=PRODUCT_TYPE_CHOICES, blank=True)
    status            = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    added_by_admin    = models.BooleanField(default=False)


    created_at        = models.DateTimeField(auto_now_add=True)
    updated_at        = models.DateTimeField(auto_now=True)
    discounts         = models.IntegerField(default=0)

    unit = models.ForeignKey(
        'Unit_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products'
    )
    subcategory = models.ForeignKey(
        'SubCategory_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products'
    )

    selling_type = models.CharField(max_length=10, choices=SELLING_TYPE_CHOICES, default='b2c')
    min_order_quantity = models.PositiveIntegerField(default=1)
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Product"
        verbose_name_plural = "Products"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # ── Auto-generate slug ────────────────────────────────────────────────
        if not self.slug:
            base_slug = slugify(self.name)
            slug, counter = base_slug, 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        # ── Auto-update status when stock hits 0 ──────────────────────────────
        if self.stock == 0 and self.status == 'active':
            self.status = 'out_of_stock'

        super().save(*args, **kwargs)

        # ── Auto product_id after first save ──────────────────────────────────
        if not self.product_id:
            self.product_id = f"PRD-{self.pk:06d}"
            Product.objects.filter(pk=self.pk).update(product_id=self.product_id)

         


class ProductImage(models.Model):
    """Multiple product photos."""
    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image      = WebPImageField(upload_to='product_images/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.product.name}"


class ProductVariant_db(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    vendor = models.ForeignKey(
        'Vendor_db',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='variants'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class ProductVariantValue_db(models.Model):
    product_id = models.ForeignKey(Product, on_delete=models.CASCADE, null=True, blank=True)
    name=models.CharField(max_length=100)
    variant=models.ForeignKey(ProductVariant_db,on_delete=models.CASCADE)
    value=models.CharField(max_length=100)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)

class WholesalePrice(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='wholesale_prices'
    )
    min_quantity = models.PositiveIntegerField()
    max_quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    class Meta:
        ordering = ['min_quantity']

    def __str__(self):
        return f"{self.product.name} - {self.min_quantity} to {self.max_quantity}"

class Customer_db(models.Model):
    full_name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, unique=True)
    username = models.CharField(max_length=100, unique=True)
    password = models.CharField(max_length=100)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, choices=INDIA_STATES, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    landmark = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False, help_text="Email/Phone OTP verified")
    preferred_currency = models.CharField(max_length=10, default='INR')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Customer"
        verbose_name_plural = "Customers"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} (@{self.username})"

class CustomerAddress_db(models.Model):
    customer = models.ForeignKey(Customer_db,on_delete=models.CASCADE,related_name='saved_addresses')
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    landmark = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, choices=INDIA_STATES)
    pincode = models.CharField(max_length=10)
    address_type = models.CharField(
        max_length=20,
        choices=[
            ('home', 'Home'),
            ('work', 'Work'),
            ('other', 'Other'),
        ],
        default='home'
    )
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['-is_default', '-created_at']
    def __str__(self):
        return f"{self.full_name} - {self.address_type}"
    
class GiftCard(models.Model):
    STATUS_CHOICES = (
        ('active',   'Active'),
        ('redeemed', 'Redeemed'),
        ('inactive', 'Inactive'),
        ('expired',  'Expired'),
    )

    code         = models.CharField(max_length=20, unique=True, blank=True)
    customer     = models.ForeignKey(
                       'Customer_db', on_delete=models.SET_NULL,
                       null=True, blank=True, related_name='gift_cards'
                   )
    issued_date  = models.DateField()
    expiry_date  = models.DateField()
    amount       = models.DecimalField(max_digits=10, decimal_places=2)
    balance      = models.DecimalField(max_digits=10, decimal_places=2)
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    issued_by    = models.ForeignKey(
                       User, on_delete=models.SET_NULL,
                       null=True, blank=True, related_name='issued_gift_cards'
                   )
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)
    min_purchase_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    vendor = models.ForeignKey(
      'Vendor_db',
      on_delete=models.SET_NULL,
      null=True,
      blank=True,
      related_name='gift_cards',
      help_text="If set, this card was issued by the vendor. If null, issued by admin."
  )
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Gift Card"
        verbose_name_plural = "Gift Cards"

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        if not self.code:
            last = GiftCard.objects.order_by('-id').first()
            next_num = (last.id + 1) if last else 1001
            self.code = f"GFT{next_num}"
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        from django.utils import timezone
        return self.expiry_date < timezone.now().date()


class GiftCardTransaction(models.Model):
    TRANSACTION_TYPE = (
        ('purchase', 'Purchase'),
        ('refund',   'Refund'),
        ('topup',    'Top Up'),
        ('redeem',   'Redeem'),
    )

    gift_card        = models.ForeignKey(
                           GiftCard, on_delete=models.CASCADE,
                           related_name='transactions'
                       )
    date             = models.DateField()
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE)
    store            = models.CharField(max_length=200, blank=True)
    amount           = models.DecimalField(max_digits=10, decimal_places=2)
    balance_after    = models.DecimalField(max_digits=10, decimal_places=2)
    note             = models.TextField(blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.gift_card.code} — {self.transaction_type} ₹{self.amount}"


class Discount(models.Model):
    DISCOUNT_TYPE_CHOICES = (
        ('percentage', 'Percentage'),
        ('flat', 'Flat'),
    )

    name          = models.CharField(max_length=200)
    image = WebPImageField(upload_to='discount_banners/',null=True,blank=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES)
    value         = models.DecimalField(max_digits=10, decimal_places=2)
    applicable_for = models.CharField(max_length=20, default='all')
    products      = models.ManyToManyField('Product', blank=True, related_name='standalone_discounts')
    services = models.ManyToManyField('Service_db', blank=True, related_name='standalone_discounts')
    selected_packages = models.ManyToManyField('ServicePackage',blank=True,related_name='package_discounts')
    valid_from    = models.DateField()
    valid_till    = models.DateField()
    valid_days    = models.CharField(max_length=200, blank=True, help_text="Comma-separated: Monday,Tuesday...")
    is_active     = models.BooleanField(default=True)
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)
    vendor         = models.ForeignKey(
                         'Vendor_db',
                         on_delete=models.CASCADE,
                         null=True,
                         blank=True,
                         related_name='vendor_discounts',
                         help_text="If set, this discount belongs to the vendor. If null, it is an admin discount.",
                     )

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Discount"
        verbose_name_plural = "Discounts"

    def __str__(self):
        return self.name

    def get_valid_days_list(self):
        return [d.strip() for d in self.valid_days.split(',') if d.strip()]

    def calculate_discount(self, price):

        price = Decimal(str(price))
        value = self.value

        if self.discount_type == 'percentage':
            discount_amount = price * value / Decimal('100')

        elif self.discount_type == 'flat':
            discount_amount = value

        else:
            discount_amount = Decimal('0')

        discount_amount = min(discount_amount, price)

        final_price = price - discount_amount

        return {
            'original_price': price,
            'discount_amount': discount_amount,
            'final_price': final_price,
        }

class Coupon(models.Model):
    COUPON_TYPE = (
        ('fixed', 'Fixed'),
        ('percentage', 'Percentage'),
    )

    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    coupon_type = models.CharField(max_length=20, choices=COUPON_TYPE)
    discount = models.FloatField()
    limit = models.IntegerField(default=0)
    used_count = models.PositiveIntegerField(default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    vendor = models.ForeignKey(Vendor_db, on_delete=models.CASCADE, related_name='vendor_coupons',null=True, blank=True)

    def __str__(self):
        return self.name


class AccountType_db(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Account Type"
        verbose_name_plural = "Account Types"
        ordering = ['name']

    def __str__(self):
        return self.name


class BankAccount_db(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('closed', 'Closed'),
    )

    account_holder_name = models.CharField(max_length=200)
    account_number = models.CharField(max_length=50, unique=True)
    account_type = models.ForeignKey(
        AccountType_db,
        on_delete=models.PROTECT,
        related_name='bank_accounts'
    )
    opening_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    current_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    description = models.TextField(blank=True, max_length=300, help_text="Maximum 60 words")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    bank_name = models.CharField(max_length=200, blank=True)
    branch = models.CharField(max_length=200, blank=True)
    ifsc_code = models.CharField(max_length=15, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_bank_accounts'
    )

    class Meta:
        verbose_name = "Bank Account"
        verbose_name_plural = "Bank Accounts"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.account_holder_name} - {self.account_number}"

    def save(self, *args, **kwargs):
        if not self.pk and not self.current_balance:
            self.current_balance = self.opening_balance
        super().save(*args, **kwargs)

    @property
    def balance(self):
        return self.current_balance

    def word_count(self):
        if self.description:
            return len(self.description.split())
        return 0


class MoneyTransfer(models.Model):
    PAYMENT_METHOD_CHOICES = (
        ('bank_transfer', 'Bank Transfer'),
        ('upi',           'UPI'),
        ('neft',          'NEFT'),
        ('rtgs',          'RTGS'),
        ('imps',          'IMPS'),
        ('cheque',        'Cheque'),
        ('cash',          'Cash'),
        ('other',         'Other'),
    )
    STATUS_CHOICES = (
        ('pending',   'Pending'),
        ('completed', 'Completed'),
        ('failed',    'Failed'),
        ('refund',    'Refund'),
    )

    reference_number = models.CharField(max_length=20, unique=True, blank=True)
    vendor           = models.ForeignKey(
                           'Vendor_db', on_delete=models.CASCADE,
                           related_name='money_transfers'
                       )
    to_bank_account  = models.ForeignKey(
                           'BankAccount_db', on_delete=models.SET_NULL,
                           null=True, blank=True,
                           related_name='received_transfers',
                           help_text="Admin bank account that received the money"
                       )
    amount           = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method   = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='bank_transfer')
    status           = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    date             = models.DateField()
    note             = models.TextField(blank=True)
    transaction_proof = models.FileField(upload_to='transfer_proofs/', blank=True, null=True)
    recorded_by      = models.ForeignKey(
                           'auth.User', on_delete=models.SET_NULL,
                           null=True, blank=True, related_name='recorded_transfers'
                       )
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = "Money Transfer"
        verbose_name_plural = "Money Transfers"

    def __str__(self):
        return f"{self.reference_number} — {self.vendor.name} ₹{self.amount}"

    def save(self, *args, **kwargs):
        if not self.reference_number:
            last = MoneyTransfer.objects.order_by('-id').first()
            next_num = (last.id + 1) if last else 1001
            self.reference_number = f"MT{next_num}"

        if self.pk:
            try:
                old = MoneyTransfer.objects.get(pk=self.pk)
                if old.status != 'completed' and self.status == 'completed':
                    if self.to_bank_account:
                        self.to_bank_account.current_balance += self.amount
                        self.to_bank_account.save()
                elif old.status == 'completed' and self.status != 'completed':
                    if self.to_bank_account:
                        self.to_bank_account.current_balance -= self.amount
                        self.to_bank_account.save()
            except MoneyTransfer.DoesNotExist:
                pass
        else:
            if self.status == 'completed' and self.to_bank_account:
                self.to_bank_account.current_balance += self.amount
                self.to_bank_account.save()

        super().save(*args, **kwargs)


class Order_db(models.Model):
    ORDER_STATUS_CHOICES = (
        ('pending',    'Pending'),
        ('confirmed',  'Confirmed'),
        ('processing', 'Processing'),
        ('shipped',    'Shipped'),
        ('delivered',  'Delivered'),
        ('cancelled',  'Cancelled'),
        ('returned',   'Returned'),
        ('refunded',   'Refunded'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('unpaid',    'Unpaid'),
        ('paid',      'Paid'),
        ('partial',   'Partial'),
        ('refunded',  'Refunded'),
        ('failed',    'Failed'),
    )
    PAYMENT_METHOD_CHOICES = (
        ('cod',           'Cash on Delivery'),
        ('upi',           'UPI'),
        ('card',          'Card'),
        ('net_banking',   'Net Banking'),
        ('wallet',        'Wallet'),
        ('gift_card',     'Gift Card'),
        ('other',         'Other'),
    )
    SHIPPING_STATUS_CHOICES = (
        ('not_shipped', 'Not Shipped'),
        ('processing',  'Processing'),
        ('dispatched',  'Dispatched'),
        ('in_transit',  'In Transit'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered',   'Delivered'),
        ('returned',    'Returned'),
        ('failed',      'Failed Delivery'),
    )
    ORDER_TYPE_CHOICES = (
        ('admin',  'Admin Order'),
        ('vendor', 'Vendor Order'),
        ('mixed',  'Mixed Order'),
    )

    order_type      = models.CharField(max_length=10, choices=ORDER_TYPE_CHOICES, default='admin')
    order_id        = models.CharField(max_length=20, unique=True, blank=True)
    order_number    = models.CharField(max_length=50, unique=True, blank=True)
    checkout_group_id = models.CharField(max_length=50,blank=True,null=True,db_index=True)
    customer        = models.ForeignKey('Customer_db', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    vendor          = models.ForeignKey('Vendor_db', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    coupon          = models.ForeignKey('Coupon', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    gift_card       = models.ForeignKey('GiftCard', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    subtotal        = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    coupon_discount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    gift_card_amount= models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    tax_amount      = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    shipping_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount    = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    commission_rate = models.DecimalField(max_digits=5,decimal_places=2,default=0.00)
    admin_commission = models.DecimalField(max_digits=12,decimal_places=2,default=0.00)
    vendor_amount = models.DecimalField(max_digits=12,decimal_places=2,default=0.00)
    payment_method  = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cod')
    payment_status  = models.CharField(max_length=15, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    transaction_id  = models.CharField(max_length=200, blank=True)
    order_status    = models.CharField(max_length=15, choices=ORDER_STATUS_CHOICES, default='pending')
    shipping_status = models.CharField(max_length=25, choices=SHIPPING_STATUS_CHOICES, default='not_shipped')
    tracking_number = models.CharField(max_length=100, blank=True)
    shipping_carrier= models.CharField(max_length=100, blank=True)
    shipping_name       = models.CharField(max_length=200, blank=True)
    shipping_phone      = models.CharField(max_length=15, blank=True)
    shipping_email      = models.EmailField(blank=True)
    shipping_address    = models.TextField(blank=True)
    shipping_city       = models.CharField(max_length=100, blank=True)
    shipping_state      = models.CharField(max_length=100, blank=True)
    shipping_pincode    = models.CharField(max_length=10, blank=True)
    shipping_landmark   = models.CharField(max_length=200, blank=True)
    customer_note   = models.TextField(blank=True)
    admin_note      = models.TextField(blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)
    delivered_at    = models.DateTimeField(null=True, blank=True)
    cancelled_at    = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True, null=True)
    is_paid         = models.BooleanField(default=False)
    is_gift         = models.BooleanField(default=False)
    gift_message    = models.TextField(blank=True)
    # Refund Information
    refund_amount = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True)
    refund_date = models.DateTimeField(null=True, blank=True)
    refund_transaction_id = models.CharField(max_length=255,null=True,blank=True)
    refund_note = models.TextField(null=True,blank=True)
    refund_status = models.CharField(
            max_length=20,
            choices=[
                ('not_requested', 'Not Requested'),
                ('pending', 'Pending'),
                ('processing', 'Processing'),
                ('completed', 'Completed'),
                ('failed', 'Failed'),
                ('refunded', 'Refunded'),
            ],
            default='not_requested'
        )
    refund_method = models.CharField(max_length=50,null=True,blank=True)
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Order"
        verbose_name_plural = "Orders"

    def __str__(self):
        return f"{self.order_number} — {self.customer.full_name if self.customer else 'Guest'}"

    def save(self, *args, **kwargs):
        is_new = not self.pk

        if is_new:
            last_order = Order_db.objects.order_by('-id').first()
            next_id = (last_order.pk + 1) if last_order else 1

            self.order_id = f"ORD-{next_id:06d}"
            self.order_number = f"ORD-{timezone.now().year}-{next_id:05d}"

        super().save(*args, **kwargs)

    def calculate_order_type(self):
        items = self.items.select_related('product', 'vendor').all()
        has_admin_products  = False
        has_vendor_products = False
        vendors_set = set()
        for item in items:
            if item.product and item.product.added_by_admin:
                has_admin_products = True
            else:
                has_vendor_products = True
                if item.vendor:
                    vendors_set.add(item.vendor.id)
        if has_admin_products and has_vendor_products:
            order_type = 'mixed'; vendor = None
        elif has_admin_products:
            order_type = 'admin'; vendor = None
        elif len(vendors_set) == 1:
            order_type = 'vendor'
            vendor = items.first().vendor if items.exists() else None
        else:
            order_type = 'mixed'; vendor = None
        self.order_type = order_type
        self.vendor = vendor
        self.save()
        return order_type

    def calculate_commission(self):
        if self.order_type != 'vendor' or not self.vendor or not self.vendor.plan:
            self.commission_rate = Decimal('0.00')
            self.admin_commission = Decimal('0.00')
            self.vendor_amount = Decimal('0.00')
        else:
            rate = self.vendor.plan.commission_rate

            self.commission_rate = rate

            self.admin_commission = (
                self.total_amount * rate / Decimal('100')
            ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

            self.vendor_amount = (
                self.total_amount - self.admin_commission
            ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        self.save(update_fields=[
            'commission_rate',
            'admin_commission',
            'vendor_amount'
        ])

    def is_admin_order(self):  return self.order_type == 'admin'
    def is_vendor_order(self): return self.order_type == 'vendor'
    def is_mixed_order(self):  return self.order_type == 'mixed'

    def get_vendors(self):
        return Vendor_db.objects.filter(order_items__order=self).distinct()

    def get_admin_items_total(self):
        from decimal import Decimal
        return self.items.filter(product__added_by_admin=True).aggregate(
            total=models.Sum('line_total'))['total'] or Decimal('0.00')

    def get_vendor_items_total(self):
        from decimal import Decimal
        return self.items.filter(product__added_by_admin=False).aggregate(
            total=models.Sum('line_total'))['total'] or Decimal('0.00')

    @property
    def item_count(self):
        return self.items.aggregate(total=models.Sum('quantity'))['total'] or 0

    @property
    def is_cancellable(self):
        return self.order_status in ['pending', 'confirmed']


class OrderItem_db(models.Model):
    order           = models.ForeignKey(Order_db, on_delete=models.CASCADE, related_name='items')
    product         = models.ForeignKey('Product', on_delete=models.SET_NULL, null=True, blank=True, related_name='order_items')
    vendor          = models.ForeignKey('Vendor_db', on_delete=models.SET_NULL, null=True, blank=True, related_name='order_items')
    product_name    = models.CharField(max_length=255)
    product_sku     = models.CharField(max_length=100, blank=True)
    product_image   = models.CharField(max_length=500, blank=True)
    variant_details = models.CharField(max_length=300, blank=True)
    unit_price      = models.DecimalField(max_digits=10, decimal_places=2)
    quantity        = models.PositiveIntegerField(default=1)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    tax_amount      = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    line_total      = models.DecimalField(max_digits=12, decimal_places=2)
    created_at      = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['id']
        verbose_name = "Order Item"
        verbose_name_plural = "Order Items"
    def __str__(self):
        return f"{self.order.order_number} — {self.product_name} x{self.quantity}"
    def save(self, *args, **kwargs):
        discount = Decimal(str(self.discount_amount or 0))
        tax = Decimal(str(self.tax_amount or 0))
        self.line_total = (self.unit_price * self.quantity) - discount + tax
        super().save(*args, **kwargs)
    def is_admin_product(self):
        return self.product and self.product.added_by_admin
    def is_vendor_product(self):
        return self.product and not self.product.added_by_admin

class OrderCancellationRequest_db(models.Model):

    REQUEST_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )

    REFUND_STATUS_CHOICES = (
        ('not_required', 'Not Required'),
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )

    order_item = models.ForeignKey(
        OrderItem_db,
        on_delete=models.CASCADE,
        related_name='cancellation_requests'
    )

    reason = models.TextField()

    request_status = models.CharField(
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        default='pending'
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_cancellation_requests'
    )

    review_note = models.TextField(blank=True)

    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    # Admin-managed refund information
    refund_status = models.CharField(
        max_length=20,
        choices=REFUND_STATUS_CHOICES,
        default='not_required'
    )

    refund_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    refund_transaction_id = models.CharField(
        max_length=255,
        blank=True
    )
    refund_requested = models.BooleanField(default=False)
    refund_note = models.TextField(blank=True)
    refund_date = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-requested_at']
        verbose_name = "Order Cancellation Request"
        verbose_name_plural = "Order Cancellation Requests"

    def __str__(self):
        return f"{self.order_item.order.order_number} - {self.order_item.product_name}"


class OrderRefundRequest_db(models.Model):

    REQUEST_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]

    REFUND_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    order = models.ForeignKey(
        Order_db,
        on_delete=models.CASCADE,
        related_name='refund_requests'
    )

    # NULL = Admin request
    # Vendor ID = That vendor's request
    vendor = models.ForeignKey(
        Vendor_db,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='order_refund_requests'
    )

    refund_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    request_status = models.CharField(
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        default='pending'
    )

    refund_status = models.CharField(
        max_length=20,
        choices=REFUND_STATUS_CHOICES,
        default='pending'
    )

    refund_requested = models.BooleanField(default=False)

    request_note = models.TextField(blank=True)
    review_note = models.TextField(blank=True)

    refund_transaction_id = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    refund_date = models.DateTimeField(null=True, blank=True)
    sales_return = models.ForeignKey(
        'SalesReturn',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='refund_requests'
    )
    class Meta:
        ordering = ['-requested_at']

        constraints = [
            # Order cancellation refunds
            models.UniqueConstraint(
                fields=['order', 'vendor'],
                condition=Q(sales_return__isnull=True),
                name='unique_order_vendor_refund_request'
            ),

            # Product return refunds
            models.UniqueConstraint(
                fields=['sales_return'],
                condition=Q(sales_return__isnull=False),
                name='unique_sales_return_refund_request'
            ),
        ]

    def __str__(self):
        owner = self.vendor.shop_name if self.vendor else "Admin"
        return f"{self.order.order_id} - {owner} Refund"


class Quotation_db(models.Model):

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('payment', 'Payment'),
        ('failed', 'Failed'),
        ('proceed', 'Proceed'),
        ('complete', 'Complete'),
    )

    PAYMENT_STATUS_CHOICES = (
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )

    PAYMENT_METHOD_CHOICES = (
        ('upi', 'UPI'),
        ('card', 'Card'),
        ('net_banking', 'Net Banking'),
        ('bank_transfer', 'Bank Transfer'),
        ('other', 'Other'),
    )

    quotation_number = models.CharField(max_length=50,unique=True,blank=True)
    vendor = models.ForeignKey(Vendor_db,on_delete=models.SET_NULL,null=True,blank=True,related_name='quotations')
    customer = models.ForeignKey(Customer_db,on_delete=models.SET_NULL,null=True,blank=True,related_name='quotations')
    product = models.ForeignKey(Product,on_delete=models.SET_NULL,null=True,blank=True,related_name='quotations')
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10,decimal_places=2)
    total_amount = models.DecimalField(max_digits=12,decimal_places=2)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='pending')
    payment_status = models.CharField(max_length=15,choices=PAYMENT_STATUS_CHOICES,default='unpaid')
    payment_method = models.CharField(max_length=20,choices=PAYMENT_METHOD_CHOICES,blank=True)
    transaction_id = models.CharField(max_length=200,blank=True)
    order = models.OneToOneField(Order_db,on_delete=models.SET_NULL,null=True,blank=True,related_name='quotation')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.quotation_number or f"Quotation {self.pk}"

class OrderStatusHistory_db(models.Model):
    order       = models.ForeignKey(Order_db, on_delete=models.CASCADE, related_name='status_history')
    old_status  = models.CharField(max_length=20, blank=True)
    new_status  = models.CharField(max_length=20)
    changed_by  = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='order_status_changes')
    note        = models.TextField(blank=True)
    changed_at  = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-changed_at']
        verbose_name = "Order Status History"
        verbose_name_plural = "Order Status Histories"
    def __str__(self):
        return f"{self.order.order_number}: {self.old_status} → {self.new_status}"


class SubCategory_db(models.Model):
    category    = models.ForeignKey(Category_db, on_delete=models.CASCADE, related_name='subcategories')
    name        = models.CharField(max_length=200)
    slug        = models.SlugField(unique=True, blank=True)
    code        = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    image       = WebPImageField(upload_to='subcategory_images/', blank=True, null=True)
    is_active   = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)
    class Meta:
        verbose_name = "Sub Category"
        verbose_name_plural = "Sub Categories"
        ordering = ['-created_at']
    def __str__(self):
        return f"{self.name} ({self.category.name})"
    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug, counter = base_slug, 1
            while SubCategory_db.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)



class SalesReturn(models.Model):
    RETURN_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('received', 'Received'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('paid',    'Paid'),
        ('unpaid',  'Unpaid'),
        ('overdue', 'Overdue'),
    )
    return_number   = models.CharField(max_length=20, unique=True, blank=True)
    reference       = models.CharField(max_length=100, blank=True)
    customer        = models.ForeignKey('Customer_db', on_delete=models.SET_NULL, null=True, blank=True, related_name='sales_returns')
    order           = models.ForeignKey('Order_db', on_delete=models.SET_NULL, null=True, blank=True, related_name='returns')
    date            = models.DateField()
    order_tax       = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    discount        = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    shipping        = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    subtotal        = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    grand_total     = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    paid_amount     = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    due_amount      = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    return_status   = models.CharField(max_length=10, choices=RETURN_STATUS_CHOICES, default='pending')
    payment_status  = models.CharField(max_length=10, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    note            = models.TextField(blank=True)
    created_by      = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_returns')
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)
    return_reason = models.TextField(blank=True)
    admin_note = models.TextField(blank=True)
    vendor = models.ForeignKey(
        'Vendor_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales_returns'
    )

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = "Sales Return"
        verbose_name_plural = "Sales Returns"
    def __str__(self):
        customer_name = self.customer.full_name if self.customer else "Guest"
        return f"{self.return_number} — {customer_name}"
    def save(self, *args, **kwargs):
        is_new = not self.pk
        super().save(*args, **kwargs)
        if is_new and not self.return_number:
            self.return_number = f"SR-{self.pk + 1000}"
            SalesReturn.objects.filter(pk=self.pk).update(return_number=self.return_number)
    def recalculate_totals(self):

        from decimal import Decimal
        from django.db.models import Sum

        self.subtotal = self.items.aggregate(
            s=Sum('line_total')
        )['s'] or Decimal('0.00')

        self.order_tax = Decimal(str(self.order_tax or 0))
        self.shipping = Decimal(str(self.shipping or 0))
        self.discount = Decimal(str(self.discount or 0))
        self.paid_amount = Decimal(str(self.paid_amount or 0))

        self.grand_total = (
            self.subtotal
            + self.order_tax
            + self.shipping
            - self.discount
        )

        self.due_amount = self.grand_total - self.paid_amount

        SalesReturn.objects.filter(pk=self.pk).update(
            subtotal=self.subtotal,
            grand_total=self.grand_total,
            due_amount=self.due_amount,
        )


class SalesReturnItem(models.Model):
    sales_return    = models.ForeignKey(SalesReturn, on_delete=models.CASCADE, related_name='items')
    product         = models.ForeignKey('Product', on_delete=models.SET_NULL, null=True, blank=True, related_name='return_items')
    product_name    = models.CharField(max_length=255)
    product_image   = models.CharField(max_length=500, blank=True)
    unit_price      = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    stock           = models.PositiveIntegerField(default=0)
    quantity        = models.PositiveIntegerField(default=1)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    tax_percent     = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    line_total      = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    created_at      = models.DateTimeField(auto_now_add=True)
    order_item = models.ForeignKey(
        'OrderItem_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales_return_items'
    )
    class Meta:
        ordering = ['id']
        verbose_name = "Sales Return Item"
        verbose_name_plural = "Sales Return Items"
    def __str__(self):
        return f"{self.sales_return.return_number} — {self.product_name} x{self.quantity}"
    def save(self, *args, **kwargs):
        from decimal import Decimal
        base       = self.unit_price * self.quantity
        tax_amount = base * (self.tax_percent / Decimal('100'))
        self.line_total = base + tax_amount - self.discount_amount
        super().save(*args, **kwargs)


class Review(models.Model):
    RATING_CHOICES = (
        (1, '1 - Very Poor'),
        (2, '2 - Poor'),
        (3, '3 - Average'),
        (4, '4 - Good'),
        (5, '5 - Excellent'),
    )
    STATUS_CHOICES = (
        ('published', 'Published'),
        ('pending', 'Pending'),
        ('rejected', 'Rejected'),
    )

    product = models.ForeignKey('Product', on_delete=models.CASCADE, null=True, blank=True, related_name='reviews')
    service = models.ForeignKey('Service_db', on_delete=models.CASCADE, null=True, blank=True, related_name='reviews')
    customer = models.ForeignKey('Customer_db', on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews')
    reviewer_name = models.CharField(max_length=200, blank=True)
    reviewer_email = models.EmailField(blank=True)
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES, default=5)
    title = models.CharField(max_length=300, blank=True)
    body = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='pending')
    admin_reply = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_recommended = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Review"
        verbose_name_plural = "Reviews"
        constraints = [
            models.UniqueConstraint(fields=['product', 'customer'], condition=models.Q(product__isnull=False, customer__isnull=False), name='unique_product_customer_review'),
            models.UniqueConstraint(fields=['service', 'customer'], condition=models.Q(service__isnull=False, customer__isnull=False), name='unique_service_customer_review'),
        ]

    def __str__(self):
        item = self.product or self.service
        return f"{self.reviewer_name or 'Anonymous'} — {item} ({self.rating}★)"

    def save(self, *args, **kwargs):
        if self.customer and not self.reviewer_name:
            self.reviewer_name = self.customer.full_name
            self.reviewer_email = self.customer.email
        super().save(*args, **kwargs)

class ServiceCategory_db(models.Model):
    name        = models.CharField(max_length=200)
    slug        = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    icon        = WebPImageField(upload_to='service_category_icons/', blank=True, null=True)
    is_active   = models.BooleanField(default=True)
    order       = models.PositiveIntegerField(default=0)
    vendor      = models.ForeignKey(          # ← ADD THIS
        'Vendor_db',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='service_categories'
    )
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug, counter = base_slug, 1
            while ServiceCategory_db.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

class Service_db(models.Model):
    STATUS_CHOICES = (
        ('active',      'Active'),
        ('inactive',    'Inactive'),
        ('unavailable', 'Unavailable'),
    )
    DURATION_UNIT_CHOICES = (
        ('minutes', 'Minutes'),
        ('hours',   'Hours'),
        ('days',    'Days'),
    )
    LOCATION_TYPE_CHOICES = (
        ('vendor_shop', 'Service Provider Location Only'),
        ('customer_home', 'Customer Home Only'),
        ('both', 'Both Home & Service Provider Location'),
    )
    CANCELLATION_POLICY_CHOICES = (
        ('flexible', 'Flexible (Full refund)'),
        ('moderate', 'Moderate (50% refund)'),
        ('strict',   'Strict (No refund)'),
    )

    SERVICE_MODE_CHOICES = (
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('hybrid', 'Hybrid'),
    )

    LOCATION_SCOPE_CHOICES = (
        ('specific', 'Specific Location'),
        ('city', 'City'),
        ('district', 'District'),
        ('state', 'State'),
        ('country', 'Country (India)'),
    )

    AVAILABILITY_CHOICES = (
        ('all', 'All Days'),
        ('weekdays', 'Weekdays'),
        ('weekends', 'Weekends'),
        ('custom', 'Custom'),
    )

    DAY_CHOICES = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]
 
    service_id          = models.CharField(max_length=20, unique=True, blank=True)
    name                = models.CharField(max_length=255)
    slug                = models.SlugField(max_length=300, unique=True, blank=True)
    service_category    = models.ForeignKey(
                              'ServiceCategory_db', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='services'
                          )
    vendor              = models.ForeignKey(
                              'Vendor_db', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='services'
                          )
    short_description   = models.TextField(blank=True)
    description         = models.TextField(blank=True)
    requirements        = models.TextField(blank=True, help_text="What should the customer prepare before the service?")
    price               = models.DecimalField(max_digits=10, decimal_places=2)
    compare_price       = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    duration            = models.PositiveIntegerField(default=60, help_text="Duration value e.g. 60")
    duration_unit       = models.CharField(max_length=10, choices=DURATION_UNIT_CHOICES, default='minutes')
    cover_image         = WebPImageField(upload_to='service_covers/', blank=True, null=True)
    tags                = models.CharField(max_length=500, blank=True, help_text="Comma-separated tags")
    is_home_service     = models.BooleanField(default=False, help_text="Can be done at customer's location")
 
    # ── New fields ──
    location_type       = models.CharField(max_length=20, choices=LOCATION_TYPE_CHOICES, default='vendor_shop',help_text="Where is this service delivered?")
    min_notice          = models.PositiveIntegerField(default=2,help_text="Minimum advance notice required to book (in hours)")
    cancellation_policy = models.CharField(max_length=10, choices=CANCELLATION_POLICY_CHOICES, default='flexible')
    added_by_admin      = models.BooleanField(default=False)
    status              = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    created_at          = models.DateTimeField(auto_now_add=True)
    updated_at          = models.DateTimeField(auto_now=True)

    # ── Service Mode & Location Management ──
    service_mode = models.CharField(max_length=10,choices=SERVICE_MODE_CHOICES,default='offline')
    location_scope = models.CharField(max_length=10,choices=LOCATION_SCOPE_CHOICES,blank=True,default='')
    service_location = models.CharField(max_length=255,blank=True,help_text="Selected service location")
    service_radius = models.DecimalField( max_digits=7,decimal_places=2,null=True,blank=True,help_text="Service coverage radius in KM")

    # Service Availability
    availability_type = models.CharField(max_length=10,choices=AVAILABILITY_CHOICES,default='all')
    available_days = models.JSONField(default=list,blank=True)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True,blank=True)
    # Cancellation Time
    cancellation_time = models.PositiveIntegerField(default=0,blank=True)
    cancellation_unit = models.CharField(max_length=10,choices=[
            ('minutes', 'Minutes'),
            ('hours', 'Hours'),
            ('days', 'Days'),
        ],
        default='hours'
    )
    class Meta:
        verbose_name        = "Service"
        verbose_name_plural = "Services"
        ordering            = ['-created_at']
 
    def __str__(self):
        return self.name
 
    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug, counter = base_slug, 1
            while Service_db.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
 
        if not self.service_id:
            self.service_id = f"SRV-{self.pk:06d}"
            Service_db.objects.filter(pk=self.pk).update(service_id=self.service_id)

class ServiceLocation_db(models.Model):

    service = models.ForeignKey(
        Service_db,
        on_delete=models.CASCADE,
        related_name='service_locations'
    )

    location_name = models.CharField(max_length=255)

    class Meta:
        db_table = 'service_locations'

    def __str__(self):
        return self.location_name
    
class ServiceImage(models.Model):
    service    = models.ForeignKey(Service_db, on_delete=models.CASCADE, related_name='images')
    image      = WebPImageField(upload_to='service_images/')
    created_at = models.DateTimeField(auto_now_add=True)
 
    def __str__(self):
        return f"Image for {self.service.name}"

class ServicePackage(models.Model):
    service = models.ForeignKey(
        Service_db,
        on_delete=models.CASCADE,
        related_name='packages'
    )

    package_name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    pricing_unit = models.CharField(max_length=50)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.package_name} - {self.service.name}"


class ServicePackagePoint(models.Model):
    package = models.ForeignKey(
        ServicePackage,
        on_delete=models.CASCADE,
        related_name='points'
    )

    point = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.point

class Collection_db(models.Model):
    CREATED_BY_CHOICES = (
        ('admin', 'Admin'),
        ('vendor', 'Vendor'),
    ) 
    name        = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    order_id    = models.PositiveIntegerField(unique=True, null=True, blank=True)  
    image = WebPImageField(upload_to='collections/', null=True, blank=True)
    status      = models.CharField(                                                 
        max_length=10,
        choices=[('show', 'Show'), ('hide', 'Hide')],
        default='show'
    )
    created_by  = models.CharField(
        max_length=10, 
        choices=CREATED_BY_CHOICES, 
        default='admin'
    )
    vendor      = models.ForeignKey(
        'Vendor_db', 
        on_delete=models.CASCADE,
        null=True, 
        blank=True,
        related_name='collections'
    )
    products    = models.ManyToManyField('Product', blank=True, related_name='collections')
    created_at  = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['order_id', '-created_at']
 
    def __str__(self):
        return self.name

# service Booking

from decimal import Decimal, ROUND_HALF_UP


class ServiceBooking_db(models.Model):

    BOOKING_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('rejected', 'Rejected'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancel_requested', 'Cancellation Requested'),
        ('cancelled', 'Cancelled'),
    )

    PAYMENT_STATUS_CHOICES = (
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('partial', 'Partial'),
        ('refunded', 'Refunded'),
        ('failed', 'Failed'),
    )

    REFUND_STATUS_CHOICES = (
        ('not_required', 'Not Required'),
        ('pending', 'Refund Pending'),
        ('refunded', 'Refunded'),
    )

    BOOKING_SOURCE_CHOICES = (
        ('admin', 'Admin'),
        ('vendor', 'Vendor'),
    )

    CANCELLATION_STATUS_CHOICES = (
        ('not_requested', 'Not Requested'),
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    PAYMENT_METHOD_CHOICES = [
        ('online', 'Online Payment'),
        ('upi', 'UPI'),
        ('card', 'Card'),
    ]

    # Booking Information
    booking_id = models.CharField(
        max_length=20,
        unique=True,
        blank=True
    )

    customer = models.ForeignKey(
        'Customer_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='service_bookings'
    )

    vendor = models.ForeignKey(
        'Vendor_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='service_bookings'
    )

    service = models.ForeignKey(
        'Service_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bookings'
    )

    booking_source = models.CharField(
        max_length=10,
        choices=BOOKING_SOURCE_CHOICES,
        default='vendor'
    )

    # Booking Price
    service_name = models.CharField(max_length=255)

    service_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00
    )

    # Package Information
    package = models.ForeignKey(
        'ServicePackage',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bookings'
    )

    package_name = models.CharField(
        max_length=255,
        blank=True
    )

    package_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    pricing_unit = models.CharField(
        max_length=50,
        blank=True
    )

    # Appointment Information
    service_date = models.DateField()
    service_time = models.TimeField()
    # New Preferred Time Range
    preferred_time_from = models.TimeField(
        null=True,
        blank=True
    )

    preferred_time_to = models.TimeField(
        null=True,
        blank=True
    )
    service_location = models.ForeignKey(
        'ServiceLocation_db',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bookings'
    )

    service_address = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    customer_note = models.TextField(blank=True)
    vendor_note = models.TextField(blank=True)

    # Admin Commission
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00
    )

    admin_commission = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00
    )

    vendor_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00
    )

    # Booking Status
    booking_status = models.CharField(
        max_length=20,
        choices=BOOKING_STATUS_CHOICES,
        default='pending'
    )

    # Payment Information
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='online'
    )

    payment_status = models.CharField(
        max_length=15,
        choices=PAYMENT_STATUS_CHOICES,
        default='unpaid'
    )

    transaction_id = models.CharField(
        max_length=200,
        blank=True
    )

    # Cancellation Request
    cancellation_note = models.TextField(blank=True)

    cancellation_status = models.CharField(
        max_length=20,
        choices=CANCELLATION_STATUS_CHOICES,
        default='not_requested'
    )

    admin_cancellation_note = models.TextField(blank=True)

    cancellation_requested_at = models.DateTimeField(
        null=True,
        blank=True
    )
    cancellation_reviewed_at = models.DateTimeField( null=True, blank=True)
    # Refund Information
    refund_status = models.CharField(max_length=20,choices=REFUND_STATUS_CHOICES,default='not_required')
    refund_amount = models.DecimalField(max_digits=12,decimal_places=2,null=True,blank=True)
    refund_transaction_id = models.CharField(max_length=200,blank=True)
    refund_date = models.DateTimeField(null=True,blank=True)
    refund_note = models.TextField(blank=True)
    paid_at = models.DateTimeField( null=True,blank=True)
    refund_payment_method = models.CharField(max_length=20,choices=Order_db.PAYMENT_METHOD_CHOICES,blank=True)
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

     # Additional Charges
    addon_amount = models.DecimalField(max_digits=10,decimal_places=2,default=0.00)
    addon_reason = models.TextField(blank=True)
    discount_amount = models.DecimalField(max_digits=10,decimal_places=2,default=0.00)
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Service Booking"
        verbose_name_plural = "Service Bookings"

    def __str__(self):
        return f"{self.booking_id} - {self.service_name}"

    def save(self, *args, **kwargs):
        is_new = not self.pk

        if is_new:
            last_booking = ServiceBooking_db.objects.order_by('-id').first()
            next_id = (last_booking.pk + 1) if last_booking else 1

            self.booking_id = f"BK-{next_id:06d}"

        # Automatically identify Admin / Vendor service
        if self.service:
            self.booking_source = (
                'admin' if self.service.added_by_admin else 'vendor'
            )

            if not self.service.added_by_admin:
                self.vendor = self.service.vendor
            else:
                self.vendor = None

        super().save(*args, **kwargs)

    def calculate_commission(self):

        # Admin-created service: No vendor commission
        if (
            self.booking_source != 'vendor'
            or not self.vendor
            or not self.vendor.plan
        ):
            self.commission_rate = Decimal('0.00')
            self.admin_commission = Decimal('0.00')
            self.vendor_amount = Decimal('0.00')

        else:
            rate = Decimal(str(self.vendor.plan.commission_rate))

            self.commission_rate = rate

            self.admin_commission = (
                self.total_amount * rate / Decimal('100')
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

            self.vendor_amount = (
                self.total_amount - self.admin_commission
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

        self.save(update_fields=[
            'commission_rate',
            'admin_commission',
            'vendor_amount'
        ])

    def is_admin_booking(self):
        return self.booking_source == 'admin'

    def is_vendor_booking(self):
        return self.booking_source == 'vendor'
    
class ServiceBookingStatusHistory_db(models.Model):

    booking = models.ForeignKey(ServiceBooking_db,on_delete=models.CASCADE,related_name='status_history')
    old_status = models.CharField(max_length=20,blank=True)
    new_status = models.CharField( max_length=20)
    changed_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, blank=True,related_name='service_booking_status_changes')
    note = models.TextField(blank=True)
    changed_at = models.DateTimeField( auto_now_add=True)

    class Meta:
        ordering = ['-changed_at']
        verbose_name = "Service Booking Status History"
        verbose_name_plural = "Service Booking Status Histories"

    def __str__(self):
        return (
            f"{self.booking.booking_id}: "
            f"{self.old_status} → {self.new_status}"
        )

class ServiceBookingProgress_db(models.Model):

    booking = models.ForeignKey(ServiceBooking_db,on_delete=models.CASCADE,related_name='progress_updates')
    booking_status = models.CharField(max_length=20,choices=ServiceBooking_db.BOOKING_STATUS_CHOICES)
    image = WebPImageField(
        upload_to='booking_progress/',
        blank=True,
        null=True
    )
    description = models.TextField( blank=True)
    created_at = models.DateTimeField( auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Service Booking Progress"
        verbose_name_plural = "Service Booking Progress"

    def __str__(self):
        return f"{self.booking.booking_id} - {self.booking_status}"

class ServiceBookingProgressImage_db(models.Model):

    progress = models.ForeignKey(ServiceBookingProgress_db,on_delete=models.CASCADE,related_name='images')
    image = WebPImageField(upload_to='booking_progress/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Progress Image - {self.progress.booking.booking_id}"

# ----wallet--------
class VendorWallet(models.Model):
    vendor          = models.OneToOneField(Vendor_db, on_delete=models.CASCADE, related_name='wallet')
    total_earned    = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total_withdrawn = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    pending_payout  = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    available_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)
    booking = models.ForeignKey(
        ServiceBooking_db,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wallet_transactions'
    )
    class Meta:
        verbose_name = "Vendor Wallet"
        verbose_name_plural = "Vendor Wallets"

    def __str__(self):
        return f"{self.vendor.name} — ₹{self.available_balance}"
    def recalculate(self):
        commission_rate = self.vendor.plan.commission_rate if self.vendor.plan else Decimal('0')
        delivered_orders = Order_db.objects.filter(
            vendor=self.vendor,
            payment_status='paid',
            order_status='delivered',
        )

        gross_total       = delivered_orders.aggregate(s=DSum('total_amount'))['s'] or Decimal('0')
        platform_fee      = (gross_total * commission_rate / Decimal('100'))
        self.total_earned = gross_total - platform_fee

        self.total_withdrawn = self.payouts.aggregate(
            s=DSum('amount')
        )['s'] or Decimal('0')

        self.pending_payout    = Decimal('0')  # no pending anymore
        self.available_balance = self.total_earned - self.total_withdrawn
        self.save()

class WalletTransaction(models.Model):
    TYPE_CHOICES = (
        ('credit', 'Credit'),
        ('debit',  'Debit'),
    )
    SOURCE_CHOICES = (
        ('order',    'Order Payment'),
        ('payout',   'Payout'),
        ('refund',   'Refund'),
        ('platform', 'Platform Fee'),
        ('manual',   'Manual Adjustment'),
    )

    wallet      = models.ForeignKey(VendorWallet, on_delete=models.CASCADE, related_name='transactions')
    order       = models.ForeignKey(Order_db, on_delete=models.SET_NULL, null=True, blank=True, related_name='wallet_transactions')
    txn_type    = models.CharField(max_length=10, choices=TYPE_CHOICES)
    source      = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    amount      = models.DecimalField(max_digits=12, decimal_places=2)
    platform_fee= models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    net_amount  = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=300, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Wallet Transaction"

    def __str__(self):
        return f"{self.wallet.vendor.name} — {self.txn_type} ₹{self.net_amount}"

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

def validate_payout_attachment_size(file):
    if file.size > 5 * 1024 * 1024:
        raise ValidationError('Maximum file size is 5 MB.')

class PayoutHistory(models.Model):
    METHOD_CHOICES = (
        ('bank_transfer', 'Bank Transfer'),
        ('upi', 'UPI'),
        ('neft', 'NEFT'),
        ('rtgs', 'RTGS'),
        ('imps', 'IMPS'),
        ('cash', 'Cash'),
    )

    wallet = models.ForeignKey(VendorWallet, on_delete=models.CASCADE, related_name='payouts')
    reference = models.CharField(max_length=20, unique=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='bank_transfer')
    transaction_ref = models.CharField(max_length=100, blank=True)
    note = models.TextField(blank=True)
    attachment = models.FileField(
        upload_to='vendor_payouts/', blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp', 'pdf']),
            validate_payout_attachment_size
        ]
    )
    paid_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='vendor_payouts')
    settlement_year = models.PositiveIntegerField(null=True, blank=True)
    settlement_month = models.PositiveSmallIntegerField(null=True, blank=True)
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-paid_at']
        verbose_name = "Payout History"

    def __str__(self):
        return f"{self.reference} — {self.wallet.vendor.name} ₹{self.amount}"

    def save(self, *args, **kwargs):
        if not self.reference:
            last = PayoutHistory.objects.order_by('-id').first()
            self.reference = f"PAY{last.id + 1 if last else 1001}"
        super().save(*args, **kwargs)
 
# --------banner----------

class Banner_db(models.Model):

    BANNER_TYPE_CHOICES = (
        ('normal', 'Normal'),
        ('priority', 'Priority'),
    )
    OFFER_TYPE_CHOICES = (
        ('percentage', 'Percentage (%)'),
        ('flat', 'Flat Amount (₹)'),
    )
    POSITION_CHOICES = (
        (1, '1st Position'),
        (2, '2nd Position'),
        (3, '3rd Position'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    PRIORITY_CHOICES = (
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('not_required', 'Not Required'),
        ('pending', 'Payment Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )
    vendor = models.ForeignKey(
        'Vendor_db',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='banners'
    )
    image = WebPImageField(upload_to='vendor_banners/')
    title = models.CharField(max_length=200)
    description = models.TextField()
    offer_type = models.CharField(max_length=15,choices=OFFER_TYPE_CHOICES)
    offer_amount = models.DecimalField( max_digits=10,decimal_places=2)
    banner_type = models.CharField(max_length=10,choices=BANNER_TYPE_CHOICES,default='normal')
    order_id = models.PositiveIntegerField(null=True,blank=True)
    priority = models.CharField(max_length=10,choices=PRIORITY_CHOICES,default='medium')
    products = models.ManyToManyField('Product',blank=True,related_name='banners')
    services = models.ManyToManyField('Service_db', blank=True, related_name='banners')
    selected_packages = models.ManyToManyField('ServicePackage', blank=True, related_name='banners')
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES,default='pending')
    payment_status = models.CharField( max_length=15,choices=PAYMENT_STATUS_CHOICES, default='not_required')
    admin_payment_amount = models.DecimalField(max_digits=10,decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Banner'
        verbose_name_plural = 'Banners'

    def clean(self):

        # Date Validation
        if self.start_date and self.end_date:
            if self.end_date <= self.start_date:
                raise ValidationError(
                    "End date must be after start date."
                )
        # Offer Amount Validation
        if self.offer_amount is not None:

            if self.offer_amount <= 0:
                raise ValidationError(
                    "Offer amount must be greater than zero."
                )

            if self.offer_type == 'percentage' and self.offer_amount > 100:
                raise ValidationError(
                    "Percentage offer cannot exceed 100%."
                )
        # Banner Type Validation
        if self.banner_type == 'normal':

            if self.order_id is not None:
                raise ValidationError(
                    "Normal banners cannot request an order ID."
                )
        elif self.banner_type == 'priority':

            if not self.order_id:
                raise ValidationError(
                    "Please enter your requested order ID."
                )
            if not self.priority:
                raise ValidationError(
                    "Please select a priority level."
                )
    @property
    def display_status(self):

        from django.utils import timezone
        today = timezone.localdate()

        # Expiry check first
        if self.end_date < today:
            return 'Expired'

        if self.status == 'pending':
            return 'Pending Approval'

        if self.status == 'rejected':
            return 'Rejected'

        if self.status != 'approved':
            return 'Not Active'

        if self.start_date > today:
            return 'Scheduled'

        if self.banner_type == 'priority' and self.payment_status != 'paid':
            return 'Payment Pending'

        return 'Active'

    def __str__(self):
        owner = self.vendor if self.vendor else "Admin"
        return f"{self.title} - {owner}"
    def save(self, *args, **kwargs):
        from django.utils import timezone

        old_status = None

        if self.pk:
            old_status = Banner_db.objects.filter(
                pk=self.pk
            ).values_list('status', flat=True).first()

        if self.status == 'approved' and old_status != 'approved':
            self.approved_at = timezone.now()

        super().save(*args, **kwargs)

class Notification_db(models.Model):
    CATEGORY_CHOICES = (
        ('registration', 'Registration'),
        ('product', 'Product'),
        ('service', 'Service'),
        ('order', 'Order'),
        ('booking', 'Booking'),
        ('payment', 'Payment'),
        ('refund', 'Refund'),
        ('approval', 'Approval'),
        ('review', 'Review'),
        ('announcement', 'Announcement'),
    )

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='admin_notifications', null=True, blank=True)
    recipient_vendor = models.ForeignKey(Vendor_db, on_delete=models.CASCADE, related_name='vendor_notifications', null=True, blank=True)
    recipient_customer = models.ForeignKey(Customer_db, on_delete=models.CASCADE, related_name='customer_notifications', null=True, blank=True)
    title = models.CharField(max_length=255)
    message = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    target_url = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"

    def __str__(self):
        return self.title