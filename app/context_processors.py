from .models import *
from django.db.models import Sum, Count, Prefetch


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

