from django.shortcuts import render,get_object_or_404, redirect
from django.http import HttpResponse ,JsonResponse
from app.models import *
from django.db.models import Count, Q, Sum, Avg,Prefetch
from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from django.shortcuts import render
from django.urls import reverse
import re, random
import secrets
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.utils.http import url_has_allowed_host_and_scheme
from functools import wraps
from urllib.parse import urlencode
from django.views.decorators.http import require_POST
from django.contrib.auth.hashers import check_password
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_date, parse_time
from datetime import datetime, timedelta
from itertools import groupby


def customer_login_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        customer_id = request.session.get('customer_id')

        if not customer_id:
            login_url = reverse('login')

            query_string = urlencode({
                'next': request.get_full_path()
            })

            return redirect(f'{login_url}?{query_string}')

        customer = Customer_db.objects.filter(
            id=customer_id,
            is_active=True
        ).first()

        if not customer:
            request.session.pop('customer_id', None)
            request.session.pop('customer_name', None)
            request.session.pop('customer_email', None)

            login_url = reverse('login')

            query_string = urlencode({
                'next': request.get_full_path()
            })

            return redirect(f'{login_url}?{query_string}')

        return view_func(request, *args, **kwargs)

    return wrapper

def save_customer_cart(request, customer_id):

    if not customer_id:
        return

    customer_carts = request.session.get('customer_carts', {})

    current_cart = request.session.get(
        'cart',
        {'products': {}}
    )

    customer_carts[str(customer_id)] = current_cart

    request.session['customer_carts'] = customer_carts
    request.session.modified = True

# CUSTOMER SESSION MANAGEMENT
def set_customer_session(request, customer):

    previous_customer_id = request.session.get('customer_id')

    # SAVE PREVIOUS CUSTOMER CART
    if previous_customer_id and previous_customer_id != customer.id:
        save_customer_cart(request, previous_customer_id)

    # GET ALL CUSTOMER CARTS
    customer_carts = request.session.get('customer_carts', {})

    # LOAD LOGGED-IN CUSTOMER CART
    customer_cart = customer_carts.get(
        str(customer.id),
        {'products': {}}
    )

    request.session.cycle_key()

    # SET CUSTOMER CART
    request.session['cart'] = customer_cart

    # CUSTOMER LOGIN SESSION
    request.session['customer_id'] = customer.id
    request.session['customer_name'] = customer.full_name
    request.session['customer_email'] = customer.email

    # WISHLIST OWNER
    request.session['wishlist_customer_id'] = customer.id

    request.session.modified = True

def index(request):

    # PRODUCT CATEGORIES
    product_categories = list(
        Category_db.objects.filter(
            is_active=True,
            image__isnull=False
        ).exclude(
            image=''
        ).order_by('?')[:10]
    )

    # SERVICE CATEGORIES
    service_categories = list(
        ServiceCategory_db.objects.filter(
            is_active=True,
            icon__isnull=False
        ).exclude(
            icon=''
        ).order_by('?')[:10]
    )

    # IDENTIFY CATEGORY TYPE
    for category in product_categories:
        category.category_type = 'product'

    for category in service_categories:
        category.category_type = 'service'

    # COMBINE BOTH CATEGORIES
    categories = product_categories + service_categories
    # MIX PRODUCT AND SERVICE CATEGORIES
    random.shuffle(categories)
    # LATEST PRODUCTS
    latest_products = Product.objects.filter(
        status='active',
        stock__gt=0,
        product_type='physical'
    ).select_related(
        'category', 'subcategory', 'unit', 'vendor'
    ).order_by('?')[:15]

    # SERVICES
    services = list(
        Service_db.objects.filter(
            status='active'
        ).select_related(
            'service_category', 'vendor'
        ).prefetch_related(
            'standalone_discounts'
        ).order_by('?')[:6]
    )

    # WEEKLY BEST SELLING PRODUCTS

    today = timezone.localdate()

    # Current week's Monday
    week_start = today - timedelta(days=today.weekday())

    valid_order_statuses = [
        'pending',
        'confirmed',
        'processing',
        'shipped',
        'delivered',
    ]

    valid_payment_statuses = [
        'unpaid',
        'paid',
        'partial',
    ]

    popular_product_categories = Category_db.objects.filter(
        is_active=True
    ).annotate(
        total_orders=Sum(
            'products__order_items__quantity',
            filter=Q(
                products__order_items__order__created_at__date__gte=week_start,
                products__order_items__order__created_at__date__lte=today,
                products__order_items__order__order_status__in=valid_order_statuses,
                products__order_items__order__payment_status__in=valid_payment_statuses,
            )
        )
    ).order_by(
        '-total_orders', 'name'
    )[:4]
    # ).filter(
    #     total_orders__gt=0
    # ).order_by(
    #     '-total_orders'
    # )[:4]

    # Each category-um athinte best-selling products
    for category in popular_product_categories:

        category.weekly_products = Product.objects.filter(
            category=category,
            status='active',
            stock__gt=0,
            product_type='physical'
        ).annotate(
            weekly_sold=Sum('order_items__quantity')
        ).filter(
            weekly_sold__gt=0
        ).select_related(
            'category', 'subcategory', 'unit', 'vendor'
        ).order_by(
            '-weekly_sold'
        )[:6]
    trending_products = Product.objects.filter(
        status='active',
        stock__gt=0,
        product_type='physical'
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
        'category', 'subcategory', 'unit', 'vendor'
    ).order_by(
        '-total_sold'
    )[:8]
    today = timezone.localdate()

    top_banners = Banner_db.objects.filter(
        status='approved',
        order_id__in=[1, 2],
        start_date__lte=today,
        end_date__gte=today,
        services__isnull=False
    ).distinct().order_by('order_id')[:2]
    # HOME PAGE MAIN SLIDER BANNERS

    today = timezone.localdate()

    home_priority_banners = []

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
            home_priority_banners.append(banner)
    # NORMAL BANNERS
    home_normal_banners = Banner_db.objects.filter(
        status='approved',
        banner_type='normal',
        start_date__lte=today,
        end_date__gte=today
    ).order_by('-created_at')
    # COMBINE PRIORITY + NORMAL
    home_banners = home_priority_banners + list(home_normal_banners)
    # ACTIVE DISCOUNTS
    today = timezone.localdate()
    today_name = today.strftime('%A')
    # COMMON DISCOUNT FILTER
    valid_discounts = Discount.objects.filter(
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    ).filter(
        Q(valid_days='') | Q(valid_days__icontains=today_name)
    ).prefetch_related(
        'products',
        'services'
    ).order_by('?')
    # PRODUCT DISCOUNTS - MAXIMUM 3
    product_discounts = list(
        valid_discounts.filter(
            products__isnull=False
        ).distinct()[:3]
    )
    # SERVICE DISCOUNTS - MINIMUM 1 (IF AVAILABLE)
    service_discounts = list(
        valid_discounts.filter(
            services__isnull=False
        ).distinct()
    )
    # COMBINE DISCOUNTS
    discounts = product_discounts + service_discounts[:4 - len(product_discounts)]
    # If service discounts are unavailable, fill remaining slots with product discounts
    if len(discounts) < 4:
        extra_products = valid_discounts.filter(
            products__isnull=False
        ).exclude(
            id__in=[discount.id for discount in discounts]
        ).distinct()
        discounts += list(extra_products[:4 - len(discounts)])
    context = {
        'categories': categories,
        'latest_products': latest_products,
        'services': services,
        'popular_product_categories': popular_product_categories,
        'trending_products':trending_products,
        'top_banners':top_banners,
        'home_banners':home_banners,
        'discounts':discounts,
    }
    return render(request, 'index.html', context)

def register(request):

    next_url = request.POST.get('next') or request.GET.get('next')

    if request.method == 'POST':

        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        errors = []

        # 1. REQUIRED FIELD VALIDATION
        if not all([
            first_name,
            last_name,
            email,
            phone,
            password,
            confirm_password
        ]):
            errors.append('Please fill all required fields.')

        # 2. NAME VALIDATION
        full_name = f"{first_name} {last_name}".strip()

        if len(full_name) > 200:
            errors.append('Full name must not exceed 200 characters.')

        # 3. EMAIL FORMAT VALIDATION
        if email:
            try:
                validate_email(email)
            except ValidationError:
                errors.append('Please enter a valid email address.')

        # 4. DUPLICATE EMAIL VALIDATION
        if email and Customer_db.objects.filter(
            email__iexact=email
        ).exists():

            errors.append('Email already registered.')

        # 5. PHONE FORMAT VALIDATION
        if phone:

            if (
                not re.fullmatch(r'\+?[0-9]{10,15}', phone)
                or len(phone) > 15
            ):
                errors.append(
                    'Please enter a valid phone number.'
                )

        # 6. DUPLICATE PHONE VALIDATION
        if phone and Customer_db.objects.filter(
            phone=phone
        ).exists():

            errors.append('Phone number already registered.')

        # 7. PASSWORD MATCH VALIDATION
        if password != confirm_password:
            errors.append('Passwords do not match.')

        # 8. PASSWORD LENGTH VALIDATION
        if password and len(password) < 8:
            errors.append(
                'Password must contain at least 8 characters.'
            )

        # 9. UPPERCASE VALIDATION
        if password and not re.search(r'[A-Z]', password):
            errors.append(
                'Password must contain at least one uppercase letter.'
            )

        # 10. LOWERCASE VALIDATION
        if password and not re.search(r'[a-z]', password):
            errors.append(
                'Password must contain at least one lowercase letter.'
            )

        # 11. NUMBER VALIDATION
        if password and not re.search(r'[0-9]', password):
            errors.append(
                'Password must contain at least one number.'
            )

        # 12. SPECIAL CHARACTER VALIDATION
        if password and not re.search(r'[^A-Za-z0-9\s]', password):
            errors.append(
                'Password must contain at least one special character.'
            )

        # DISPLAY ERRORS
        if errors:

            for error in errors:
                messages.error(request, error)

        else:

            # 13. AUTO GENERATE USERNAME
            base_username = re.sub(
                r'[^a-zA-Z0-9]',
                '',
                email.split('@')[0]
            ).lower()[:80] or 'customer'

            username = base_username

            while Customer_db.objects.filter(
                username=username
            ).exists():

                username = (
                    f"{base_username}_{secrets.token_hex(3)}"
                )

            # 14. CREATE CUSTOMER
            customer = Customer_db.objects.create(
                full_name=full_name,
                email=email,
                phone=phone,
                username=username,
                password=make_password(password)
            )

            # CREATE CUSTOMER SESSION
            set_customer_session(request, customer)

            messages.success(
                request,
                'Registration successful! Welcome.'
            )

            # 16. RETURN TO PREVIOUS PAGE
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)

            return redirect('index')

    return render(request, 'register.html', {
        'next_url': next_url
    })

