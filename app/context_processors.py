from .models import *
from django.db.models import Sum, Count, Prefetch, Q
from django.utils import timezone

def header_categories(request):

    # TOP 4 PRODUCT CATEGORIES
    product_categories = Category_db.objects.filter(
        is_active=True
    ).annotate(
        total_orders=Sum(
            'products__order_items__quantity'
        )
    ).filter(
        total_orders__gt=0
    ).order_by(
        '-total_orders',
        'name'
    ).prefetch_related(
        Prefetch(
            'subcategories',
            queryset=SubCategory_db.objects.filter(
                is_active=True
            ).order_by('name')
        )
    )[:4]


    # TOP 2 SERVICE CATEGORIES
    service_categories = ServiceCategory_db.objects.filter(
        is_active=True
    ).annotate(
        total_bookings=Count(
            'services__bookings'
        )
    ).filter(
        total_bookings__gt=0
    ).order_by(
        '-total_bookings',
        'name'
    )[:2]


    return {
        'header_categories': product_categories,
        'header_service_categories': service_categories,
    }

def wishlist_count(request):
    product_ids = request.session.get('wishlist_products', [])
    service_ids = request.session.get('wishlist_services', [])

    return {
        'wishlist_count': len(set(product_ids)) + len(set(service_ids))
    }


def cart_count(request):

    cart_data = request.session.get('cart', {})
    product_cart = cart_data.get('products', {})

    cart_items = []
    cart_total = 0
    total_quantity = 0

    for product_id, quantity in product_cart.items():

        try:
            product = Product.objects.get(
                id=product_id,
                status='active'
            )

            subtotal = product.price * quantity
            cart_total += subtotal
            total_quantity += quantity

            cart_items.append({
                'product': product,
                'quantity': int(quantity),
                'subtotal': subtotal,
            })

        except Product.DoesNotExist:
            continue

    return {
        'cart_count': total_quantity,
        'header_cart_items': cart_items,
        'header_cart_total': cart_total,
    }

def admin_notifications(request):
    data = {
        'admin_notifications': [],
        'admin_unread_count': 0,
        'vendor_notifications': [],
        'vendor_unread_count': 0,
        'customer_notifications': [],
        'customer_unread_count': 0,
    }

    if request.user.is_authenticated:
        qs = Notification_db.objects.filter(recipient=request.user)
        data['admin_notifications'] = qs[:10]
        data['admin_unread_count'] = qs.filter(is_read=False).count()

    vendor_id = request.session.get('vendor_id')
    if vendor_id:
        qs = Notification_db.objects.filter(recipient_vendor_id=vendor_id)
        data['vendor_notifications'] = qs[:10]
        data['vendor_unread_count'] = qs.filter(is_read=False).count()

    customer_id = request.session.get('customer_id')
    if customer_id:
        qs = Notification_db.objects.filter(recipient_customer_id=customer_id)
        data['customer_notifications'] = qs[:10]
        data['customer_unread_count'] = qs.filter(is_read=False).count()

    return data
def vendor_latest_notifications(request):
    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return {
            'vendor_latest_notifications': [],
            'vendor_unread_count': 0
        }

    notifications = Notification_db.objects.filter(
        recipient_vendor_id=vendor_id,
        is_read=False
    ).order_by('-created_at')

    return {
        'vendor_latest_notifications': notifications[:6],
        'vendor_unread_count': notifications.count()
    }

def admin_latest_notifications(request):
    if not request.user.is_authenticated:
        return {'admin_latest_notifications': [], 'admin_unread_count': 0}

    notifications = Notification_db.objects.filter(
        recipient=request.user, is_read=False
    ).order_by('-created_at')

    return {
        'admin_latest_notifications': notifications[:6],
        'admin_unread_count': notifications.count()
    }
def latest_discount_offer(request):
    today = timezone.localdate()
    today_name = today.strftime('%A')

    latest_offer = Discount.objects.filter(
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    ).filter(
        Q(valid_days='') | Q(valid_days__icontains=today_name),
        products__isnull=False
    ).order_by('-created_at', '-id').distinct().first()

    return {
        'latest_offer': latest_offer,
        'header_admin': AdminUser_db.objects.first()
    }