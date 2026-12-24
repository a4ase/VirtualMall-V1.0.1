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
from .notification_utils import create_notification
from django.contrib.auth.models import User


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

def index(request):
    today = timezone.localdate()
    today_name = today.strftime('%A')

    # COMMON OFFERS - FETCH ONCE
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
    random.shuffle(categories)

    # LATEST PRODUCTS
    latest_products = list(
        Product.objects.filter(
            status='active',
            stock__gt=0
        ).select_related(
            'category', 'subcategory', 'unit', 'vendor'
        ).order_by('?')[:15]
    )
    latest_products = attach_latest_offers(
        latest_products, 'product', today, today_name,
        valid_discounts, offer_banners
    )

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
    services = attach_latest_offers(
        services, 'service', today, today_name,
        valid_discounts, offer_banners
    )

    # WEEKLY BEST SELLING PRODUCTS
    valid_order_statuses = [
        'pending', 'confirmed', 'processing', 'shipped', 'delivered'
    ]
    valid_payment_statuses = ['unpaid', 'paid', 'partial']

    popular_product_categories = Category_db.objects.filter(
        is_active=True
    ).annotate(
        total_orders=Sum(
            'products__order_items__quantity',
            filter=Q(
                products__order_items__order__order_status__in=valid_order_statuses,
                products__order_items__order__payment_status__in=valid_payment_statuses,
            )
        )
    ).filter(
        total_orders__gt=0
    ).order_by(
        '-total_orders', 'name'
    )[:4]

    # EACH CATEGORY BEST-SELLING PRODUCTS
    for category in popular_product_categories:
        category.weekly_products = Product.objects.filter(
            category=category,
            status='active',
            stock__gt=0
        ).annotate(
            total_sold=Sum(
                'order_items__quantity',
                filter=Q(
                    order_items__order__order_status__in=valid_order_statuses,
                    order_items__order__payment_status__in=valid_payment_statuses,
                )
            )
        ).filter(
            total_sold__gt=0
        ).select_related(
            'category', 'subcategory', 'unit', 'vendor'
        ).order_by(
            '-total_sold'
        )[:6]

        category.weekly_products = attach_latest_offers(
            category.weekly_products, 'product', today, today_name,
            valid_discounts, offer_banners
        )

    # TRENDING PRODUCTS
    trending_products = Product.objects.filter(
        status='active',
        stock__gt=0
    ).annotate(
        total_sold=Sum(
            'order_items__quantity',
            filter=Q(
                order_items__order__order_status__in=[
                    'confirmed', 'processing', 'shipped', 'delivered'
                ],
                order_items__order__payment_status__in=['paid', 'partial']
            )
        )
    ).filter(
        total_sold__gt=0
    ).select_related(
        'category', 'subcategory', 'unit', 'vendor'
    ).order_by(
        '-total_sold'
    )[:8]

    trending_products = attach_latest_offers(
        trending_products, 'product', today, today_name,
        valid_discounts, offer_banners
    )

    # TOP BANNERS
    top_banners = Banner_db.objects.filter(
        status='approved',
        order_id__in=[1, 2],
        start_date__lte=today,
        end_date__gte=today,
        services__isnull=False
    ).distinct().order_by('order_id')[:2]

    # HOME PAGE PRIORITY BANNERS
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

        if banner:
            home_priority_banners.append(banner)

    # NORMAL BANNERS
    home_normal_banners = Banner_db.objects.filter(
        status='approved',
        banner_type='normal',
        start_date__lte=today,
        end_date__gte=today
    ).order_by('-created_at')

    home_banners = home_priority_banners + list(home_normal_banners)

    # ACTIVE COLLECTIONS
    collections = Collection_db.objects.filter(
        created_by='admin',
        vendor__isnull=True,
        status='show'
    ).filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)
    ).order_by('order_id')

    # PRODUCT DISCOUNTS - MAXIMUM 3
    product_discounts = [
        discount for discount in valid_discounts
        if discount.valid_days == '' or today_name.lower() in [
            day.lower() for day in discount.get_valid_days_list()
        ]
        if discount.products.all()
    ][:3]

    # SERVICE DISCOUNTS
    service_discounts = [
        discount for discount in valid_discounts
        if discount.valid_days == '' or today_name.lower() in [
            day.lower() for day in discount.get_valid_days_list()
        ]
        if discount.services.all()
    ]

    # COMBINE DISCOUNTS
    discounts = product_discounts + service_discounts[:4 - len(product_discounts)]

    # FILL REMAINING SLOTS WITH PRODUCT DISCOUNTS
    if len(discounts) < 4:
        extra_products = [
            discount for discount in valid_discounts
            if discount not in discounts
            and (discount.valid_days == '' or today_name.lower() in [
                day.lower() for day in discount.get_valid_days_list()
            ])
            if discount.products.all()
        ]
        discounts += extra_products[:4 - len(discounts)]

    context = {
        'categories': categories,
        'latest_products': latest_products,
        'services': services,
        'popular_product_categories': popular_product_categories,
        'trending_products': trending_products,
        'top_banners': top_banners,
        'home_banners': home_banners,
        'discounts': discounts,
        'collections': collections,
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
    cart_data = request.session.get('cart', {})
    product_cart = cart_data.get('products', {})
    product_offers = cart_data.get('product_offers', {})

    today = timezone.localdate()
    today_name = today.strftime('%A')

    product_ids = []
    for pid in product_cart:
        try:
            product_ids.append(int(pid))
        except (ValueError, TypeError):
            continue

    products = Product.objects.filter(
        id__in=product_ids, status='active'
    ).select_related(
        'category', 'subcategory', 'vendor', 'unit'
    ).in_bulk()

    cart_products = []
    cart_total = original_cart_total = total_discount = Decimal('0.00')

    for product_id, quantity in product_cart.items():
        try:
            product = products.get(int(product_id))
            quantity = int(quantity)
            if quantity < 1:
                continue

            offer_info = product_offers.get(str(product.id), {})
            source, offer_id = offer_info.get('source', ''), offer_info.get('id')
            offer = None
            unit_discount = Decimal('0.00')

            if source == 'banner':
                offer = Banner_db.objects.filter(
                    id=offer_id, products=product, status='approved',
                     
                    start_date__lte=today, end_date__gte=today
                ).first()
                if offer:
                    unit_discount = (
                        product.price * offer.offer_amount / Decimal('100')
                        if offer.offer_type == 'percentage'
                        else offer.offer_amount
                    )
                    unit_discount = min(unit_discount, product.price)

            elif source == 'discount':
                offer = Discount.objects.filter(
                    id=offer_id, products=product, is_active=True,
                    valid_from__lte=today, valid_till__gte=today,
                    vendor=product.vendor if not product.added_by_admin else None
                ).filter(
                    Q(valid_days='') | Q(valid_days__icontains=today_name)
                ).first()
            else:
                offer = get_product_discount(product)

            if offer and source != 'banner':
                unit_discount = offer.calculate_discount(
                    product.price
                )['discount_amount']

            original = product.price * quantity
            discount_amount = unit_discount * quantity
            subtotal = original - discount_amount

            original_cart_total += original
            total_discount += discount_amount
            cart_total += subtotal

            cart_products.append({
                'product': product,
                'quantity': quantity,
                'original_subtotal': original,
                'discount_amount': discount_amount,
                'subtotal': subtotal,
                'discount': offer,
                'offer': offer,
                'offer_source': source,
                'offer_name': (
                    offer.title if source == 'banner' and offer
                    else offer.name if offer else ''
                ),
                'discount_applied': bool(offer),
                'unit_discount': unit_discount,
                'final_unit_price': product.price - unit_discount,
            })

        except (Product.DoesNotExist, ValueError, TypeError):
            continue

    return render(request, 'cart.html', {
        'cart_products': cart_products,
        'cart_total': cart_total,
        'original_cart_total': original_cart_total,
        'total_discount': total_discount,
    })

def _err(msg, status=400):
    return JsonResponse({'success': False, 'message': msg}, status=status)


def add_to_cart(request):
    if not request.session.get('customer_id'):
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'login_required': True, 'message': 'Please login to continue.'}, status=401)
        return redirect('login')

    action, today = request.POST.get('action', 'add'), timezone.localdate()
    cart = request.session.get('cart', {})
    cart_products, offers = cart.setdefault('products', {}), cart.setdefault('product_offers', {})
    count = lambda: sum(int(q) for q in cart_products.values())

    def get_offer(product, source, offer_id):
        if source == 'banner':
            return Banner_db.objects.filter(id=offer_id, products=product, status='approved',   start_date__lte=today, end_date__gte=today).first()
        return Discount.objects.filter(
            id=offer_id, products=product, is_active=True, valid_from__lte=today, valid_till__gte=today,
            vendor=None if product.added_by_admin else product.vendor
        ).filter(Q(valid_days='') | Q(valid_days__icontains=today.strftime('%A'))).first()

    def get_price(product, qty):
        info = offers.get(str(product.id), {})
        source = info.get('source')
        offer = get_offer(product, source, info.get('id')) if source in ('banner', 'discount') else get_product_discount(product)
        original, discount, name = product.price * qty, Decimal('0.00'), ''
        if offer:
            if source == 'banner':
                single = product.price * offer.offer_amount / 100 if offer.offer_type == 'percentage' else offer.offer_amount
                single, name = min(single, product.price), offer.title
            else:
                single, name = offer.calculate_discount(product.price)['discount_amount'], offer.name
            discount = single * qty
        return {'original_subtotal': float(original), 'discount_amount': float(discount), 'subtotal': float(original - discount), 'discount_applied': bool(offer), 'discount_name': name}

    def summary():
        items = []
        for pid, q in cart_products.items():
            p = Product.objects.filter(id=pid, status='active').first()
            if p and int(q) >= 1:
                items.append({'id': p.id, 'name': p.name, 'slug': p.slug, 'image': p.cover_image.url if p.cover_image else '', 'quantity': int(q), **get_price(p, int(q))})
        return {'cart_items': items, 'cart_total': float(sum(i['subtotal'] for i in items)),
                'original_cart_total': float(sum(i['original_subtotal'] for i in items)),
                'total_discount': float(sum(i['discount_amount'] for i in items))}

    try:
        pid = str(int(request.POST.get('product_id')))
    except (ValueError, TypeError):
        return _err('Invalid product.')

    product = Product.objects.filter(id=pid, status='active').first()
    if not product:
        return _err('Product not available.', 404)

    if action == 'remove':
        if pid not in cart_products:
            return _err('Product not found in cart.', 404)
        del cart_products[pid]
        offers.pop(pid, None)
        request.session['cart'] = cart
        return JsonResponse({'success': True, 'message': 'Product removed from cart successfully.', 'cart_count': count(), **summary()})

    if action not in ('update', 'add'):
        return _err('Invalid cart action.')

    try:
        qty = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        return _err('Invalid quantity.')
    if qty < 1:
        return _err('Quantity must be at least 1.')

    new_qty = qty if action == 'update' else int(cart_products.get(pid, 0)) + qty
    if new_qty > product.stock:
        return _err(f'Only {product.stock} items are available in stock.')

    if action == 'add':
        source, offer_id = request.POST.get('offer_source', '').strip(), request.POST.get('offer_id', '').strip()
        if source in ('banner', 'discount'):
            if not offer_id.isdigit():
                return _err('Invalid offer.')
            if not get_offer(product, source, offer_id):
                return _err('This offer is no longer available.')
            offers[pid] = {'source': source, 'id': offer_id}
        else:
            offers.pop(pid, None)

    cart_products[pid] = new_qty
    request.session['cart'] = cart
    return JsonResponse({
        'success': True, 'cart_count': count(), 'product_id': product.id, 'quantity': new_qty,
        'message': 'Product added to cart successfully.' if action == 'add' else 'Cart quantity updated successfully.',
        **get_price(product, new_qty), **summary(),
    })