def login(request):

    next_url = request.POST.get('next') or request.GET.get('next')

    if request.method == 'POST':

        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        is_ajax = (
            request.headers.get('x-requested-with') == 'XMLHttpRequest'
        )

        if not email or not password:

            error_message = 'Please enter email and password.'

            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'message': error_message
                }, status=400)

            messages.error(request, error_message)

        else:

            customer = Customer_db.objects.filter(
                email__iexact=email,
                is_active=True
            ).first()

            if customer and check_password(password, customer.password):

                set_customer_session(request, customer)

                if is_ajax:
                    return JsonResponse({
                        'success': True,
                        'message': f'Welcome back, {customer.full_name}!'
                    })

                messages.success(
                    request,
                    f'Welcome back, {customer.full_name}!'
                )

                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure()
                ):
                    return redirect(next_url)

                return redirect('index')

            else:

                error_message = 'Invalid email or password.'

                if is_ajax:
                    return JsonResponse({
                        'success': False,
                        'message': error_message
                    }, status=401)

                messages.error(request, error_message)

    context = {
        'next_url': next_url
    }

    return render(request, 'login.html', context)


@require_POST
def customer_logout(request):

    customer_id = request.session.get('customer_id')

    # SAVE CUSTOMER CART BEFORE LOGOUT
    if customer_id:
        save_customer_cart(request, customer_id)

    # CLEAR CUSTOMER LOGIN SESSION
    request.session.pop('customer_id', None)
    request.session.pop('customer_name', None)
    request.session.pop('customer_email', None)

    # CLEAR ACTIVE CART ONLY
    request.session.pop('cart', None)

    # CLEAR CUSTOMER WISHLIST
    request.session.pop('wishlist_products', None)
    request.session.pop('wishlist_services', None)
    request.session.pop('wishlist_customer_id', None)

    request.session.cycle_key()

    messages.success(
        request,
        'Logged out successfully.'
    )

    return redirect('index')

@customer_login_required
def cart(request):

    # GET CART DATA FROM SESSION
    cart_data = request.session.get('cart', {})
    product_cart = cart_data.get('products', {})

    cart_products = []

    cart_total = Decimal('0.00')
    original_cart_total = Decimal('0.00')
    total_discount = Decimal('0.00')

    for product_id, quantity in product_cart.items():

        try:
            product = Product.objects.get(
                id=product_id,
                status='active'
            )

            quantity = int(quantity)

            if quantity < 1:
                continue

            # ORIGINAL PRICE
            original_subtotal = product.price * quantity

            # GET LATEST VALID DISCOUNT
            discount = get_product_discount(product)

            discount_amount = Decimal('0.00')

            if discount:
                price_data = discount.calculate_discount(product.price)
                discount_amount = price_data['discount_amount'] * quantity
            unit_discount = Decimal('0.00')
            final_unit_price = product.price

            if discount:
                price_data = discount.calculate_discount(product.price)
                unit_discount = price_data['discount_amount']
                discount_amount = unit_discount * quantity
                final_unit_price = price_data['final_price']
            # FINAL SUBTOTAL
            subtotal = original_subtotal - discount_amount

            original_cart_total += original_subtotal
            total_discount += discount_amount
            cart_total += subtotal

            cart_products.append({
                'product': product,
                'quantity': quantity,
                'original_subtotal': original_subtotal,
                'discount_amount': discount_amount,
                'subtotal': subtotal,
                'discount': discount,
                'discount_applied': bool(discount),
                'unit_discount': unit_discount,
                'final_unit_price': final_unit_price,
            })

        except (Product.DoesNotExist, ValueError, TypeError):
            continue

    context = {
        'cart_products': cart_products,
        'cart_total': cart_total,
        'original_cart_total': original_cart_total,
        'total_discount': total_discount,
    }

    return render(request, 'cart.html', context)


def add_to_cart(request):
    if not request.session.get('customer_id'):

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'login_required': True,
                'message': 'Please login to continue.'
            }, status=401)

        return redirect('login')

    product_id = request.POST.get('product_id')
    action = request.POST.get('action', 'add')

    # GET CART SESSION
    cart_data = request.session.get('cart', {})
    product_cart = cart_data.get('products', {})

    # PRODUCT PRICE WITH LATEST DISCOUNT
    def get_product_price(product, quantity):

        discount = get_product_discount(product)

        original_subtotal = product.price * quantity
        discount_amount = 0
        final_subtotal = original_subtotal

        if discount:
            price_data = discount.calculate_discount(product.price)

            discount_amount = price_data['discount_amount'] * quantity
            final_subtotal = original_subtotal - discount_amount

        return {
            'original_subtotal': float(original_subtotal),
            'discount_amount': float(discount_amount),
            'subtotal': float(final_subtotal),
            'discount_applied': bool(discount),
            'discount_name': discount.name if discount else '',
        }

    # HEADER CART SUMMARY
    def get_cart_summary():

        cart_items = []
        cart_total = 0
        original_cart_total = 0
        total_discount = 0

        for pid, qty in product_cart.items():

            try:
                cart_product = Product.objects.get(
                    id=pid,
                    status='active'
                )

                qty = int(qty)

                if qty < 1:
                    continue

                price_data = get_product_price(cart_product, qty)

                cart_total += price_data['subtotal']
                original_cart_total += price_data['original_subtotal']
                total_discount += price_data['discount_amount']

                cart_items.append({
                    'id': cart_product.id,
                    'name': cart_product.name,
                    'slug': cart_product.slug,
                    'image': (
                        cart_product.cover_image.url
                        if cart_product.cover_image else ''
                    ),
                    'quantity': qty,
                    **price_data,
                })

            except (Product.DoesNotExist, ValueError, TypeError):
                continue

        return {
            'cart_items': cart_items,
            'cart_total': float(cart_total),
            'original_cart_total': float(original_cart_total),
            'total_discount': float(total_discount),
        }

    # VALIDATE PRODUCT ID
    try:
        product_id = str(int(product_id))
    except (ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid product.'
        }, status=400)

    # GET PRODUCT
    try:
        product = Product.objects.get(
            id=product_id,
            status='active'
        )
    except Product.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Product not available.'
        }, status=404)

    # REMOVE PRODUCT
    if action == 'remove':

        if product_id not in product_cart:
            return JsonResponse({
                'success': False,
                'message': 'Product not found in cart.'
            }, status=404)

        del product_cart[product_id]

        cart_data['products'] = product_cart
        request.session['cart'] = cart_data
        request.session.modified = True

        cart_count = sum(int(qty) for qty in product_cart.values())

        return JsonResponse({
            'success': True,
            'message': 'Product removed from cart successfully.',
            'cart_count': cart_count,
            **get_cart_summary(),
        })

    # UPDATE PRODUCT QUANTITY
    elif action == 'update':

        try:
            quantity = int(request.POST.get('quantity', 1))
        except (ValueError, TypeError):
            return JsonResponse({
                'success': False,
                'message': 'Invalid quantity.'
            }, status=400)

        if quantity < 1:
            return JsonResponse({
                'success': False,
                'message': 'Quantity must be at least 1.'
            }, status=400)

        if quantity > product.stock:
            return JsonResponse({
                'success': False,
                'message': f'Only {product.stock} items are available in stock.'
            }, status=400)

        product_cart[product_id] = quantity

        cart_data['products'] = product_cart
        request.session['cart'] = cart_data
        request.session.modified = True

        cart_count = sum(int(qty) for qty in product_cart.values())

        price_data = get_product_price(product, quantity)

        return JsonResponse({
            'success': True,
            'message': 'Cart quantity updated successfully.',
            'cart_count': cart_count,
            'quantity': quantity,
            **price_data,
            **get_cart_summary(),
        })

    # ADD PRODUCT
    elif action == 'add':

        try:
            requested_quantity = int(request.POST.get('quantity', 1))
        except (ValueError, TypeError):
            return JsonResponse({
                'success': False,
                'message': 'Invalid quantity.'
            }, status=400)

        if requested_quantity < 1:
            return JsonResponse({
                'success': False,
                'message': 'Quantity must be at least 1.'
            }, status=400)

        current_quantity = int(product_cart.get(product_id, 0))
        new_quantity = current_quantity + requested_quantity

        if new_quantity > product.stock:
            return JsonResponse({
                'success': False,
                'message': f'Only {product.stock} items are available in stock.'
            }, status=400)

        product_cart[product_id] = new_quantity

        cart_data['products'] = product_cart
        request.session['cart'] = cart_data
        request.session.modified = True

        cart_count = sum(int(qty) for qty in product_cart.values())

        price_data = get_product_price(product, new_quantity)

        return JsonResponse({
            'success': True,
            'message': 'Product added to cart successfully.',
            'cart_count': cart_count,
            'product_id': product.id,
            'quantity': new_quantity,
            **price_data,
            **get_cart_summary(),
        })

    return JsonResponse({
        'success': False,
        'message': 'Invalid cart action.'
    }, status=400)


@customer_login_required
def checkout(request):

    # GET LOGGED-IN CUSTOMER
    customer = Customer_db.objects.get(
        id=request.session.get('customer_id')
    )

    # SPLIT CUSTOMER NAME
    name_parts = customer.full_name.strip().split(maxsplit=1)

    first_name = name_parts[0] if name_parts else ''
    last_name = name_parts[1] if len(name_parts) > 1 else ''

    # GET CART DATA FROM SESSION
    cart_data = request.session.get('cart', {})
    product_cart = cart_data.get('products', {})

    cart_products = []

    cart_total = Decimal('0.00')
    original_cart_total = Decimal('0.00')
    total_discount = Decimal('0.00')

    for product_id, quantity in product_cart.items():

        try:
            product = Product.objects.get(
                id=product_id,
                status='active'
            )

            quantity = int(quantity)

            if quantity < 1:
                continue

            # ORIGINAL PRICE
            original_subtotal = product.price * quantity

            # GET LATEST VALID DISCOUNT
            discount = get_product_discount(product)

            discount_amount = Decimal('0.00')

            if discount:
                price_data = discount.calculate_discount(product.price)

                discount_amount = (
                    price_data['discount_amount'] * quantity
                )

            # FINAL PRICE AFTER DISCOUNT
            subtotal = original_subtotal - discount_amount

            original_cart_total += original_subtotal
            total_discount += discount_amount
            cart_total += subtotal

            cart_products.append({
                'product': product,
                'quantity': quantity,

                # PRICE DETAILS
                'original_subtotal': original_subtotal,
                'discount_amount': discount_amount,
                'subtotal': subtotal,

                # DISCOUNT DETAILS
                'discount': discount,
                'discount_applied': bool(discount),
            })

        except (Product.DoesNotExist, ValueError, TypeError):
            continue

    # EMPTY CART CHECK
    if not cart_products:
        return redirect('cart')

    # GET CUSTOMER SAVED ADDRESSES
    saved_addresses = CustomerAddress_db.objects.filter(
        customer=customer
    ).order_by('-is_default', '-created_at')

    # SHIPPING
    shipping_charge = Decimal('0.00')

    # GRAND TOTAL
    grand_total = cart_total + shipping_charge

    context = {
        'cart_products': cart_products,

        # TOTAL DETAILS
        'cart_total': cart_total,
        'original_cart_total': original_cart_total,
        'total_discount': total_discount,

        'shipping_charge': shipping_charge,
        'grand_total': grand_total,

        # CUSTOMER DETAILS
        'customer': customer,
        'first_name': first_name,
        'last_name': last_name,
        'saved_addresses': saved_addresses,
    }

    return render(request, 'checkout.html', context)


@customer_login_required
def place_order(request):

    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method.'
        }, status=405)

    customer = Customer_db.objects.get(
        id=request.session.get('customer_id')
    )

    # GET BILLING DETAILS
    email = request.POST.get('email', '').strip()
    first_name = request.POST.get('first_name', '').strip()
    last_name = request.POST.get('last_name', '').strip()

    shipping_name = f"{first_name} {last_name}".strip()

    phone = request.POST.get('phone', '').strip()
    address = request.POST.get('address', '').strip()
    landmark = request.POST.get('landmark', '').strip()
    city = request.POST.get('city', '').strip()
    state = request.POST.get('state', '').strip()
    pincode = request.POST.get('pincode', '').strip()
    order_notes = request.POST.get('order_notes', '').strip()

    payment_method = request.POST.get('payment_method', 'cod')

    # VALIDATE BILLING DETAILS
    if not all([
        email, first_name, phone,
        address, city, state, pincode
    ]):
        return JsonResponse({
            'success': False,
            'message': 'Please fill all required billing details.'
        }, status=400)

    # TERMS AND CONDITIONS
    if not request.POST.get('terms'):
        return JsonResponse({
            'success': False,
            'message': 'Please accept terms and conditions.'
        }, status=400)

    # PAYMENT METHOD VALIDATION
    if payment_method != 'cod':
        return JsonResponse({
            'success': False,
            'message': 'Invalid payment method.'
        }, status=400)

    # GET SESSION CART
    cart_data = request.session.get('cart', {})
    product_cart = cart_data.get('products', {})

    if not product_cart:
        return JsonResponse({
            'success': False,
            'message': 'Your cart is empty.'
        }, status=400)

    try:
        with transaction.atomic():

            verified_products = []

            # =================================
            # VERIFY PRODUCTS AND STOCK
            # =================================

            for product_id, quantity in product_cart.items():

                try:
                    quantity = int(quantity)

                    if quantity < 1:
                        raise ValueError()

                    product = Product.objects.select_for_update().select_related(
                        'vendor'
                    ).get(
                        id=product_id,
                        status='active'
                    )

                except (Product.DoesNotExist, ValueError, TypeError):
                    raise ValueError(
                        'One or more products are unavailable.'
                    )

                if product.stock < quantity:
                    raise ValueError(
                        f'Insufficient stock for {product.name}.'
                    )

                if not product.added_by_admin and not product.vendor:
                    raise ValueError(
                        f'Vendor information missing for {product.name}.'
                    )

                # =================================
                # GET LATEST VALID DISCOUNT
                # =================================

                discount = get_product_discount(product)

                unit_discount = Decimal('0.00')

                if discount:
                    price_data = discount.calculate_discount(product.price)

                    unit_discount = price_data['discount_amount'].quantize(
                        Decimal('0.01')
                    )

                # TOTAL ITEM DISCOUNT
                total_item_discount = unit_discount * quantity

                # ORIGINAL AND FINAL ITEM TOTAL
                original_subtotal = product.price * quantity

                final_subtotal = (
                    original_subtotal - total_item_discount
                )

                verified_products.append({
                    'product': product,
                    'quantity': quantity,
                    'discount': discount,
                    'unit_discount': unit_discount,
                    'discount_amount': total_item_discount,
                    'original_subtotal': original_subtotal,
                    'final_subtotal': final_subtotal,
                })

            # =================================
            # GROUP PRODUCTS BY ADMIN / VENDOR
            # =================================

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

            # =================================
            # COMMON CHECKOUT REFERENCE
            # =================================

            checkout_group_id = (
                f"CHK-{uuid.uuid4().hex.upper()}"
            )

            # =================================
            # SAVE CHECKOUT ADDRESS
            # =================================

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

            # =================================
            # CREATE SEPARATE ORDERS
            # =================================

            created_orders = []

            for group in order_groups.values():

                original_total = group['subtotal']
                group_discount = group['discount_amount']

                shipping_charge = Decimal('0.00')

                final_total = (
                    original_total - group_discount + shipping_charge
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

                # =================================
                # CREATE ORDER ITEMS
                # =================================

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
                            if product.cover_image else ''
                        ),

                        # ORIGINAL UNIT PRICE
                        unit_price=product.price,
                        quantity=quantity,

                        # TOTAL DISCOUNT FOR THIS ITEM
                        discount_amount=item['discount_amount'],

                        tax_amount=Decimal('0.00'),
                    )

                    # REDUCE STOCK ONCE
                    product.stock -= quantity
                    product.save(update_fields=['stock'])

                # =================================
                # CALCULATE ORDER TYPE AND COMMISSION
                # =================================

                order.calculate_order_type()
                order.calculate_commission()

                created_orders.append({
                    'order_id': order.id,
                    'order_number': order.order_number,
                    'order_type': order.order_type,
                    'total_amount': str(order.total_amount),
                })

            # =================================
            # CLEAR CART AFTER SUCCESS
            # =================================

            request.session['cart'] = {}
            request.session.modified = True

            return JsonResponse({
                'success': True,
                'message': 'Your order has been placed successfully!',
                'checkout_group_id': checkout_group_id,
                'orders': created_orders,

                # Temporary compatibility with existing JS
                'order_id': created_orders[0]['order_id'],
                'order_number': created_orders[0]['order_number'],
            })

    except ValueError as e:

        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)

    except Product.DoesNotExist:

        return JsonResponse({
            'success': False,
            'message': 'One or more products are no longer available.'
        }, status=400)


@customer_login_required
def save_customer_address(request):

    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method.'
        }, status=405)

    customer = Customer_db.objects.get(
        id=request.session.get('customer_id')
    )

    # GET FORM DATA
    address_id = request.POST.get('address_id', '').strip()

    full_name = request.POST.get('full_name', '').strip()
    phone = request.POST.get('phone', '').strip()
    address = request.POST.get('address', '').strip()
    landmark = request.POST.get('landmark', '').strip()
    city = request.POST.get('city', '').strip()
    state = request.POST.get('state', '').strip()
    pincode = request.POST.get('pincode', '').strip()
    address_type = request.POST.get('address_type', 'home').strip()

    # VALIDATE REQUIRED FIELDS
    if not all([
        full_name,
        phone,
        address,
        city,
        state,
        pincode
    ]):
        return JsonResponse({
            'success': False,
            'message': 'Please fill all required fields.'
        }, status=400)

    # VALIDATE ADDRESS TYPE
    if address_type not in ['home', 'work', 'other']:
        return JsonResponse({
            'success': False,
            'message': 'Invalid address type.'
        }, status=400)

    # EDIT EXISTING ADDRESS
    if address_id:

        try:
            saved_address = CustomerAddress_db.objects.get(
                id=address_id,
                customer=customer
            )

        except CustomerAddress_db.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Address not found.'
            }, status=404)

        saved_address.full_name = full_name
        saved_address.phone = phone
        saved_address.address = address
        saved_address.landmark = landmark
        saved_address.city = city
        saved_address.state = state
        saved_address.pincode = pincode
        saved_address.address_type = address_type

        saved_address.save()

        message = 'Address updated successfully!'

    # ADD NEW ADDRESS
    else:

        has_saved_address = CustomerAddress_db.objects.filter(
            customer=customer
        ).exists()

        saved_address = CustomerAddress_db.objects.create(
            customer=customer,
            full_name=full_name,
            phone=phone,
            address=address,
            landmark=landmark,
            city=city,
            state=state,
            pincode=pincode,
            address_type=address_type,
            is_default=not has_saved_address,
        )

        message = 'Address saved successfully!'

    return JsonResponse({
        'success': True,
        'message': message,
        'address': {
            'id': saved_address.id,
            'full_name': saved_address.full_name,
            'phone': saved_address.phone,
            'address': saved_address.address,
            'landmark': saved_address.landmark,
            'city': saved_address.city,
            'state': saved_address.state,
            'pincode': saved_address.pincode,
            'address_type': saved_address.address_type,
            'address_type_display': saved_address.get_address_type_display(),
        }
    })