def get_available_gift_cards(customer, cart_products):
    today = timezone.localdate()

    gift_cards = GiftCard.objects.filter(
        Q(customer=customer) | Q(customer__isnull=True),
        status='active',
        balance__gt=0,
        expiry_date__gte=today
    ).select_related('vendor')

    available_cards = []

    for card in gift_cards:
        eligible_total = Decimal('0.00')

        for item in cart_products:
            product = item['product']

            if card.vendor_id is None:
                eligible = product.added_by_admin
            else:
                eligible = (
                    not product.added_by_admin
                    and product.vendor_id == card.vendor_id
                )

            if eligible:
                eligible_total += item['subtotal']

        minimum = card.min_purchase_amount or Decimal('0.00')

        if eligible_total >= minimum and eligible_total > 0:
            available_cards.append({
                'gift_card': card,
                'eligible_total': eligible_total
            })

    return available_cards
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

@customer_login_required
def checkout(request):

    customer = Customer_db.objects.get(id=request.session.get('customer_id'))

    name_parts = customer.full_name.strip().split(maxsplit=1)
    first_name = name_parts[0] if name_parts else ''
    last_name = name_parts[1] if len(name_parts) > 1 else ''

    cart_data = request.session.get('cart', {})
    product_cart = cart_data.get('products', {})
    product_offers = cart_data.get('product_offers', {})

    cart_products = []
    cart_total = Decimal('0.00')
    original_cart_total = Decimal('0.00')
    total_discount = Decimal('0.00')

    today = timezone.localdate()
    today_name = today.strftime('%A')

    for product_id, quantity in product_cart.items():
        try:
            product = Product.objects.get(id=product_id, status='active')
            quantity = int(quantity)

            if quantity < 1:
                continue

            offer_info = product_offers.get(str(product.id), {})
            source = offer_info.get('source', '')
            offer_id = offer_info.get('id')
            offer = None
            unit_discount = Decimal('0.00')

            if source == 'banner':
                offer = Banner_db.objects.filter(
                    id=offer_id, products=product, status='approved',
                     
                    start_date__lte=today, end_date__gte=today
                ).first()

                if offer:
                    unit_discount = (
                        product.price * offer.offer_amount / Decimal('100')
                        if offer.offer_type == 'percentage'
                        else offer.offer_amount
                    )
                    unit_discount = min(unit_discount, product.price)

            elif source == 'discount':
                offer = Discount.objects.filter(
                    id=offer_id, products=product, is_active=True,
                    valid_from__lte=today, valid_till__gte=today,
                    vendor=product.vendor if not product.added_by_admin else None
                ).filter(
                    Q(valid_days='') | Q(valid_days__icontains=today_name)
                ).first()

            else:
                offer = get_product_discount(product)

            if offer and source != 'banner':
                unit_discount = offer.calculate_discount(product.price)['discount_amount']

            original = product.price * quantity
            discount_amount = unit_discount * quantity
            subtotal = original - discount_amount

            original_cart_total += original
            total_discount += discount_amount
            cart_total += subtotal

            cart_products.append({
                'product': product,
                'quantity': quantity,
                'original_subtotal': original,
                'discount_amount': discount_amount,
                'subtotal': subtotal,
                'discount': offer,
                'offer': offer,
                'offer_source': source,
                'offer_name': (
                    offer.title if source == 'banner' and offer
                    else offer.name if offer else ''
                ),
                'discount_applied': bool(offer),
                'unit_discount': unit_discount,
                'final_unit_price': product.price - unit_discount,
            })

        except (Product.DoesNotExist, ValueError, TypeError):
            continue

    if not cart_products:
        return redirect('cart')
    print("CUSTOMER ID:", customer.id)
    print("CART PRODUCTS:", [
        (item['product'].id, item['product'].added_by_admin,
        item['product'].vendor_id, item['subtotal'])
        for item in cart_products
    ])

    print("CUSTOMER GIFTCARDS:", list(
        GiftCard.objects.filter(customer=customer).values(
            'id', 'code', 'status', 'balance', 'expiry_date',
            'min_purchase_amount', 'vendor_id'
        )
    ))
    gift_cards = get_available_gift_cards(customer, cart_products)
    # =================================
     # APPLY COUPON / GIFT CARD - AJAX
    # =================================
   
    shipping_charge = Decimal('0.00')

    if request.method == 'POST':
        action = request.POST.get('action', '')
        coupon_code = request.POST.get('coupon_code', '').strip().upper()
        coupon_discount = Decimal('0.00')
        coupon = None

        # REMOVE COUPON
        if action == 'remove_coupon':
            request.session.pop('checkout_coupon_code', None)
            coupon_code = ''

        # GET CURRENT COUPON
        if action != 'remove_coupon':
            if not coupon_code and action in ('remove_gift_card', 'apply_gift_card'):
                coupon_code = request.session.get('checkout_coupon_code', '')

            if coupon_code:
                coupon, coupon_discount, error = calculate_checkout_coupon(
                    customer, coupon_code, cart_products, today
                )
                if error:
                    return JsonResponse({'success': False, 'message': error}, status=400)

        # APPLY COUPON
        if action == 'apply_coupon':
            if not coupon:
                return JsonResponse({
                    'success': False,
                    'message': 'Please enter a valid coupon code.'
                }, status=400)

            gift_card_amount = Decimal('0.00')
            saved_card_id = request.session.get('checkout_gift_card_id')
            saved_amount = request.session.get('checkout_gift_card_amount')

            if saved_card_id and saved_amount:
                saved_card = GiftCard.objects.filter(
                    Q(customer=customer) | Q(customer__isnull=True),
                    id=saved_card_id,
                    status='active',
                    balance__gt=0,
                    expiry_date__gte=today
                ).first()

                if saved_card:
                    eligible_total = get_owner_eligible_total(
                        cart_products, saved_card.vendor_id
                    )
                    minimum = saved_card.min_purchase_amount or Decimal('0.00')

                    if coupon.vendor_id == saved_card.vendor_id:
                        eligible_total = max(
                            Decimal('0.00'), eligible_total - coupon_discount
                        )

                    try:
                        saved_amount = Decimal(str(saved_amount))
                    except (ValueError, TypeError):
                        saved_amount = Decimal('0.00')

                    if (
                        eligible_total >= minimum
                        and saved_amount > 0
                        and saved_amount <= saved_card.balance
                        and saved_amount <= eligible_total
                    ):
                        gift_card_amount = saved_amount
                    else:
                        return JsonResponse({
                            'success': False,
                            'message': 'Applied Gift Card amount is no longer valid. Remove and apply the Gift Card again.'
                        }, status=400)

            request.session['checkout_coupon_code'] = coupon.code

            final_total = max(
                Decimal('0.00'),
                cart_total + shipping_charge - coupon_discount - gift_card_amount
            ).quantize(Decimal('0.01'))

            return JsonResponse({
                'success': True,
                'message': 'Coupon applied successfully!',
                'coupon_code': coupon.code,
                'coupon_discount': str(coupon_discount),
                'gift_card_amount': str(gift_card_amount),
                'grand_total': str(final_total)
            })

        # REMOVE COUPON
        elif action == 'remove_coupon':
            gift_card_amount = Decimal('0.00')
            saved_card_id = request.session.get('checkout_gift_card_id')
            saved_amount = request.session.get('checkout_gift_card_amount')

            if saved_card_id and saved_amount:
                saved_card = GiftCard.objects.filter(
                    id=saved_card_id, customer=customer,
                    status='active', balance__gt=0,
                    expiry_date__gte=today
                ).first()

                if saved_card:
                    eligible_total = get_owner_eligible_total(
                        cart_products, saved_card.vendor_id
                    )
                    try:
                        saved_amount = Decimal(str(saved_amount))
                    except (ValueError, TypeError):
                        saved_amount = Decimal('0.00')

                    minimum = saved_card.min_purchase_amount or Decimal('0.00')
                    if (
                        eligible_total >= minimum
                        and saved_amount > 0
                        and saved_amount <= saved_card.balance
                        and saved_amount <= eligible_total
                    ):
                        gift_card_amount = saved_amount
                    else:
                        request.session.pop('checkout_gift_card_id', None)
                        request.session.pop('checkout_gift_card_amount', None)

            final_total = max(
                Decimal('0.00'),
                cart_total + shipping_charge - gift_card_amount
            ).quantize(Decimal('0.01'))

            return JsonResponse({
                'success': True,
                'message': 'Coupon removed successfully.',
                'grand_total': str(final_total),
                'gift_card_amount': str(gift_card_amount)
            })

        # APPLY GIFT CARD
        elif action == 'apply_gift_card':
            card_id = request.POST.get('gift_card_id')

            try:
                amount = Decimal(request.POST.get('gift_card_amount', '0'))
            except (ValueError, TypeError, InvalidOperation):
                amount = Decimal('0.00')

            with transaction.atomic():

                card = GiftCard.objects.select_for_update().filter(
                    id=card_id,
                    status='active',
                    balance__gt=0,
                    expiry_date__gte=today
                ).first()

                if not card:
                    return JsonResponse({
                        'success': False,
                        'message': 'Invalid or unavailable Gift Card.'
                    }, status=400)

                # Check Gift Card customer ownership
                if card.customer_id is not None and card.customer_id != customer.id:
                    return JsonResponse({
                        'success': False,
                        'message': 'This Gift Card belongs to another customer.'
                    }, status=400)

                if amount <= 0:
                    return JsonResponse({
                        'success': False,
                        'message': 'Enter a valid Gift Card amount.'
                    }, status=400)

                eligible_total = get_owner_eligible_total(
                    cart_products, card.vendor_id
                )

                minimum = card.min_purchase_amount or Decimal('0.00')

                if eligible_total < minimum:
                    return JsonResponse({
                        'success': False,
                        'message': 'Minimum purchase amount is not reached.'
                    }, status=400)

                if coupon and coupon.vendor_id == card.vendor_id:
                    eligible_total = max(
                        Decimal('0.00'), eligible_total - coupon_discount
                    )

                if amount > card.balance:
                    return JsonResponse({
                        'success': False,
                        'message': 'Entered amount exceeds Gift Card balance.'
                    }, status=400)

                if amount > eligible_total:
                    return JsonResponse({
                        'success': False,
                        'message': 'Gift Card amount exceeds eligible order amount after coupon discount.'
                    }, status=400)

                # Assign Gift Card to first customer who successfully applies it
                if card.customer_id is None:
                    card.customer = customer
                    card.save(update_fields=['customer'])

                request.session['checkout_gift_card_id'] = card.id
                request.session['checkout_gift_card_amount'] = str(amount)

            final_total = max(
                Decimal('0.00'),
                cart_total + shipping_charge - coupon_discount - amount
            ).quantize(Decimal('0.01'))

            return JsonResponse({
                'success': True,
                'message': 'Gift Card applied successfully!',
                'gift_card_amount': str(amount),
                'grand_total': str(final_total)
            })
        # REMOVE GIFT CARD
        elif action == 'remove_gift_card':
            request.session.pop('checkout_gift_card_id', None)
            request.session.pop('checkout_gift_card_amount', None)

            final_total = max(
                Decimal('0.00'),
                cart_total + shipping_charge - coupon_discount
            ).quantize(Decimal('0.01'))

            return JsonResponse({
                'success': True,
                'message': 'Gift Card removed successfully.',
                'grand_total': str(final_total)
            })

        return JsonResponse({
            'success': False,
            'message': 'Invalid checkout request.'
        }, status=400)
        # RESTORE APPLIED COUPON
    applied_coupon = None
    applied_coupon_discount = Decimal('0.00')
    saved_coupon_code = request.session.get('checkout_coupon_code', '')

    if saved_coupon_code:
        applied_coupon, applied_coupon_discount, error = calculate_checkout_coupon(
            customer, saved_coupon_code, cart_products, today
        )
        if error:
            request.session.pop('checkout_coupon_code', None)
            applied_coupon = None
            applied_coupon_discount = Decimal('0.00')

    # RESTORE APPLIED GIFT CARD
    applied_gift_card = None
    applied_gift_card_amount = Decimal('0.00')

    saved_card_id = request.session.get('checkout_gift_card_id')
    saved_card_amount = request.session.get('checkout_gift_card_amount')

    if saved_card_id and saved_card_amount:
        applied_gift_card = GiftCard.objects.filter(
            id=saved_card_id,
            customer=customer,
            status='active',
            balance__gt=0,
            expiry_date__gte=today
        ).first()

        if applied_gift_card:
            try:
                applied_gift_card_amount = Decimal(str(saved_card_amount))
            except (ValueError, TypeError):
                applied_gift_card_amount = Decimal('0.00')

            eligible_total = get_owner_eligible_total(
                cart_products, applied_gift_card.vendor_id
            )
            minimum = applied_gift_card.min_purchase_amount or Decimal('0.00')

            if applied_coupon and applied_coupon.vendor_id == applied_gift_card.vendor_id:
                eligible_total = max(
                    Decimal('0.00'), eligible_total - applied_coupon_discount
                )

            if (
                eligible_total < minimum
                or applied_gift_card_amount <= 0
                or applied_gift_card_amount > applied_gift_card.balance
                or applied_gift_card_amount > eligible_total
            ):
                applied_gift_card = None
                applied_gift_card_amount = Decimal('0.00')
                request.session.pop('checkout_gift_card_id', None)
                request.session.pop('checkout_gift_card_amount', None)
        else:
            request.session.pop('checkout_gift_card_id', None)
            request.session.pop('checkout_gift_card_amount', None)

    # FINAL GRAND TOTAL
    grand_total = max(
        Decimal('0.00'),
        cart_total + shipping_charge
        - applied_coupon_discount
        - applied_gift_card_amount
    ).quantize(Decimal('0.01'))

    saved_addresses = CustomerAddress_db.objects.filter(
        customer=customer
    ).order_by('-is_default', '-created_at')

    context = {
        'cart_products': cart_products,
        'cart_total': cart_total,
        'original_cart_total': original_cart_total,
        'total_discount': total_discount,
        'shipping_charge': shipping_charge,
        'grand_total': grand_total,
        'customer': customer,
        'first_name': first_name,
        'last_name': last_name,
        'saved_addresses': saved_addresses,
        'gift_cards': gift_cards,
        'applied_coupon': applied_coupon,
        'applied_coupon_discount': applied_coupon_discount,
        'applied_gift_card': applied_gift_card,
        'applied_gift_card_amount': applied_gift_card_amount,
    }

    return render(request, 'checkout.html', context)