@customer_login_required
def get_customer_saved_addresses(request):

    addresses = CustomerAddress_db.objects.filter(
        customer_id=request.session.get('customer_id')
    ).order_by('-id')

    address_list = []

    for address in addresses:
        address_list.append({
            'id': address.id,
            'full_name': address.full_name,
            'phone': address.phone,
            'address': address.address,
            'landmark': address.landmark or '',
            'city': address.city,
            'state': address.state,
            'pincode': address.pincode,
        })

    return JsonResponse({
        'success': True,
        'addresses': address_list
    })

@customer_login_required
def wishlist(request):

    product_ids = request.session.get('wishlist_products', [])
    service_ids = request.session.get('wishlist_services', [])

    wishlist_products = list(
        Product.objects.filter(id__in=product_ids)
    )

    wishlist_products.sort(
        key=lambda item: product_ids.index(item.id)
    )

    wishlist_services = list(
        Service_db.objects.filter(
            id__in=service_ids
        ).select_related(
            'service_category',
            'vendor'
        )
    )

    wishlist_services.sort(
        key=lambda item: service_ids.index(item.id)
    )

    context = {
        'wishlist_products': wishlist_products,
        'wishlist_services': wishlist_services,
    }

    return render(request, 'wishlist.html', context)
@require_POST
def toggle_wishlist(request):

    # LOGIN REDIRECT URL
    next_url = request.POST.get('next', '')

    login_url = reverse('login')

    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        login_url += '?' + urlencode({'next': next_url})

    # CUSTOMER LOGIN CHECK
    customer_id = request.session.get('customer_id')

    if not customer_id:

        return JsonResponse({
            'success': False,
            'login_required': True,
            'login_url': login_url
        }, status=401)

    # VERIFY CUSTOMER
    customer = Customer_db.objects.filter(
        id=customer_id,
        is_active=True
    ).first()

    if not customer:

        request.session.pop('customer_id', None)
        request.session.pop('customer_name', None)
        request.session.pop('customer_email', None)

        return JsonResponse({
            'success': False,
            'login_required': True,
            'login_url': login_url
        }, status=401)

    # GET ITEM DETAILS
    item_type = request.POST.get('item_type')
    item_id = request.POST.get('item_id')

    try:
        item_id = int(item_id)
    except (TypeError, ValueError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid item.'
        }, status=400)

    # SELECT SESSION KEY
    if item_type == 'product':

        if not Product.objects.filter(
            pk=item_id,
            status__in=['active', 'out_of_stock']
        ).exists():
            return JsonResponse({
                'success': False,
                'message': 'Product not found.'
            }, status=404)

        session_key = 'wishlist_products'

    elif item_type == 'service':

        if not Service_db.objects.filter(
            pk=item_id,
            status='active'
        ).exists():
            return JsonResponse({
                'success': False,
                'message': 'Service not found.'
            }, status=404)

        session_key = 'wishlist_services'

    else:
        return JsonResponse({
            'success': False,
            'message': 'Invalid item type.'
        }, status=400)

    # GET EXISTING WISHLIST
    wishlist_items = request.session.get(session_key, [])

    # ADD / REMOVE ITEM
    if item_id in wishlist_items:

        wishlist_items.remove(item_id)
        action = 'removed'
        is_added = False

    else:

        wishlist_items.append(item_id)
        action = 'added'
        is_added = True

    # UPDATE SESSION
    request.session[session_key] = wishlist_items
    request.session.modified = True
    product_ids = request.session.get('wishlist_products', [])
    service_ids = request.session.get('wishlist_services', [])

    wishlist_count = len(set(product_ids)) + len(set(service_ids))
    return JsonResponse({
        'success': True,
        'action': action,
        'is_added': is_added,
        'item_type': item_type,
        'item_id': item_id,
        'wishlist_count': wishlist_count,
        'message': (
            'Added to wishlist successfully.'
            if is_added
            else 'Removed from wishlist successfully.'
        )
    })


@customer_login_required
def account(request):

    customer_id = request.session.get('customer_id')
    customer = Customer_db.objects.get(id=customer_id)

    # ==========================================
    # ACCOUNT DETAILS UPDATE
    # ==========================================

    if request.method == 'POST' and request.POST.get('update_account'):

        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()

        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not first_name or not email:
            messages.error(request, 'Name and email are required.')

        elif Customer_db.objects.filter(
            email__iexact=email
        ).exclude(id=customer.id).exists():

            messages.error(request, 'This email is already registered.')

        elif new_password and not check_password(
            current_password, customer.password
        ):

            messages.error(request, 'Current password is incorrect.')

        elif new_password and new_password != confirm_password:

            messages.error(request, 'New password and confirm password do not match.')

        elif current_password and not new_password:

            messages.error(request, 'Please enter a new password.')

        else:

            customer.full_name = f"{first_name} {last_name}".strip()
            customer.email = email
            customer.phone = phone

            if new_password:
                customer.password = make_password(new_password)

            customer.save()

            messages.success(request, 'Account details updated successfully.')
            return redirect('account')

    # ==========================================
    # SPLIT CUSTOMER NAME
    # ==========================================

    name_parts = customer.full_name.strip().split(maxsplit=1)

    customer_first_name = name_parts[0] if name_parts else ''
    customer_last_name = name_parts[1] if len(name_parts) > 1 else ''

    # ==========================================
    # PRODUCT ORDERS
    # ==========================================

    orders = Order_db.objects.filter(
        customer=customer
    ).order_by('-created_at', '-id')

    pending_orders = orders.filter(
        order_status='pending'
    ).count()

    # ==========================================
    # GROUP ORDERS BY CHECKOUT
    # ==========================================

    sorted_orders = sorted(
        orders,
        key=lambda order: (
            order.checkout_group_id or f"OLD-{order.id}",
            order.created_at,
            order.id
        )
    )

    grouped_orders = []

    for key, group in groupby(
        sorted_orders,
        key=lambda order: order.checkout_group_id or f"OLD-{order.id}"
    ):
        grouped_orders.append({
            'checkout_group_id': key,
            'orders': list(group),
        })

    # Latest checkout groups first
    grouped_orders.sort(
        key=lambda group: max(
            order.created_at for order in group['orders']
        ),
        reverse=True
    )

    # ==========================================
    # ORDER TRACKING
    # ==========================================

    tracking_order = None
    tracking_error = None

    if request.method == 'POST' and request.POST.get('track_order'):

        entered_id = request.POST.get('order_id', '').strip()
        entered_email = request.POST.get('billing_email', '').strip().lower()

        tracking_order = orders.filter(
            Q(order_id__iexact=entered_id) |
            Q(order_number__iexact=entered_id)
        ).first()

        if tracking_order:

            allowed_emails = [
                customer.email.lower(),
                (tracking_order.shipping_email or '').lower()
            ]

            if entered_email not in allowed_emails:
                tracking_order = None
                tracking_error = 'Invalid Order ID or Billing Email.'

        else:
            tracking_error = 'Invalid Order ID or Billing Email.'

    # ==========================================
    # SERVICE BOOKINGS
    # ==========================================

    bookings = ServiceBooking_db.objects.filter(
        customer=customer
    ).order_by('-created_at')

    # ==========================================
    # RECENT ACTIVITIES
    # ==========================================

    recent_activities = []

    for order in orders[:3]:

        recent_activities.append({
            'type': 'order',
            'id': order.order_id,
            'date': order.created_at,
            'status': order.get_order_status_display(),
            'amount': order.total_amount,
        })

    for booking in bookings[:3]:

        recent_activities.append({
            'type': 'booking',
            'id': booking.booking_id,
            'date': booking.created_at,
            'status': booking.get_booking_status_display(),
            'amount': booking.total_amount,
        })

    recent_activities.sort(
        key=lambda x: x['date'],
        reverse=True
    )

    recent_activities = recent_activities[:3]

    # ==========================================
    # EXISTING CUSTOMER_DB ADDRESS - MY ADDRESS
    # ==========================================

    customer_address = None

    if any([
        customer.address,
        customer.landmark,
        customer.city,
        customer.state,
        customer.pincode
    ]):
        customer_address = {
            'full_name': customer.full_name,
            'phone': customer.phone,
            'address': customer.address,
            'landmark': customer.landmark,
            'city': customer.city,
            'state': customer.state,
            'pincode': customer.pincode,
        }

    # ==========================================
    # SAVED ADDRESSES - CUSTOMERADDRESS_DB
    # ==========================================

    saved_addresses = CustomerAddress_db.objects.filter(
        customer=customer
    ).order_by('-is_default', '-created_at')

    total_addresses = saved_addresses.count()

    if customer_address:
        total_addresses += 1

    # ==========================================
    # SERVICE BOOKINGS LIST
    # ==========================================

    service_bookings = ServiceBooking_db.objects.filter(
        customer_id=request.session.get('customer_id')
    ).order_by('-created_at')

    # ==========================================
    # CONTEXT
    # ==========================================
    context = {
        'customer': customer,
        'orders': orders,
        'grouped_orders': grouped_orders,

        'customer_first_name': customer_first_name,
        'customer_last_name': customer_last_name,

        'total_orders': orders.count(),
        'total_bookings': bookings.count(),
        'total_addresses': total_addresses,

        'customer_address': customer_address,
        'saved_addresses': saved_addresses,

        'state_choices': Customer_db._meta.get_field('state').choices,

        'recent_activities': recent_activities,
        'pending_orders': pending_orders,

        'tracking_order': tracking_order,
        'tracking_error': tracking_error,

        'service_bookings': service_bookings,
    }
    return render(request, 'account.html', context)

@customer_login_required
def save_my_address(request):

    if request.method == 'POST':

        customer_id = request.session.get('customer_id')
        customer = Customer_db.objects.get(id=customer_id)

        address = request.POST.get('address', '').strip()
        landmark = request.POST.get('landmark', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()

        if not address or not city or not state or not pincode:
            return JsonResponse({
                'success': False,
                'message': 'Please fill all required fields.'
            })

        customer.address = address
        customer.landmark = landmark
        customer.city = city
        customer.state = state
        customer.pincode = pincode

        customer.save()

        return JsonResponse({
            'success': True,
            'message': 'Address saved successfully.',
            'address': {
                'full_name': customer.full_name,
                'phone': customer.phone,
                'address': customer.address,
                'landmark': customer.landmark,
                'city': customer.city,
                'state': customer.state,
                'pincode': customer.pincode,
            }
        })

    return JsonResponse({
        'success': False,
        'message': 'Invalid request.'
    })

def shop(request):

    selected_category = request.GET.get('category')
    selected_subcategory = request.GET.get('subcategory')
    selected_brand = request.GET.get('brand')
    selected_price = request.GET.get('price')
    selected_discount = request.GET.get('discount')

    products = Product.objects.filter(
        status='active',
        product_type='physical',
        stock__gt=0
    )

    # CATEGORY FILTER
    if selected_category:
        products = products.filter(category_id=selected_category)

    if selected_subcategory:
        products = products.filter(subcategory_id=selected_subcategory)

    # BRAND FILTER
    if selected_brand:
        products = products.filter(brand=selected_brand)

    # PRICE FILTER
    if selected_price == '0-500':
        products = products.filter(price__lt=500)

    elif selected_price == '500-1000':
        products = products.filter(price__gte=500, price__lte=1000)

    elif selected_price == '1000-5000':
        products = products.filter(price__gt=1000, price__lte=5000)

    elif selected_price == '5000-10000':
        products = products.filter(price__gt=5000, price__lte=10000)

    elif selected_price == '10000+':
        products = products.filter(price__gt=10000)

    # DISCOUNT FILTER
    if selected_discount == 'discounted':

        today = timezone.localdate()
        today_name = today.strftime('%A')

        valid_discounts = Discount.objects.filter(
            is_active=True,
            valid_from__lte=today,
            valid_till__gte=today
        ).filter(
            Q(valid_days='') |
            Q(valid_days__icontains=today_name)
        )

        products = products.filter(
            standalone_discounts__in=valid_discounts
        ).distinct()

    products = products.select_related(
        'category',
        'subcategory',
        'vendor',
        'unit'
    ).order_by('-created_at')

    # PRODUCT CATEGORIES
    product_categories = Category_db.objects.filter(
        is_active=True,
        image__isnull=False
    ).exclude(
        image=''
    ).exclude(
        name__iexact='All Products'
    ).distinct().order_by('?')[:10]

    # AVAILABLE BRANDS
    brands = Product.objects.filter(
        status='active',
        product_type='physical',
        stock__gt=0
    ).exclude(
        brand=''
    ).values_list(
        'brand', flat=True
    ).distinct().order_by('brand')


    # COMPARE PRODUCTS FROM SESSION
    show_compare_modal = request.session.pop(
        'show_compare_modal', False
    )

    compare_ids = request.session.get('compare_products', [])

    compare_products = Product.objects.filter(
        pk__in=compare_ids
    ).select_related(
        'category',
        'subcategory',
        'vendor',
        'unit'
    )

    # PRESERVE SESSION PRODUCT ORDER
    compare_order = {
        product_id: index
        for index, product_id in enumerate(compare_ids)
    }

    compare_products = sorted(
        compare_products,
        key=lambda product: compare_order.get(product.pk, 999)
    )

    context = {
            'products': products,
            'product_categories': product_categories,
            'selected_category': selected_category,
            'selected_subcategory': selected_subcategory,
            'brands': brands,
            'selected_brand': selected_brand,
            'selected_price': selected_price,
            'selected_discount': selected_discount,

            # COMPARE
            'compare_products': compare_products,
            'show_compare_modal': show_compare_modal,
        }
    return render(request, 'shop.html', context)

def product_quick_view(request, product_id):

    product = get_object_or_404(
        Product.objects.select_related(
            'category',
            'subcategory'
        ),
        product_id=product_id,
        status='active'
    )

    data = {
        'product_id': product.product_id,
        'name': product.name,
        'category': product.category.name if product.category else 'Uncategorized',
        'subcategory': product.subcategory.name if product.subcategory else '',
        'cover_image': product.cover_image.url if product.cover_image else '',
        'price': str(product.price),
        'compare_price': str(product.compare_price) if product.compare_price else '',
        'stock': product.stock,
        'short_description': product.short_description or '',
        'description': product.description or '',
        'min_order_quantity': product.min_order_quantity,
        'sku': product.sku or 'N/A',
        'tags': str(product.tags) if product.tags else 'N/A',
    }

    return JsonResponse(data)

def global_search(request):

    search_query = request.GET.get('q', '').strip()

    products = Product.objects.none()
    services = Service_db.objects.none()
    categories = Category_db.objects.none()

    if search_query:

        # PRODUCT SEARCH
        products = Product.objects.filter(
            status='active',
            product_type='physical',
            stock__gt=0
        ).filter(
            Q(name__icontains=search_query) |
            Q(brand__icontains=search_query) |
            Q(category__name__icontains=search_query) |
            Q(subcategory__name__icontains=search_query)
        ).distinct()

        # CATEGORY SEARCH
        categories = Category_db.objects.filter(
            is_active=True,
            name__icontains=search_query
        )

        # SERVICE SEARCH
        services = Service_db.objects.filter(
            Q(name__icontains=search_query)
        )

    return render(request, 'search_results.html', {
        'search_query': search_query,
        'products': products,
        'services': services,
        'categories': categories,
    })

def categories_page(request):

    # PRODUCT MAIN CATEGORIES
    product_main_categories = Category_db.objects.filter(
        is_active=True
    ).order_by('name')

    # SERVICE CATEGORIES
    service_categories = ServiceCategory_db.objects.filter(
        is_active=True
    ).order_by('order', 'name')

    context = {
        'product_main_categories': product_main_categories,
        'service_categories': service_categories,
    }
    return render(request, 'categories.html', context)

def services_page(request):

    services = Service_db.objects.filter(
        status='active'
    ).select_related(
        'service_category',
        'vendor'
    ).order_by('-created_at')

    # ACTIVE SERVICE CATEGORIES
    service_categories = ServiceCategory_db.objects.filter(
        is_active=True
    ).order_by('order', 'name')

    # CATEGORY FILTER
    category_id = request.GET.get('category')

    selected_category = None

    if category_id:
        services = services.filter(
            service_category_id=category_id
        )

        selected_category = service_categories.filter(
            id=category_id
        ).first()

    # PRICE FILTER
    price = request.GET.get('price')

    if price == '0-500':
        services = services.filter(price__lt=500)

    elif price == '500-1000':
        services = services.filter(
            price__gte=500,
            price__lte=1000
        )

    elif price == '1000-5000':
        services = services.filter(
            price__gte=1000,
            price__lte=5000
        )

    elif price == '5000+':
        services = services.filter(price__gt=5000)

    # SERVICE TYPE FILTER
    service_type = request.GET.get('service_type')

    if service_type == 'home':
        services = services.filter(is_home_service=True)

    elif service_type == 'online':
        services = services.filter(is_home_service=False)

    # SERVICE COMPARISON
    compare_services = []

    compare_service_ids = request.session.get(
        'compare_services',
        []
    )

    if compare_service_ids:

        compare_services = list(
            Service_db.objects.filter(
                id__in=compare_service_ids,
                status='active'
            ).select_related(
                'service_category',
                'vendor'
            ).prefetch_related(
                'images',
                'packages__points'
            )
        )

        # Preserve the original comparison order
        compare_services.sort(
            key=lambda service: compare_service_ids.index(service.id)
        )

    show_service_compare_modal = request.session.pop(
        'show_service_compare_modal',
        False
    )

    context = {
        'services': services,
        'service_categories': service_categories,
        'selected_category': selected_category,

        # COMPARISON DATA
        'compare_services': compare_services,
        'show_service_compare_modal': show_service_compare_modal,
    }

    return render(request, 'services.html', context)

def product_detail(request, slug):

    product = get_object_or_404(
        Product.objects.select_related(
            'category',
            'subcategory',
            'vendor',
            'unit'
        ).prefetch_related('images'),
        slug=slug,
        status__in=['active', 'out_of_stock']
    )

    # Related Products
    if product.category:
        related_products = Product.objects.filter(
            category=product.category,
            status='active',
            product_type='physical',
            stock__gt=0
        ).exclude(
            pk=product.pk
        ).select_related(
            'category',
            'vendor',
            'unit'
        ).order_by('-created_at')[:12]
    else:
        related_products = Product.objects.none()

    # Available Offers
    today = timezone.localdate()
    today_name = today.strftime('%A')

    available_discounts = product.standalone_discounts.filter(
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    ).filter(
        Q(valid_days='') |
        Q(valid_days__icontains=today_name)
    )

    # Published Reviews
    published_reviews = product.reviews.filter(
        status='published'
    )

    review_stats = published_reviews.aggregate(
        average_rating=Avg('rating'),
        total_reviews=Count('id')
    )

    total_reviews = review_stats['total_reviews'] or 0
    average_rating = review_stats['average_rating'] or 0

    # Star-wise Rating Breakdown
    rating_breakdown = []

    for star in range(5, 0, -1):

        star_count = published_reviews.filter(
            rating=star
        ).count()

        percentage = (
            round((star_count / total_reviews) * 100)
            if total_reviews else 0
        )

        rating_breakdown.append({
            'star': star,
            'count': star_count,
            'percentage': percentage,
        })

    # Recommended Reviews
    recommended_count = published_reviews.filter(
        is_recommended=True
    ).count()

    recommended_percentage = (
        round((recommended_count / total_reviews) * 100, 1)
        if total_reviews else 0
    )

    # Context
    context = {
        'product': product,
        'product_images': product.images.all(),
        'related_products': related_products,
        'available_discounts': available_discounts,
        'published_reviews': published_reviews,
        'average_rating': round(average_rating, 1),
        'total_reviews': total_reviews,
        'rating_breakdown': rating_breakdown,
        'recommended_count': recommended_count,
        'recommended_percentage': recommended_percentage,
    }

    return render(
        request,
        'product_details.html',
        context
    )


def add_to_compare(request, product_id):

    # Selected Product
    selected_product = get_object_or_404(
        Product,
        pk=product_id,
        status__in=['active', 'out_of_stock'],
        product_type='physical'
    )

    matching_products = []

    # Available products only
    base_queryset = Product.objects.filter(
        status='active',
        product_type='physical',
        stock__gt=0
    ).exclude(
        pk=selected_product.pk
    ).select_related(
        'category',
        'subcategory',
        'vendor'
    )

    # 1. Same Subcategory
    if selected_product.subcategory_id:
        matching_products = list(
            base_queryset.filter(
                subcategory_id=selected_product.subcategory_id
            ).order_by('-created_at')[:2]
        )

    # 2. Same Main Category
    if len(matching_products) < 2 and selected_product.category_id:

        existing_ids = [p.pk for p in matching_products]

        category_products = list(
            base_queryset.filter(
                category_id=selected_product.category_id
            ).exclude(
                pk__in=existing_ids
            ).order_by('-created_at')[:20]
        )

        # Name and brand similarity
        product_words = set(selected_product.name.lower().split())

        if selected_product.brand:
            product_words.update(selected_product.brand.lower().split())

        category_products.sort(
            key=lambda item: len(
                product_words.intersection(
                    set(item.name.lower().split()) |
                    set(item.brand.lower().split())
                )
            ),
            reverse=True
        )

        matching_products.extend(category_products)

    # Selected + Matching Products
    compare_products = [selected_product] + matching_products[:2]

    # Store product IDs in session
    request.session['compare_products'] = [
        product.pk for product in compare_products
    ]

    # Open modal after redirect
    request.session['show_compare_modal'] = True
    request.session.modified = True

    return redirect('shop')


def service_detail(request, slug):

    service = get_object_or_404(
        Service_db.objects.select_related(
            'service_category',
            'vendor'
        ).prefetch_related(
            'images',
            'service_locations',
            Prefetch(
                'packages',
                queryset=ServicePackage.objects.prefetch_related('points')
            )
        ),
        slug=slug,
        status='active'
    )

    # RELATED SERVICES
    if service.service_category:

        related_services = Service_db.objects.filter(
            service_category=service.service_category,
            status='active'
        ).exclude(
            pk=service.pk
        ).select_related(
            'service_category',
            'vendor'
        ).prefetch_related(
            'images'
        ).order_by('-created_at')[:12]

    else:
        related_services = Service_db.objects.none()

    # CUSTOMER SAVED ADDRESSES
    customer_id = request.session.get('customer_id')

    saved_addresses = []

    if customer_id:
        saved_addresses = CustomerAddress_db.objects.filter(
            customer_id=customer_id
        ).order_by('-id')

    # SERVICE LOCATIONS
    service_locations = service.service_locations.all()

    # SERVICE LOCATION LOGIC
    is_online_service = service.service_mode == 'online'

    offers_home_service = (
        not is_online_service and
        service.location_type in ['customer_home', 'both']
    )

    offers_provider_location = (
        not is_online_service and
        service.location_type in ['vendor_shop', 'both']
    )

    offers_both_locations = (
        offers_home_service and offers_provider_location
    )

    # SERVICE DISCOUNT
    today = timezone.localdate()

    service_discount = Discount.objects.filter(
        services=service,
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    ).distinct().order_by('-created_at').first()

    # CHECK VALID WEEKDAY
    if service_discount:
        valid_days = service_discount.get_valid_days_list()

        if valid_days and today.strftime('%A').lower() not in [
            day.lower() for day in valid_days
        ]:
            service_discount = None

    # CALCULATE PACKAGE DISCOUNT
    for package in service.packages.all():

        package.discount_amount = Decimal('0.00')
        package.final_price = package.amount

        if service_discount:
            result = service_discount.calculate_discount(package.amount)

            package.discount_amount = result['discount_amount']
            package.final_price = result['final_price']

    context = {
        'service': service,
        'service_images': service.images.all(),
        'service_packages': service.packages.all(),
        'related_services': related_services,

        'is_customer_logged_in': bool(customer_id),
        'saved_addresses': saved_addresses,

        'service_discount': service_discount,

        # SERVICE LOCATION DETAILS
        'service_locations': service_locations,
        'is_online_service': is_online_service,
        'offers_home_service': offers_home_service,
        'offers_provider_location': offers_provider_location,
        'offers_both_locations': offers_both_locations,
    }

    return render(request, 'service_details.html', context)

@require_POST
def create_service_booking(request, slug):

    # 1. CHECK CUSTOMER SESSION
    customer_id = request.session.get('customer_id')

    if not customer_id:
        return JsonResponse({
            'success': False,
            'login_required': True,
            'message': 'Please login to continue.'
        }, status=401)

    customer = Customer_db.objects.filter(
        pk=customer_id,
        is_active=True
    ).first()

    if not customer:
        request.session.flush()

        return JsonResponse({
            'success': False,
            'login_required': True,
            'message': 'Please login again.'
        }, status=401)

    # 2. GET SERVICE
    service = Service_db.objects.filter(
        slug=slug,
        status='active'
    ).first()

    if not service:
        return JsonResponse({
            'success': False,
            'message': 'Service not found or unavailable.'
        }, status=404)

    # 3. GET FORM DATA
    package_id = request.POST.get('package_id', '').strip()
    location_id = request.POST.get('location_id', '').strip()

    booking_date = parse_date(
        request.POST.get('service_date', '')
    )

    preferred_time_from = parse_time(
        request.POST.get('preferred_time_from', '')
    )

    preferred_time_to = parse_time(
        request.POST.get('preferred_time_to', '')
    )

    address_id = request.POST.get('address_id', '').strip()
    service_address = ''

    customer_note = request.POST.get(
        'customer_note', ''
    ).strip()

    # 4. VALIDATE DATE AND PREFERRED TIME
    if not booking_date:
        return JsonResponse({
            'success': False,
            'message': 'Please select a valid booking date.'
        }, status=400)

    if not preferred_time_from or not preferred_time_to:
        return JsonResponse({
            'success': False,
            'message': 'Please select both preferred time fields.'
        }, status=400)

    if preferred_time_from >= preferred_time_to:
        return JsonResponse({
            'success': False,
            'message': 'Preferred To time must be later than From time.'
        }, status=400)

    # MINIMUM BOOKING NOTICE VALIDATION
    booking_datetime = timezone.make_aware(
        datetime.combine(
            booking_date,
            preferred_time_from
        ),
        timezone.get_current_timezone()
    )

    minimum_booking_time = (
        timezone.now() +
        timedelta(hours=service.min_notice)
    )

    if booking_datetime < minimum_booking_time:
        return JsonResponse({
            'success': False,
            'message': (
                f'Please book at least {service.min_notice} '
                'hours in advance.'
            )
        }, status=400)

    # 5. CHECK SERVICE AVAILABILITY
    day_name = booking_date.strftime('%A').lower()

    if service.availability_type == 'weekdays':

        if booking_date.weekday() >= 5:
            return JsonResponse({
                'success': False,
                'message': 'This service is available only on weekdays.'
            }, status=400)

    elif service.availability_type == 'weekends':

        if booking_date.weekday() < 5:
            return JsonResponse({
                'success': False,
                'message': 'This service is available only on weekends.'
            }, status=400)

    elif service.availability_type == 'custom':

        if day_name not in service.available_days:
            return JsonResponse({
                'success': False,
                'message': 'This service is not available on the selected day.'
            }, status=400)

    # CHECK PREFERRED TIME RANGE WITH SERVICE HOURS
    if (
        service.start_time
        and preferred_time_from < service.start_time
    ):
        return JsonResponse({
            'success': False,
            'message': (
                'Preferred From time is before the service opening time.'
            )
        }, status=400)

    if (
        service.end_time
        and preferred_time_to > service.end_time
    ):
        return JsonResponse({
            'success': False,
            'message': (
                'Preferred To time exceeds the service closing time.'
            )
        }, status=400)

    # 6. VALIDATE PACKAGE AND PRICE
    if not package_id or not package_id.isdigit():
        return JsonResponse({
            'success': False,
            'message': 'Please select a service package.'
        }, status=400)

    selected_package = ServicePackage.objects.filter(
        pk=package_id,
        service=service
    ).first()

    if not selected_package:
        return JsonResponse({
            'success': False,
            'message': 'Selected package is invalid.'
        }, status=400)

    # PACKAGE ORIGINAL AMOUNT
    package_name = selected_package.package_name
    package_price = selected_package.amount
    pricing_unit = selected_package.pricing_unit

    # ORIGINAL PACKAGE AMOUNT
    booking_amount = package_price

    # 7. APPLY SERVICE DISCOUNT
    from decimal import Decimal
    discount_amount = Decimal('0.00')
    selected_discount = None

    # CUSTOMER BOOKING DATE (TODAY)
    booking_today = timezone.localdate()

    applicable_discounts = Discount.objects.filter(
        services=service,
        is_active=True,
        valid_from__lte=booking_today,
        valid_till__gte=booking_today
    ).distinct().order_by('-created_at')

    booking_day = booking_today.strftime('%A').lower()

    for discount in applicable_discounts:

        valid_days = discount.get_valid_days_list()

        if not valid_days or booking_day in [
            day.lower() for day in valid_days
        ]:
            selected_discount = discount
            break

    # CALCULATE DISCOUNT ON SELECTED PACKAGE AMOUNT
    if selected_discount:

        discount_result = selected_discount.calculate_discount(
            package_price
        )

        discount_amount = discount_result['discount_amount']
        booking_amount = discount_result['final_price']
    
    # 8. VALIDATE SERVICE MODE & LOCATION

    selected_location = None
    selected_address = None
    service_address = ''

    # ONLINE SERVICE - NO LOCATION REQUIRED
    if service.service_mode == 'online':
        pass

    else:

        # CUSTOMER HOME ONLY
        if service.location_type == 'customer_home':

            if not address_id or not address_id.isdigit():
                return JsonResponse({
                    'success': False,
                    'message': 'Please select your service address.'
                }, status=400)

            selected_address = CustomerAddress_db.objects.filter(
                pk=address_id,
                customer=customer
            ).first()

            if not selected_address:
                return JsonResponse({
                    'success': False,
                    'message': 'Selected address is invalid.'
                }, status=400)

        # SERVICE PROVIDER LOCATION ONLY
        elif service.location_type == 'vendor_shop':

            if not location_id or not location_id.isdigit():
                return JsonResponse({
                    'success': False,
                    'message': 'Please select a service location.'
                }, status=400)

            selected_location = ServiceLocation_db.objects.filter(
                pk=location_id,
                service=service
            ).first()

            if not selected_location:
                return JsonResponse({
                    'success': False,
                    'message': 'Selected service location is invalid.'
                }, status=400)

        # BOTH HOME AND PROVIDER LOCATION
        elif service.location_type == 'both':

            location_choice = request.POST.get(
                'location_choice', ''
            ).strip()

            if location_choice == 'home':

                if not address_id or not address_id.isdigit():
                    return JsonResponse({
                        'success': False,
                        'message': 'Please select your service address.'
                    }, status=400)

                selected_address = CustomerAddress_db.objects.filter(
                    pk=address_id,
                    customer=customer
                ).first()

                if not selected_address:
                    return JsonResponse({
                        'success': False,
                        'message': 'Selected address is invalid.'
                    }, status=400)

            elif location_choice == 'provider_location':

                if not location_id or not location_id.isdigit():
                    return JsonResponse({
                        'success': False,
                        'message': 'Please select a service location.'
                    }, status=400)

                selected_location = ServiceLocation_db.objects.filter(
                    pk=location_id,
                    service=service
                ).first()

                if not selected_location:
                    return JsonResponse({
                        'success': False,
                        'message': 'Selected service location is invalid.'
                    }, status=400)

            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Please select where you want the service.'
                }, status=400)

        else:
            return JsonResponse({
                'success': False,
                'message': 'Invalid service location configuration.'
            }, status=400)

    # 9. CREATE SERVICE ADDRESS DETAILS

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

    # 10. CREATE BOOKING
    booking = ServiceBooking_db.objects.create(

        customer=customer,
        service=service,

        service_name=service.name,
        service_price=service.price,

        package=selected_package,
        package_name=package_name,
        package_price=package_price,
        pricing_unit=pricing_unit,

        discount_amount=discount_amount,
        total_amount=booking_amount,

        service_date=booking_date,

        service_time=preferred_time_from,
        preferred_time_from=preferred_time_from,
        preferred_time_to=preferred_time_to,

        service_location=selected_location,
        service_address=service_address,

        customer_note=customer_note,

        booking_status='pending',
        payment_status='unpaid',
    )

    # 11. CALCULATE COMMISSION
    booking.calculate_commission()

    return JsonResponse({
        'success': True,
        'message': 'Your service booking has been submitted successfully.',
        'booking_id': booking.booking_id,
        'service_name': booking.service_name,
        'package_price': str(booking.package_price),
        'discount_amount': str(booking.discount_amount),
        'total_amount': str(booking.total_amount),
        'booking_status': booking.booking_status,
    })