def validate_gift_card(customer, card_id, amount, products, coupon, coupon_target, coupon_discount, today):
    if not card_id:
        return None, Decimal('0.00'), None

    try:
        amount = Decimal(str(amount))
    except (ValueError, TypeError, InvalidOperation):
        raise ValueError('Invalid Gift Card amount.')

    card = GiftCard.objects.select_for_update().filter(
        id=card_id, status='active', expiry_date__gte=today
    ).filter(Q(customer=customer) | Q(customer__isnull=True)).first()

    if not card or amount <= 0 or amount > card.balance:
        raise ValueError('Invalid Gift Card or insufficient balance.')

    key = ('admin', None) if card.vendor_id is None else ('vendor', card.vendor_id)

    eligible = [
        i for i in products
        if (i['product'].added_by_admin if card.vendor_id is None
            else not i['product'].added_by_admin and i['product'].vendor_id == card.vendor_id)
    ]

    total = sum((i['final_subtotal'] for i in eligible), Decimal('0.00'))

    if coupon and coupon_target == key:
        total -= coupon_discount

    if total <= 0 or amount > total:
        raise ValueError('Gift Card is not applicable to this amount.')

    if card.min_purchase_amount and sum(
        (i['final_subtotal'] for i in eligible), Decimal('0.00')
    ) < card.min_purchase_amount:
        raise ValueError('Minimum purchase amount not reached.')

    return card, amount.quantize(Decimal('0.01')), key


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
    product_offers = cart_data.get('product_offers', {})

    today = timezone.localdate()
    today_name = today.strftime('%A')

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

                    product = Product.objects.select_for_update(of=('self',)).select_related('vendor').get(id=product_id,status='active')
                    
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

                
                # GET SELECTED OFFER

                offer_info = product_offers.get(str(product.id), {})
                offer_source = offer_info.get('source', '')
                offer_id = offer_info.get('id')

                discount = None
                unit_discount = Decimal('0.00')

                # BANNER OFFER
                if offer_source == 'banner':
                    discount = Banner_db.objects.filter(
                        id=offer_id,
                        products=product,
                        status='approved',
                         
                        start_date__lte=today,
                        end_date__gte=today
                    ).first()

                    if discount:
                        unit_discount = (
                            product.price * discount.offer_amount / Decimal('100')
                            if discount.offer_type == 'percentage'
                            else discount.offer_amount
                        )
                        unit_discount = min(unit_discount, product.price)

                # DISCOUNT OFFER
                elif offer_source == 'discount':
                    discount = Discount.objects.filter(
                        id=offer_id,
                        products=product,
                        is_active=True,
                        valid_from__lte=today,
                        valid_till__gte=today,
                        vendor=product.vendor if not product.added_by_admin else None
                    ).filter(
                        Q(valid_days='') | Q(valid_days__icontains=today_name)
                    ).first()

                # NORMAL SHOP DISCOUNT
                else:
                    discount = get_product_discount(product)

                if discount and offer_source != 'banner':
                    unit_discount = discount.calculate_discount(
                        product.price
                    )['discount_amount']

                unit_discount = unit_discount.quantize(Decimal('0.01'))

                total_item_discount = unit_discount * quantity

                original_subtotal = product.price * quantity
                final_subtotal = original_subtotal - total_item_discount

                verified_products.append({
                    'product': product,
                    'quantity': quantity,
                    'discount': discount,
                    'offer_source': offer_source,
                    'unit_discount': unit_discount,
                    'discount_amount': total_item_discount,
                    'original_subtotal': original_subtotal,
                    'final_subtotal': final_subtotal,
                })
            # =================================
            # VALIDATE COUPON
            # =================================
            coupon = None
            coupon_discount = Decimal('0.00')
            coupon_target_key = None

            coupon_code = request.POST.get('coupon_code', '').strip().upper()

            if coupon_code:
                coupon = Coupon.objects.select_for_update().filter(
                    code=coupon_code,
                    is_active=True,
                    start_date__lte=today,
                    end_date__gte=today
                ).first()

                if not coupon:
                    raise ValueError('Invalid or expired coupon code.')

                if coupon.limit > 0 and coupon.used_count >= coupon.limit:
                    raise ValueError('This coupon usage limit has been reached.')

                if coupon.vendor_id is None:
                    coupon_target_key = ('admin', None)
                    eligible_items = [
                        item for item in verified_products
                        if item['product'].added_by_admin
                    ]
                else:
                    coupon_target_key = ('vendor', coupon.vendor_id)
                    eligible_items = [
                        item for item in verified_products
                        if not item['product'].added_by_admin
                        and item['product'].vendor_id == coupon.vendor_id
                    ]

                eligible_total = sum(
                    (item['final_subtotal'] for item in eligible_items),
                    Decimal('0.00')
                )

                if eligible_total <= 0:
                    raise ValueError(
                        'This coupon is not applicable to your cart products.'
                    )

                coupon_value = Decimal(str(coupon.discount))

                if coupon.coupon_type == 'percentage':
                    coupon_discount = (
                        eligible_total * coupon_value / Decimal('100')
                    )
                else:
                    coupon_discount = coupon_value

                coupon_discount = min(
                    coupon_discount, eligible_total
                ).quantize(Decimal('0.01'))
            gift_card, gift_card_amount, gift_card_key = validate_gift_card(
                customer,
                request.session.get('checkout_gift_card_id'),
                request.session.get('checkout_gift_card_amount', 0),
                verified_products,
                coupon,
                coupon_target_key,
                coupon_discount,
                today
            )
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
                        'coupon_discount': Decimal('0.00'),
                        'coupon': None,
                        'gift_card_amount': Decimal('0.00'),
                    }

                order_groups[group_key]['items'].append(item)

                order_groups[group_key]['subtotal'] += (
                    item['original_subtotal']
                )

                order_groups[group_key]['discount_amount'] += (
                    item['discount_amount']
                )
            # =================================
            # ASSIGN COUPON TO ELIGIBLE ORDER
            # =================================
            if coupon:
                target_group = order_groups.get(coupon_target_key)

                if not target_group:
                    raise ValueError('Coupon is not applicable to this order.')

                target_group['coupon'] = coupon
                target_group['coupon_discount'] = coupon_discount
            apply_gift_card_to_orders(order_groups, gift_card, gift_card_amount)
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
                group_coupon_discount = group['coupon_discount']
                group_gift_card = group['gift_card_amount']

                shipping_charge = Decimal('0.00')

                final_total = (
                    original_total - group_discount
                    - group_coupon_discount + shipping_charge
                )

                payable_total = max(
                    Decimal('0.00'), final_total - group_gift_card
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
                    gift_card_amount=group_gift_card,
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
                    coupon=group['coupon'],
                    coupon_discount=group_coupon_discount,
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
                order.total_amount = payable_total
                order.save(update_fields=['total_amount'])
                # =================================
                # SEND ORDER NOTIFICATION
                # =================================
                if group['order_type'] == 'vendor':
                    create_notification(
                        group['vendor'],
                        title='New Order Received',
                        message=f'You received a new order #{order.order_number}.',
                        category='order',
                        target_url=reverse(
                            'vendor_order_detailss',
                            kwargs={'order_id': str(order.order_id)}
                        ),
                        recipient_field='recipient_vendor'
                    )

                # ADMIN NOTIFICATION - BOTH ADMIN AND VENDOR ORDERS
                admin_users = list(User.objects.filter(
                    is_staff=True,
                    is_active=True
                ))

                create_notification(
                    admin_users,
                    title='New Vendor Order' if group['order_type'] == 'vendor' else 'New Admin Order',
                    message=f'A new order #{order.order_number} has been placed.',
                    category='order',
                    target_url=reverse(
                        'order_detail',
                        kwargs={'id': order.id}
                    ),
                    recipient_field='recipient'
                )

                created_orders.append({
                    'order_id': order.id,
                    'order_number': order.order_number,
                    'order_type': order.order_type,
                    'total_amount': str(order.total_amount),
                })
            redeem_gift_card(gift_card, gift_card_amount, checkout_group_id, today)
            # INCREMENT COUPON USAGE ONCE
            if coupon:
                coupon.used_count += 1
                coupon.save(update_fields=['used_count'])
            # =================================
            # CLEAR CART AFTER SUCCESS
            # =================================

            request.session['cart'] = {}
            request.session.pop('checkout_gift_card_id', None)
            request.session.pop('checkout_gift_card_amount', None)
            request.session.pop('checkout_coupon_code', None)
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



def shop(request, category_slug=None):
    today = timezone.localdate()
    today_name = today.strftime('%A')
    selected_category = get_object_or_404(Category_db, slug=category_slug, is_active=True) if category_slug else None
    selected_subcategory = request.GET.get('subcategory')
    selected_brand = request.GET.get('brand')
    selected_price = request.GET.get('price')
    selected_discount = request.GET.get('discount')

    # COMMON OFFERS - FETCH ONCE
    valid_discounts = list(Discount.objects.filter(
        is_active=True, valid_from__lte=today, valid_till__gte=today
    ).prefetch_related('products', 'services'))
    valid_banners = list(Banner_db.objects.filter(
        status='approved',  
        start_date__lte=today, end_date__gte=today
    ).prefetch_related('products', 'services'))

    products = Product.objects.filter(status='active', product_type='physical', stock__gt=0)

    if selected_category:
        products = products.filter(category=selected_category)
    if selected_subcategory:
        products = products.filter(subcategory_id=selected_subcategory)
    if selected_brand:
        products = products.filter(brand=selected_brand)

    price_filters = {
        '0-500': {'price__lt': 500},
        '500-1000': {'price__gte': 500, 'price__lte': 1000},
        '1000-5000': {'price__gt': 1000, 'price__lte': 5000},
        '5000-10000': {'price__gt': 5000, 'price__lte': 10000},
        '10000+': {'price__gt': 10000},
    }
    if selected_price in price_filters:
        products = products.filter(**price_filters[selected_price])

    # DISCOUNT FILTER
    if selected_discount == 'discounted':
        discounted_ids = set()
        for discount in valid_discounts:
            days = discount.get_valid_days_list()
            if not days or today_name.lower() in [d.lower() for d in days]:
                discounted_ids.update(discount.products.all().values_list('id', flat=True))
        for banner in valid_banners:
            discounted_ids.update(banner.products.all().values_list('id', flat=True))
        products = products.filter(id__in=discounted_ids)

    products = products.select_related('category', 'subcategory', 'vendor', 'unit').order_by('-created_at')
    products = attach_latest_offers(products, 'product', today, today_name, valid_discounts, valid_banners)

    # PRODUCT CATEGORIES
    product_categories = Category_db.objects.filter(
        is_active=True, image__isnull=False
    ).exclude(image='').exclude(name__iexact='All Products').distinct().order_by('?')[:10]

    # AVAILABLE BRANDS
    brands = Product.objects.filter(
        status='active', product_type='physical', stock__gt=0
    ).exclude(brand='').values_list('brand', flat=True).distinct().order_by('brand')

    # COMPARE PRODUCTS
    show_compare_modal = request.session.pop('show_compare_modal', False)
    compare_ids = request.session.get('compare_products', [])
    compare_order = {product_id: index for index, product_id in enumerate(compare_ids)}
    compare_products = sorted(
        Product.objects.filter(pk__in=compare_ids).select_related(
            'category', 'subcategory', 'vendor', 'unit'
        ),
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
    today = timezone.localdate()
    today_name = today.strftime('%A')

    products = Product.objects.none()
    services = Service_db.objects.none()
    categories = Category_db.objects.none()

    if search_query:
        # COMMON OFFERS - FETCH ONCE
        valid_discounts = list(
            Discount.objects.filter(
                is_active=True,
                valid_from__lte=today,
                valid_till__gte=today
            ).prefetch_related('products', 'services')
        )
        valid_banners = list(
            Banner_db.objects.filter(
                status='approved',
                 
                start_date__lte=today,
                end_date__gte=today
            ).prefetch_related('products', 'services')
        )

        products = Product.objects.filter(
            status='active',
            product_type='physical',
            stock__gt=0
        ).filter(
            Q(name__icontains=search_query) |
            Q(brand__icontains=search_query) |
            Q(category__name__icontains=search_query) |
            Q(subcategory__name__icontains=search_query)
        ).select_related(
            'category', 'subcategory', 'vendor', 'unit'
        ).distinct()

        services = Service_db.objects.filter(
            status='active',
            name__icontains=search_query
        ).select_related('service_category', 'vendor')

        categories = Category_db.objects.filter(
            is_active=True,
            name__icontains=search_query
        )

        products = attach_latest_offers(
            products, 'product', today, today_name,
            valid_discounts, valid_banners
        )
        services = attach_latest_offers(
            services, 'service', today, today_name,
            valid_discounts, valid_banners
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

def services_page(request, category_slug=None):
    today = timezone.localdate()
    today_name = today.strftime('%A')

    # COMMON OFFERS
    valid_discounts = list(Discount.objects.filter(
        is_active=True, valid_from__lte=today, valid_till__gte=today
    ).prefetch_related('services'))
    valid_banners = list(Banner_db.objects.filter(
        status='approved',  
        start_date__lte=today, end_date__gte=today
    ).prefetch_related('services'))

    services = Service_db.objects.filter(status='active').select_related(
        'service_category', 'vendor'
    ).order_by('-created_at')

    service_categories = ServiceCategory_db.objects.filter(
        is_active=True
    ).order_by('order', 'name')

    # CATEGORY FILTER
    category_slug = request.GET.get('category') or category_slug
    selected_category = None
    if category_slug:
        services = services.filter(service_category__slug=category_slug)
        selected_category = service_categories.filter(slug=category_slug).first()

    # PRICE FILTER
    price_filters = {
        '0-500': {'price__lt': 500},
        '500-1000': {'price__gte': 500, 'price__lte': 1000},
        '1000-5000': {'price__gte': 1000, 'price__lte': 5000},
        '5000+': {'price__gt': 5000},
    }
    price = request.GET.get('price')
    if price in price_filters:
        services = services.filter(**price_filters[price])

    # SERVICE TYPE FILTER
    service_type = request.GET.get('service_type')
    if service_type in ['home', 'online']:
        services = services.filter(is_home_service=(service_type == 'home'))

    services = attach_latest_offers(
        services, 'service', today, today_name,
        valid_discounts, valid_banners
    )

    # SERVICE COMPARISON
    compare_service_ids = request.session.get('compare_services', [])
    compare_order = {sid: i for i, sid in enumerate(compare_service_ids)}
    compare_services = list(
        Service_db.objects.filter(
            id__in=compare_service_ids, status='active'
        ).select_related(
            'service_category', 'vendor'
        ).prefetch_related('images', 'packages__points')
    )
    compare_services.sort(key=lambda service: compare_order[service.id])

    show_service_compare_modal = request.session.pop(
        'show_service_compare_modal', False
    )

    return render(request, 'services.html', {
        'services': services,
        'service_categories': service_categories,
        'selected_category': selected_category,
        'compare_services': compare_services,
        'show_service_compare_modal': show_service_compare_modal,
    })

def product_detail(request, slug):
    today = timezone.localdate()
    today_name = today.strftime('%A')

    product = get_object_or_404(
        Product.objects.select_related('category', 'subcategory', 'vendor', 'unit').prefetch_related('images'),
        slug=slug, status__in=['active', 'out_of_stock']
    )

    # RELATED PRODUCTS
    related_products = Product.objects.filter(
        category=product.category, status='active', product_type='physical', stock__gt=0
    ).exclude(pk=product.pk).select_related('category', 'vendor', 'unit').order_by('-created_at')[:12] if product.category else Product.objects.none()

    # COMMON OFFERS
    valid_discounts = list(Discount.objects.filter(
        is_active=True, valid_from__lte=today, valid_till__gte=today
    ).prefetch_related('products'))
    valid_banners = list(Banner_db.objects.filter(
        status='approved', start_date__lte=today, end_date__gte=today
    ).prefetch_related('products'))

    product = attach_latest_offers([product], 'product', today, today_name, valid_discounts, valid_banners)[0]
    related_products = attach_latest_offers(related_products, 'product', today, today_name, valid_discounts, valid_banners)

    # APPLY SELECTED OFFER
    selected_offers = request.session.get('selected_product_offers', {})
    selected = selected_offers.pop(str(product.id), None)

    if selected:
        source, offer_id = selected.get('source'), selected.get('id')
        offer = (
            Banner_db.objects.filter(id=offer_id, products=product, status='approved', start_date__lte=today, end_date__gte=today).first()
            if source == 'banner' else
            Discount.objects.filter(id=offer_id, products=product, is_active=True, valid_from__lte=today, valid_till__gte=today).filter(
                Q(valid_days='') | Q(valid_days__icontains=today_name)
            ).first() if source == 'discount' else None
        )

        if offer:
            if source == 'banner':
                value, offer_type, name = offer.offer_amount, offer.offer_type, offer.title
                amount = product.price * value / 100 if offer_type == 'percentage' else value
            else:
                result = offer.calculate_discount(product.price)
                amount, offer_type, value, name = result['discount_amount'], offer.discount_type, offer.value, offer.name

            product.offer_source, product.offer_id, product.offer_name = source, offer.id, name
            product.offer_discount_amount = min(amount, product.price)
            product.offer_final_price = product.price - product.offer_discount_amount
            product.offer_badge = f'{value:.0f}%' if offer_type == 'percentage' else f'₹{value:.0f}'
            product.original_price = product.price
            product.discount_amount = product.offer_discount_amount
            product.final_price = product.offer_final_price

    request.session['selected_product_offers'] = selected_offers

    # AVAILABLE OFFERS
    available_discounts = product.standalone_discounts.filter(
        is_active=True, valid_from__lte=today, valid_till__gte=today
    ).filter(Q(valid_days='') | Q(valid_days__icontains=today_name))

    # REVIEWS & STATISTICS
    published_reviews = product.reviews.filter(status='published').select_related('customer').order_by('-created_at')
    review_stats = published_reviews.aggregate(
        average_rating=Avg('rating'), total_reviews=Count('id'),
        recommended_count=Count('id', filter=Q(is_recommended=True)),
        **{f'star_{star}': Count('id', filter=Q(rating=star)) for star in range(1, 6)}
    )

    total_reviews = review_stats['total_reviews'] or 0
    recommended_count = review_stats['recommended_count'] or 0
    rating_breakdown = [
        {'star': star, 'count': review_stats[f'star_{star}'],
         'percentage': round(review_stats[f'star_{star}'] / total_reviews * 100) if total_reviews else 0}
        for star in range(5, 0, -1)
    ]

    context = {
        'product': product,
        'product_images': product.images.all(),
        'related_products': related_products,
        'available_discounts': available_discounts,
        'published_reviews': published_reviews,
        'average_rating': round(review_stats['average_rating'] or 0, 1),
        'total_reviews': total_reviews,
        'rating_breakdown': rating_breakdown,
        'recommended_count': recommended_count,
        'recommended_percentage': round(recommended_count / total_reviews * 100, 1) if total_reviews else 0,
    }
    return render(request, 'product_details.html', context)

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
    today = timezone.localdate()
    today_name = today.strftime('%A')

    service = get_object_or_404(
        Service_db.objects.select_related('service_category', 'vendor').prefetch_related(
            'images', 'service_locations',
            Prefetch('packages', queryset=ServicePackage.objects.prefetch_related('points'))
        ), slug=slug, status='active'
    )

    related_services = Service_db.objects.filter(
        service_category=service.service_category, status='active'
    ).exclude(pk=service.pk).select_related(
        'service_category', 'vendor'
    ).prefetch_related('images').order_by('-created_at')[:12] if service.service_category else Service_db.objects.none()

    valid_discounts = list(Discount.objects.filter(
        is_active=True, valid_from__lte=today, valid_till__gte=today
    ).prefetch_related('services'))
    valid_banners = list(Banner_db.objects.filter(
        status='approved', start_date__lte=today, end_date__gte=today
    ).prefetch_related('services'))

    related_services = attach_latest_offers(
        related_services, 'service', today, today_name,
        valid_discounts, valid_banners
    )

    customer_id = request.session.get('customer_id')
    saved_addresses = CustomerAddress_db.objects.filter(
        customer_id=customer_id
    ).order_by('-id') if customer_id else []

    is_online_service = service.service_mode == 'online'
    offers_home_service = not is_online_service and service.location_type in ['customer_home', 'both']
    offers_provider_location = not is_online_service and service.location_type in ['vendor_shop', 'both']

    # SELECTED OFFER FROM SESSION
    selected_offer = request.session.get('selected_service_offers', {}).get(service.slug, {})
    offer_source = selected_offer.get('source', '')
    offer_id = str(selected_offer.get('id', ''))
    service_discount = service_banner = None

    service_discounts = list(Discount.objects.filter(
        services=service, selected_packages__service=service,
        is_active=True, valid_from__lte=today, valid_till__gte=today
    ).prefetch_related('selected_packages').distinct().order_by('-created_at'))

    valid_discounts = [
        d for d in service_discounts
        if not d.get_valid_days_list() or today_name.lower() in [
            day.lower() for day in d.get_valid_days_list()
        ]
    ]

    if offer_source == 'banner' and offer_id.isdigit():
        service_banner = Banner_db.objects.filter(
            id=offer_id, services=service, selected_packages__service=service,
            status='approved', start_date__lte=today, end_date__gte=today
        ).prefetch_related('selected_packages').distinct().first()

    elif offer_source == 'discount' and offer_id.isdigit():
        service_discount = next(
            (d for d in valid_discounts if str(d.id) == offer_id), None
        )

    # FALLBACK TO LATEST VALID DISCOUNT
    if not service_banner and not service_discount:
        service_discount = valid_discounts[0] if valid_discounts else None

    valid_discounts = [service_discount] if service_discount else []

    selected_banner_package_ids = {
        p.id for p in service_banner.selected_packages.all()
    } if service_banner else set()

    package_discount_map = {
        p.id: discount
        for discount in valid_discounts
        for p in discount.selected_packages.all()
    }

    packages = list(service.packages.all())

    for package in packages:
        package.discount_amount = Decimal('0.00')
        package.discount_type = ''
        package.discount_value = Decimal('0.00')
        package.offer_source = ''
        package.offer_id = ''

        if service_banner and package.id in selected_banner_package_ids:
            amount = service_banner.offer_amount
            discount = package.amount * amount / Decimal('100') if service_banner.offer_type == 'percentage' else amount
            package.discount_amount = min(discount, package.amount)
            package.discount_type = service_banner.offer_type
            package.discount_value = amount
            package.offer_source = 'banner'
            package.offer_id = service_banner.id

        elif not service_banner and package.id in package_discount_map:
            discount = package_discount_map[package.id]
            package.discount_amount = discount.calculate_discount(package.amount)['discount_amount']
            package.discount_type = discount.discount_type
            package.discount_value = discount.value
            package.offer_source = 'discount'
            package.offer_id = discount.id

        package.final_price = package.amount - package.discount_amount
    # REVIEWS & STATISTICS
    published_reviews = service.reviews.filter(
        status='published'
    ).select_related('customer').order_by('-created_at')

    review_stats = published_reviews.aggregate(
        average_rating=Avg('rating'),
        total_reviews=Count('id'),
        recommended_count=Count('id', filter=Q(is_recommended=True)),
        **{
            f'star_{star}': Count('id', filter=Q(rating=star))
            for star in range(1, 6)
        }
    )

    total_reviews = review_stats['total_reviews'] or 0
    recommended_count = review_stats['recommended_count'] or 0

    rating_breakdown = [
        {
            'star': star,
            'count': review_stats[f'star_{star}'],
            'percentage': round(
                review_stats[f'star_{star}'] / total_reviews * 100
            ) if total_reviews else 0
        }
        for star in range(5, 0, -1)
    ]
    context = {
        'service': service,
        'service_images': service.images.all(),
        'service_packages': packages,
        'related_services': related_services,
        'is_customer_logged_in': bool(customer_id),
        'saved_addresses': saved_addresses,
        'service_discount': service_discount,
        'service_banner': service_banner,
        'offer_source': 'banner' if service_banner else 'discount' if service_discount else '',
        'offer_id': service_banner.id if service_banner else service_discount.id if service_discount else '',
        'service_locations': service.service_locations.all(),
        'is_online_service': is_online_service,
        'offers_home_service': offers_home_service,
        'offers_provider_location': offers_provider_location,
        'offers_both_locations': offers_home_service and offers_provider_location,
                'published_reviews': published_reviews,
        'average_rating': round(review_stats['average_rating'] or 0, 1),
        'total_reviews': total_reviews,
        'rating_breakdown': rating_breakdown,
        'recommended_count': recommended_count,
        'recommended_percentage': round(
            recommended_count / total_reviews * 100, 1
        ) if total_reviews else 0,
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


    # 7. APPLY PACKAGE-SPECIFIC SERVICE OFFER
    from decimal import Decimal

    discount_amount = Decimal('0.00')
    selected_discount = None
    selected_banner = None
    booking_today = timezone.localdate()
    offer_source = request.POST.get('offer_source', '').strip()
    offer_id = request.POST.get('offer_id', '').strip()
    booking_day = booking_today.strftime('%A').lower()

    if offer_source or offer_id:
        if not offer_id.isdigit() or offer_source not in ['banner', 'discount']:
            return JsonResponse({
                'success': False,
                'message': 'Invalid offer selected.'
            }, status=400)

        if offer_source == 'banner':
            selected_banner = Banner_db.objects.filter(
                id=offer_id,
                services=service,
                selected_packages=selected_package,
                status='approved',
                 
                start_date__lte=booking_today,
                end_date__gte=booking_today
            ).distinct().first()

            if not selected_banner:
                return JsonResponse({
                    'success': False,
                    'message': 'This banner offer is not applicable to the selected package or is no longer available.'
                }, status=400)

            amount = selected_banner.offer_amount
            discount_amount = (
                package_price * amount / Decimal('100')
                if selected_banner.offer_type == 'percentage' else amount
            )
            discount_amount = min(discount_amount, package_price)

        else:
            selected_discount = Discount.objects.filter(
                id=offer_id, services=service,
                selected_packages=selected_package,
                is_active=True, valid_from__lte=booking_today,
                valid_till__gte=booking_today
            ).distinct().first()

            if not selected_discount:
                return JsonResponse({
                    'success': False,
                    'message': 'This discount is not applicable to the selected package.'
                }, status=400)

            valid_days = selected_discount.get_valid_days_list()
            if valid_days and booking_day not in [day.lower() for day in valid_days]:
                return JsonResponse({
                    'success': False,
                    'message': 'Selected discount is not valid today.'
                }, status=400)

            discount_amount = selected_discount.calculate_discount(package_price)['discount_amount']

    else:
        applicable_discounts = Discount.objects.filter(
            services=service, selected_packages=selected_package,
            is_active=True, valid_from__lte=booking_today,
            valid_till__gte=booking_today
        ).distinct().order_by('-created_at')

        for discount in applicable_discounts:
            valid_days = discount.get_valid_days_list()
            if not valid_days or booking_day in [day.lower() for day in valid_days]:
                selected_discount = discount
                break

        if selected_discount:
            discount_amount = selected_discount.calculate_discount(package_price)['discount_amount']

    booking_amount = package_price - discount_amount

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
    # 12. SEND BOOKING NOTIFICATION

    if service.vendor_id:
        create_notification(
            service.vendor,
            title='New Service Booking',
            message=f'A new booking #{booking.booking_id} has been made for {service.name}.',
            category='booking',
            target_url=reverse(
                'vendor_booking_detail',
                kwargs={'booking_id': booking.booking_id}
            ),
            recipient_field='recipient_vendor'
        )

    admin_users = list(User.objects.filter(
        is_staff=True,
        is_active=True
    ))

    create_notification(
        admin_users,
        title='New Vendor Service Booking' if service.vendor_id else 'New Admin Service Booking',
        message=f'A new booking #{booking.booking_id} has been made for {service.name}.',
        category='booking',
        target_url=reverse(
            'service_booking_detail',
            kwargs={'pk': booking.pk}
        ),
        recipient_field='recipient'
    )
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

    review = None
    if booking.service:
        review = Review.objects.filter(
            service=booking.service,
            customer_id=customer_id
        ).first()

    return render(request, 'service_booking_details.html', {
        'booking': booking,
        'status_history': status_history,
        'progress_updates': progress_updates,
        'review': review,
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

    reviews = Review.objects.filter(
        customer_id=customer_id,
        product__isnull=False
    )

    review_map = {review.product_id: review for review in reviews}

    for item in order_items:
        item.review = review_map.get(item.product_id) if item.product_id else None
        item.can_review = (
            order.order_status == 'delivered'
            and item.product_id is not None
        )

    reviewable_items = [
        item for item in order_items
        if item.product_id and not item.review and item.can_review
    ]

    reviewed_items = [
        item for item in order_items
        if item.product_id and item.review
    ]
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
        'reviewable_items': reviewable_items,
        'reviewed_items': reviewed_items,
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
def submit_order_reviews(request, order_id):
    customer_id = request.session.get('customer_id')
    order = get_object_or_404(
        Order_db, order_id=order_id,
        customer_id=customer_id, order_status='delivered'
    )

    saved = 0
    for item in order.items.filter(product__isnull=False):
        rating = request.POST.get(f'rating_{item.id}')
        title = request.POST.get(f'title_{item.id}', '').strip()
        body = request.POST.get(f'body_{item.id}', '').strip()

        if not rating or not body:
            continue

        try:
            rating = int(rating)
        except (ValueError, TypeError):
            continue

        if rating not in range(1, 6):
            continue
        review, created = Review.objects.get_or_create(
            product=item.product,
            customer_id=customer_id,
            defaults={
                'rating': rating,
                'title': title,
                'body': body,
                'status': 'pending',
            }
        )

        if created:
            if item.product.vendor_id:
                create_notification(
                    item.product.vendor,
                    title='New Product Review',
                    message=f'A new {rating}-star review has been submitted for {item.product.name}.',
                    category='review',
                    target_url=reverse('vendor_reviews'),
                    recipient_field='recipient_vendor'
                )

            admin_users = list(User.objects.filter(
                is_staff=True,
                is_active=True
            ))

            create_notification(
                admin_users,
                title='New Product Review',
                message=f'A new {rating}-star review has been submitted for {item.product.name}.',
                category='review',
                target_url=reverse('reviews_list'),
                recipient_field='recipient'
            )

        saved += int(created)
    if saved:
        messages.success(request, f'{saved} product review(s) submitted successfully.')
    else:
        messages.warning(request, 'No new reviews submitted.')

    return redirect('order_details', order_id=order.order_id)

@customer_login_required
@require_POST
def submit_service_review(request, booking_id):
    customer_id = request.session.get('customer_id')

    booking = get_object_or_404(
        ServiceBooking_db,
        booking_id=booking_id,
        customer_id=customer_id,
        booking_status='completed'
    )

    if not booking.service:
        messages.error(request, 'Service not available.')
        return redirect('service_booking_details', booking_id=booking.booking_id)

    rating = request.POST.get('rating')
    title = request.POST.get('title', '').strip()
    body = request.POST.get('body', '').strip()

    try:
        rating = int(rating)
    except (ValueError, TypeError):
        rating = 0

    if rating not in range(1, 6) or not body:
        messages.warning(request, 'Please provide a valid rating and review.')
        return redirect('service_booking_details', booking_id=booking.booking_id)

    review, created = Review.objects.get_or_create(
        service=booking.service,
        customer_id=customer_id,
        defaults={
            'rating': rating,
            'title': title,
            'body': body,
            'status': 'pending',
        }
    )

    if created:
        if booking.vendor_id:
            create_notification(
                booking.vendor,
                title='New Service Review',
                message=f'A new {rating}-star review has been submitted for {booking.service_name}.',
                category='review',
                target_url=reverse('vendor_reviews'),
                recipient_field='recipient_vendor'
            )

        admin_users = list(User.objects.filter(
            is_staff=True,
            is_active=True
        ))

        create_notification(
            admin_users,
            title='New Service Review',
            message=f'A new {rating}-star review has been submitted for {booking.service_name}.',
            category='review',
            target_url=reverse('reviews_list'),
            recipient_field='recipient'
        )

        messages.success(request, 'Service review submitted successfully.')
    else:
        messages.warning(request, 'You have already reviewed this service.')

    return redirect('service_booking_details', booking_id=booking.booking_id)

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
            messages.error(request, "This order cannot be cancelled at its current status.")
            return redirect('order_details', order_id=order_id)

        if order.shipping_status in ['dispatched', 'in_transit', 'out_for_delivery', 'delivered']:
            messages.error(request, "This order has already entered shipping.")
            return redirect('order_details', order_id=order_id)

        old_status = order.order_status
        order.order_status = 'cancelled'
        order.cancelled_at = timezone.now()
        order.cancellation_reason = reason
        order.save(update_fields=['order_status', 'cancelled_at', 'cancellation_reason', 'updated_at'])

        OrderStatusHistory_db.objects.create(
            order=order, old_status=old_status, new_status='cancelled',
            changed_by=None, note=f"Cancelled by customer. Reason: {reason}"
        )

        order_items = list(order.items.select_related('product', 'vendor').all())
        admin_items = [item for item in order_items if item.is_admin_product()]
        vendor_ids = {item.vendor_id for item in order_items if item.vendor_id}
        refund_created = False

        if order.payment_status == 'paid':
            if admin_items:
                refund_amount = sum((item.line_total for item in admin_items), Decimal('0.00'))
                _, refund_created = OrderRefundRequest_db.objects.get_or_create(
                    order=order, vendor=None,
                    defaults={
                        'refund_amount': refund_amount,
                        'request_status': 'pending',
                        'refund_status': 'pending',
                        'refund_requested': True,
                        'request_note': f"Automatic Admin refund request. Customer cancellation reason: {reason}",
                    }
                )

            for vendor_id in vendor_ids:
                vendor_items = [item for item in order_items if item.vendor_id == vendor_id and not item.is_admin_product()]
                if vendor_items:
                    refund_amount = sum((item.line_total for item in vendor_items), Decimal('0.00'))
                    OrderRefundRequest_db.objects.get_or_create(
                        order=order, vendor_id=vendor_id, sales_return=None,
                        defaults={
                            'refund_amount': refund_amount,
                            'request_status': 'pending',
                            'refund_status': 'pending',
                            'refund_requested': False,
                            'request_note': f"Customer cancellation refund request. Reason: {reason}",
                        }
                    )

    # ADMIN NOTIFICATION
    admin_users = list(User.objects.filter(is_staff=True, is_active=True))
    create_notification(
        admin_users,
        title='Order Cancelled - Refund Requested' if refund_created else 'Order Cancelled by Customer',
        message=f'Order #{order.order_id} was cancelled by the customer. '
                f'{"Admin refund request created. " if refund_created else ""}Reason: {reason}',
        category='order',
        target_url=reverse('order_detail', kwargs={'id': order.id}),
        recipient_field='recipient'
    )

    # VENDOR NOTIFICATIONS
    for vendor in Vendor_db.objects.filter(id__in=vendor_ids):
        create_notification(
            vendor,
            title='Customer Order Cancelled',
            message=f'Order #{order.order_id} was cancelled by the customer. Reason: {reason}',
            category='order',
            target_url=reverse('vendor_order_detailss', kwargs={'order_id': str(order.order_id)}),
            recipient_field='recipient_vendor'
        )

    messages.success(request, "Your order has been cancelled successfully.")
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
            OrderItem_db.objects.select_for_update(of=('self',)).select_related('order', 'product', 'vendor'),
            id=item_id, order__customer_id=customer_id
        )
        order = order_item.order

        if order.order_status != 'delivered' and order.shipping_status != 'delivered':
            messages.error(request, "Only delivered products can be returned.")
            return redirect('order_details', order_id=order.order_id)

        existing_qty = SalesReturnItem.objects.filter(
            order_item=order_item,
            sales_return__return_status__in=['pending', 'accepted', 'received']
        ).aggregate(total_qty=Sum('quantity'))['total_qty'] or 0

        remaining_qty = order_item.quantity - existing_qty

        if remaining_qty <= 0:
            messages.error(request, "This product has already been returned or has an active return request.")
            return redirect('order_details', order_id=order.order_id)

        requested_qty = order_item.quantity
        if requested_qty > remaining_qty:
            messages.error(request, f"Only {remaining_qty} quantity is eligible for return.")
            return redirect('order_details', order_id=order.order_id)

        sales_return = SalesReturn.objects.create(
            customer=order.customer, order=order, vendor=order_item.vendor,
            date=timezone.localdate(), reference=order.order_id,
            return_reason=reason, return_status='pending', payment_status='unpaid'
        )

        SalesReturnItem.objects.create(
            sales_return=sales_return, order_item=order_item,
            product=order_item.product, product_name=order_item.product_name,
            product_image=order_item.product_image, unit_price=order_item.unit_price,
            quantity=order_item.quantity, discount_amount=order_item.discount_amount,
            tax_percent=0, line_total=order_item.line_total
        )
        sales_return.recalculate_totals()

    # ADMIN NOTIFICATION
    admin_users = list(User.objects.filter(is_staff=True, is_active=True))

    admin_return_url = (
        reverse('admin_vendor_sales_returns')
        if order_item.vendor_id
        else reverse('sales_return_list')
    )

    create_notification(
        admin_users,
        title='New Product Return Request',
        message=f'Return request received for {order_item.product_name}. Order: {order.order_id}. Reason: {reason}',
        category='refund',
        target_url=admin_return_url,
        recipient_field='recipient'
    )

    # VENDOR NOTIFICATION
    if order_item.vendor_id:
        create_notification(
            order_item.vendor,
            title='New Product Return Request',
            message=f'Return request received for {order_item.product_name}. Order: {order.order_id}. Reason: {reason}',
            category='refund',
            target_url=reverse('vendor_sales_returns'),
            recipient_field='recipient_vendor'
        )

    messages.success(request, "Your product return request has been submitted successfully.")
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
    selected_offers = {}
    selected_service_offers = {}

    for item in items:
        price_data = discount.calculate_discount(item.price)
        item.original_price = price_data['original_price']
        item.discount_amount = price_data['discount_amount']
        item.final_price = price_data['final_price']
        item.offer_source = 'discount'
        item.offer_id = discount.id

        if item_type == 'product':
            selected_offers[str(item.id)] = {
                'source': 'discount',
                'id': discount.id
            }
        elif item_type == 'service':
            selected_service_offers[item.slug] = {
                'source': 'discount',
                'id': discount.id
            }

    if item_type == 'product':
        request.session['selected_product_offers'] = selected_offers
    else:
        request.session['selected_service_offers'] = selected_service_offers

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

def banner_discount_items(request, banner_id):
    today = timezone.localdate()
    banner = Banner_db.objects.filter(
        id=banner_id,
        status='approved',
        start_date__lte=today,
        end_date__gte=today
    ).first()

    if not banner:
        return render(request, 'discount_items.html', {'banner_unavailable': True})

    products = banner.products.filter(status='active', stock__gt=0, product_type='physical')
    services = banner.services.filter(status='active')

    selected_offers = {}
    selected_service_offers = {}

    def apply_discount(item, item_type):
        discount = item.price * banner.offer_amount / 100 if banner.offer_type == 'percentage' else banner.offer_amount
        item.original_price, item.item_type = item.price, item_type
        item.discount_amount = min(discount, item.price)
        item.final_price = item.price - item.discount_amount
        item.offer_source = 'banner'
        item.offer_id = banner.id

        if item_type == 'product':
            selected_offers[str(item.id)] = {
                'source': 'banner',
                'id': banner.id
            }
        else:
            selected_service_offers[item.slug] = {
                'source': 'banner',
                'id': banner.id
            }
        return item

    items = [apply_discount(p, 'product') for p in products] + [apply_discount(s, 'service') for s in services]

    request.session['selected_product_offers'] = selected_offers
    request.session['selected_service_offers'] = selected_service_offers

    return render(request, 'discount_items.html', {
        'banner': banner,
        'items': items,
        'is_banner_details': True,
        'product_count': products.count(),
        'service_count': services.count(),
    })

def collection_items(request, collection_id):
    today = timezone.localdate()
    today_name = today.strftime('%A')

    collection = get_object_or_404(
        Collection_db.objects.filter(
            id=collection_id, created_by='admin',
            vendor__isnull=True, status='show'
        ).filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)
        )
    )

    items = list(collection.products.filter(
        status='active', stock__gt=0, product_type='physical'
    ).select_related('category', 'subcategory', 'unit', 'vendor'))

    items = attach_latest_offers(items, 'product', today, today_name)

    return render(request, 'collection_items.html', {
        'collection': collection,
        'items': items,
        'item_type': 'product',
    })