def service_quick_view(request, service_id):

    service = get_object_or_404(
        Service_db.objects.select_related(
            'service_category',
            'vendor'
        ).prefetch_related(
            'images',
            'packages__points'
        ),
        id=service_id,
        status='active'
    )

    data = {
        'id': service.id,
        'slug': service.slug,
        'name': service.name,
        'category': service.service_category.name if service.service_category else '',
        'description': service.short_description or service.description,
        'price': str(service.price),
        'compare_price': str(service.compare_price) if service.compare_price else '',
        'duration': service.duration,
        'duration_unit': service.duration_unit,
        'cover_image': service.cover_image.url if service.cover_image else '',
        'location_type': service.get_location_type_display(),
        'service_mode': service.get_service_mode_display(),
        'packages': [
            {
                'id': package.id,
                'name': package.package_name,
                'amount': str(package.amount),
                'pricing_unit': package.pricing_unit,
                'points': list(package.points.values_list('point', flat=True))
            }
            for package in service.packages.all()
        ]
    }

    return JsonResponse(data)

def add_service_to_compare(request, service_id):
    # Selected Service
    selected_service = get_object_or_404(
        Service_db.objects.select_related(
            'service_category',
            'vendor'
        ),
        pk=service_id,
        status='active'
    )

    matching_services = []

    # Available services only
    base_queryset = Service_db.objects.filter(
        status='active'
    ).exclude(
        pk=selected_service.pk
    ).select_related(
        'service_category',
        'vendor'
    )

    # 1. Same Service Category
    if selected_service.service_category_id:

        matching_services = list(
            base_queryset.filter(
                service_category_id=selected_service.service_category_id
            ).order_by('-created_at')[:2]
        )

    # 2. If fewer than 2, find similar services
    if len(matching_services) < 2:

        existing_ids = [
            service.pk for service in matching_services
        ]

        category_services = list(
            base_queryset.exclude(
                pk__in=existing_ids
            ).order_by('-created_at')[:20]
        )

        # Name and tags similarity
        service_words = set(
            selected_service.name.lower().split()
        )

        if selected_service.tags:
            service_words.update(
                selected_service.tags.lower().replace(',', ' ').split()
            )

        category_services.sort(
            key=lambda item: len(
                service_words.intersection(
                    set(item.name.lower().split()) |
                    set(
                        item.tags.lower().replace(',', ' ').split()
                        if item.tags else []
                    )
                )
            ),
            reverse=True
        )

        matching_services.extend(category_services)

    # Selected + Matching Services
    compare_services = (
        [selected_service] + matching_services[:2]
    )

    # Store Service IDs in session
    request.session['compare_services'] = [
        service.pk for service in compare_services
    ]

    request.session.modified = True

    # Prepare Comparison Data
    comparison_data = []

    for service in compare_services:

        comparison_data.append({
            'id': service.id,
            'slug': service.slug,
            'name': service.name,

            'category': (
                service.service_category.name
                if service.service_category else ''
            ),

            'description': (
                service.short_description or service.description or ''
            ),

            'price': str(service.price),

            'compare_price': (
                str(service.compare_price)
                if service.compare_price else ''
            ),

            'duration': service.duration or '',
            'duration_unit': service.duration_unit or '',

            'location_type': service.get_location_type_display(),

            'service_mode': service.get_service_mode_display(),

            'cover_image': (
                service.cover_image.url
                if service.cover_image else ''
            ),
        })

    return JsonResponse({
        'success': True,
        'service_ids': request.session['compare_services'],
        'services': comparison_data
    })


@customer_login_required
def service_booking_details(request, booking_id):

    customer_id = request.session.get('customer_id')

    booking = get_object_or_404(
        ServiceBooking_db.objects
        .select_related('service', 'package', 'customer', 'vendor')
        .prefetch_related(
            'package__points',
            'status_history',
            'progress_updates__images'
        ),
        booking_id=booking_id,
        customer_id=customer_id
    )

    status_history = booking.status_history.all().order_by('changed_at')

    progress_updates = booking.progress_updates.all().order_by('created_at')

    return render(request, 'service_booking_details.html', {
        'booking': booking,
        'status_history': status_history,
        'progress_updates': progress_updates,
    })

@customer_login_required
def order_details(request, order_id):

    customer_id = request.session.get('customer_id')

    order = get_object_or_404(
        Order_db.objects
        .select_related('customer')
        .prefetch_related(
            'items__product',
            'items__vendor',
            'status_history'
        ),
        order_id=order_id,
        customer_id=customer_id
    )

    order_items = order.items.all()
    total_items = sum(item.quantity for item in order_items)
    return_items = SalesReturnItem.objects.filter(
        order_item__in=order_items
    ).select_related('sales_return').order_by(
        '-sales_return__created_at', '-id'
    )

    return_status_by_item = {}

    for return_item in return_items:
        item_id = return_item.order_item_id

        if item_id not in return_status_by_item:
            return_status_by_item[item_id] = return_item.sales_return.return_status

    for item in order_items:
        item.return_status = return_status_by_item.get(item.id)
    # Order status history
    history_by_status = {}

    for history in order.status_history.all():
        history_by_status.setdefault(history.new_status, history)

    # Order tracking steps
    status_steps = [
        {
            'key': 'pending',
            'label': 'Order Placed',
            'icon': 'fa-check',
            'history': history_by_status.get('pending'),
        },
        {
            'key': 'confirmed',
            'label': 'Confirmed',
            'icon': 'fa-check',
            'history': history_by_status.get('confirmed'),
        },
        {
            'key': 'processing',
            'label': 'Processing',
            'icon': 'fa-spinner',
            'history': history_by_status.get('processing'),
        },
        {
            'key': 'shipped',
            'label': 'Shipped',
            'icon': 'fa-truck',
            'history': history_by_status.get('shipped'),
        },
        {
            'key': 'delivered',
            'label': 'Delivered',
            'icon': 'fa-flag-checkered',
            'history': history_by_status.get('delivered'),
        },
    ]

    is_cancelled = order.order_status == 'cancelled'

    # ---------------------------------
    # CANCELLATION - REJECTED REFUNDS
    # ---------------------------------

    not_issued_refunds = []

    order_refund_rejections = OrderRefundRequest_db.objects.filter(
        order=order,
        sales_return__isnull=True,
        refund_requested=True,
        request_status='rejected'
    ).select_related('vendor').order_by('-requested_at')

    for refund in order_refund_rejections:
        not_issued_refunds.append({
            'product_name': (
                refund.vendor.shop_name
                if refund.vendor_id
                else 'Admin Products'
            ),
            'reason': refund.review_note,
            'request_note': refund.request_note,
            'requested_at': refund.requested_at,
        })

    cancellation_rejections = OrderCancellationRequest_db.objects.filter(
        order_item__order=order,
        refund_requested=True,
        refund_status='not_required'
    ).select_related(
        'order_item'
    ).order_by('-requested_at')

    for refund in cancellation_rejections:
        not_issued_refunds.append({
            'product_name': refund.order_item.product_name,
            'reason': refund.refund_note,
            'request_note': '',
            'requested_at': refund.requested_at,
        })

    # ---------------------------------
    # PRODUCT RETURN DETAILS
    # ---------------------------------

    customer_sales_returns = SalesReturn.objects.filter(
        order=order
    ).select_related(
        'vendor',
        'customer'
    ).prefetch_related(
        'items',
        'refund_requests'
    ).order_by('-created_at')

    # Update timeline for cancelled order
    if is_cancelled:

        status_steps = [
            step for step in status_steps
            if step['key'] in ['pending', 'confirmed']
        ]

        status_steps.append({
            'key': 'cancelled',
            'label': 'Cancelled',
            'icon': 'fa-times',
            'history': history_by_status.get('cancelled'),
        })

    status_order = {
        'pending': 0,
        'confirmed': 1,
        'processing': 2,
        'shipped': 3,
        'delivered': 4,
    }

    current_step = status_order.get(order.order_status, -1)

    latest_history = order.status_history.first()

    context = {
        'order': order,
        'order_items': order_items,
        'total_items': total_items,
        'status_steps': status_steps,
        'current_step': current_step,
        'latest_history': latest_history,
        'is_cancelled': is_cancelled,
        'not_issued_refunds': not_issued_refunds,
        'customer_sales_returns': customer_sales_returns,
    }

    return render(request, 'order_details.html', context)

@customer_login_required
@require_POST
def cancel_order(request, order_id):

    customer_id = request.session.get('customer_id')
    reason = request.POST.get('cancellation_reason', '').strip()

    if not reason:
        messages.error(request, "Please provide a cancellation reason.")
        return redirect('order_details', order_id=order_id)

    with transaction.atomic():

        order = get_object_or_404(
            Order_db.objects.select_for_update(),
            order_id=order_id,
            customer_id=customer_id
        )

        if order.order_status not in ['pending', 'confirmed']:
            messages.error(
                request,
                "This order cannot be cancelled at its current status."
            )
            return redirect('order_details', order_id=order_id)

        restricted_shipping_statuses = [
            'dispatched',
            'in_transit',
            'out_for_delivery',
            'delivered',
        ]

        if order.shipping_status in restricted_shipping_statuses:
            messages.error(
                request,
                "This order has already entered shipping."
            )
            return redirect('order_details', order_id=order_id)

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

        OrderStatusHistory_db.objects.create(
            order=order,
            old_status=old_status,
            new_status='cancelled',
            changed_by=None,
            note=f"Cancelled by customer. Reason: {reason}"
        )

        order_items = list(
            order.items.select_related(
                'product',
                'vendor'
            ).all()
        )

        # ADMIN PRODUCTS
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

        # VENDOR PRODUCTS
        # No automatic refund request here.
        # Vendor must submit their own refund request.

    messages.success(
        request,
        "Your order has been cancelled successfully."
    )

    return redirect('order_details', order_id=order_id)


# --------Return Request --------
@require_POST
def request_product_return(request, item_id):

    customer_id = request.session.get('customer_id')
    reason = request.POST.get('return_reason', '').strip()

    if not customer_id:
        messages.error(request, "Please login to request a product return.")
        return redirect('customer_login')

    if not reason:
        messages.error(request, "Please provide a return reason.")
        return redirect(request.META.get('HTTP_REFERER', 'order_details'))

    with transaction.atomic():

        order_item = get_object_or_404(
            OrderItem_db.objects.select_for_update().select_related(
                'order',
                'product',
                'vendor'
            ),
            id=item_id,
            order__customer_id=customer_id
        )

        order = order_item.order

        # CHECK DELIVERY STATUS
        if not (
            order.order_status == 'delivered'
            or order.shipping_status == 'delivered'
        ):
            messages.error(
                request,
                "Only delivered products can be returned."
            )
            return redirect('order_details', order_id=order.order_id)

        # CHECK EXISTING RETURN QUANTITY
        existing_return_qty = SalesReturnItem.objects.filter(
            order_item=order_item,
            sales_return__return_status__in=[
                'pending',
                'accepted',
                'received'
            ]
        ).aggregate(
            total_qty=Sum('quantity')
        )['total_qty'] or 0

        remaining_qty = order_item.quantity - existing_return_qty

        if remaining_qty <= 0:
            messages.error(
                request,
                "This product has already been returned or has an active return request."
            )
            return redirect(
                'order_details',
                order_id=order.order_id
            )

        # FULL QUANTITY RETURN VALIDATION
        requested_qty = order_item.quantity

        if requested_qty > remaining_qty:
            messages.error(
                request,
                f"Only {remaining_qty} quantity is eligible for return."
            )
            return redirect(
                'order_details',
                order_id=order.order_id
            )
        # CREATE SALES RETURN
        sales_return = SalesReturn.objects.create(
            customer=order.customer,
            order=order,
            vendor=order_item.vendor,
            date=timezone.localdate(),
            reference=order.order_id,
            return_reason=reason,
            return_status='pending',
            payment_status='unpaid'
        )

        # CREATE SALES RETURN ITEM
        SalesReturnItem.objects.create(
            sales_return=sales_return,
            order_item=order_item,
            product=order_item.product,
            product_name=order_item.product_name,
            product_image=order_item.product_image,
            unit_price=order_item.unit_price,
            quantity=order_item.quantity,
            discount_amount=order_item.discount_amount,
            tax_percent=0,
            line_total=order_item.line_total
        )

        # RECALCULATE RETURN TOTAL
        sales_return.recalculate_totals()

    messages.success(
        request,
        "Your product return request has been submitted successfully."
    )

    return redirect('order_details', order_id=order.order_id)


def all_offers(request):

    today = timezone.localdate()
    today_name = today.strftime('%A')

    discounts = Discount.objects.filter(
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    ).filter(
        Q(valid_days='') | Q(valid_days__icontains=today_name)
    ).prefetch_related(
        'products',
        'services'
    ).order_by('-id')

    context = {
        'discounts': discounts,
    }

    return render(request, 'all_offers.html', context)



def discount_items(request, discount_id, item_type):

    today = timezone.localdate()
    today_name = today.strftime('%A')

    # Discount status and validity validation
    discount = Discount.objects.filter(
        id=discount_id,
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    ).filter(
        Q(valid_days='') | Q(valid_days__icontains=today_name)
    ).prefetch_related(
        'products', 'services'
    ).first()

    if not discount:
        return render(request, 'discount_items.html', {
            'discount_unavailable': True
        })

    # Product / Service eligibility validation
    if item_type == 'product':

        all_items = discount.products.all()

        # Stock validation
        items = all_items.filter(stock__gt=0)

        out_of_stock_count = all_items.filter(stock__lte=0).count()

    elif item_type == 'service':

        items = discount.services.all()
        out_of_stock_count = 0

    else:
        return render(request, 'discount_items.html', {
            'discount_unavailable': True
        })
    # Calculate discount price for each item
    for item in items:
        price_data = discount.calculate_discount(item.price)

        item.original_price = price_data['original_price']
        item.discount_amount = price_data['discount_amount']
        item.final_price = price_data['final_price']

    context = {
        'discount': discount,
        'items': items,
        'item_type': item_type,
        'out_of_stock_count': out_of_stock_count,
    }

    return render(request, 'discount_items.html', context)


def get_product_discount(product):
    today = timezone.localdate()
    today_name = today.strftime('%A')

    discount = Discount.objects.filter(
        products=product,
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today,
        vendor=product.vendor if not product.added_by_admin else None
    ).filter(
        Q(valid_days='') |
        Q(valid_days__icontains=today_name)
    ).order_by(
        '-created_at', '-id'
    ).first()

    return discount






def calculate_checkout_coupon(customer, coupon_code, cart_products, today):
    coupon = Coupon.objects.filter(
        code=coupon_code, is_active=True,
        start_date__lte=today, end_date__gte=today
    ).first()
    if not coupon:
        return None, None, 'Invalid or expired coupon code.'
    if Order_db.objects.filter(customer=customer, coupon=coupon).exists():
        return None, None, 'You have already used this coupon.'
    if coupon.limit > 0 and coupon.used_count >= coupon.limit:
        return None, None, 'This coupon usage limit has been reached.'
    eligible_total = Decimal('0.00')
    for item in cart_products:
        product = item['product']
        eligible = (
            product.added_by_admin if coupon.vendor_id is None
            else not product.added_by_admin and product.vendor_id == coupon.vendor_id
        )
        if eligible:
            eligible_total += item['subtotal']
    if eligible_total <= 0:
        return None, None, 'This coupon is not applicable to your cart products.'
    coupon_value = Decimal(str(coupon.discount))
    discount = (
        eligible_total * coupon_value / Decimal('100')
        if coupon.coupon_type == 'percentage' else coupon_value
    )
    return coupon, min(discount, eligible_total).quantize(Decimal('0.01')), None

def get_owner_eligible_total(cart_products, vendor_id):
    total = Decimal('0.00')
    for item in cart_products:
        product = item['product']
        if (
            product.added_by_admin if vendor_id is None
            else not product.added_by_admin and product.vendor_id == vendor_id
        ):
            total += item['subtotal']
    return total


def apply_gift_card_to_orders(groups, card, amount):
    if card and amount > 0:
        key = ('admin', None) if card.vendor_id is None else ('vendor', card.vendor_id)
        if key not in groups:
            raise ValueError('Gift Card is not applicable to this order.')
        groups[key]['gift_card_amount'] = amount


def redeem_gift_card(card, amount, checkout_id, today):
    if card and amount > 0:
        if amount > card.balance:
            raise ValueError('Insufficient Gift Card balance.')

        card.balance -= amount
        if card.balance == 0:
            card.status = 'redeemed'

        card.save(update_fields=['balance', 'status', 'updated_at'])

        GiftCardTransaction.objects.create(
            gift_card=card, date=today, transaction_type='redeem',
            amount=amount, balance_after=card.balance,
            note=f'Used for checkout {checkout_id}'
        )