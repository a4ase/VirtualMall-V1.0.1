from functools import wraps
from django.contrib import messages
from app.models import *
from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.db import transaction, IntegrityError
from django.utils import timezone
from collections import defaultdict
from datetime import date, timedelta, datetime
from django.views.decorators.http import require_POST
from django.shortcuts import render
from django.db.models import Sum, Count, Q, Max,Value,Avg,CharField
from decimal import Decimal, InvalidOperation
from django.db.models.functions import Coalesce
import json
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models.functions import TruncMonth
from django.utils.text import slugify
from django.utils.dateparse import parse_date
from django.db.models.functions import Cast
from io import BytesIO
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from django.db.models import Q, CharField, Exists, OuterRef, F
from PIL import Image
from openpyxl.utils import get_column_letter
 
def get_vendor(request):
    try:
        return Vendor_db.objects.get(id=request.session.get('vendor_id'), is_active=True)
    except Vendor_db.DoesNotExist:
        return None
from django.db.models.functions import Coalesce

def vendor_login_required(view_func):
     @wraps(view_func)
     def wrapper(request, *args, **kwargs):
         vendor = get_vendor(request)
         if not vendor:
             messages.error(request, "Please log in to access your vendor dashboard.")
             return redirect('vendor_login')
         request.vendor = vendor 
         return view_func(request, *args, **kwargs)
     return wrapper


# ------------LOGIN---------------------------


def vendor_login(request):
    if get_vendor(request):
        return redirect('vendor_dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        remember = request.POST.get('remember_me')
        try:
            vendor = Vendor_db.objects.get(username=username, password=password)
            if not vendor.is_active:
                messages.error(request, "Account deactivated. Contact support.")
            elif vendor.is_subscription_expired():
                messages.error(request, "Subscription expired. Please renew.")
            else:
                request.session['vendor_id']       = vendor.id
                request.session['vendor_name']     = vendor.name
                request.session['vendor_username'] = vendor.username
                request.session.set_expiry(60 * 60 * 24 * 30 if remember else 0)
                return redirect('vendor_dashboard')
        except Vendor_db.DoesNotExist:
            messages.error(request, "Invalid username or password.")
    return render(request, 'vendor/vendor_login.html')

# -------------------------DASHBOARD------------------------------

@vendor_login_required
def vendor_dashboard(request):
    """Vendor Dashboard View"""
    vendor = request.vendor
    all_orders = Order_db.objects.filter(vendor=vendor)
    today = timezone.now().date()
    first_day_this_month = today.replace(day=1)
    first_day_last_month = (first_day_this_month - timedelta(days=1)).replace(day=1)
    total_orders = all_orders.count()   
    monthly_orders = all_orders.filter(
        created_at__date__gte=first_day_this_month).count()
    last_month_orders = all_orders.filter(
        created_at__date__gte=first_day_last_month,
        created_at__date__lt=first_day_this_month
    ).count()
    orders_growth = 0
    if last_month_orders > 0:
        orders_growth = round(((monthly_orders - last_month_orders) / last_month_orders) * 100, 1)
    total_revenue = all_orders.filter(
        payment_status='paid',
        order_status__in=['delivered', 'shipped', 'processing']
    ).aggregate(
        total=Coalesce(Sum('total_amount'), Value(Decimal('0.00')))
    )['total'] or Decimal('0.00')
    monthly_revenue = all_orders.filter(
        payment_status='paid',
        order_status__in=['delivered', 'shipped', 'processing'],
        created_at__date__gte=first_day_this_month
    ).aggregate(
        total=Coalesce(Sum('total_amount'), Value(Decimal('0.00')))
    )['total'] or Decimal('0.00')
    last_month_revenue = all_orders.filter(
        payment_status='paid',
        order_status__in=['delivered', 'shipped', 'processing'],
        created_at__date__gte=first_day_last_month,
        created_at__date__lt=first_day_this_month
    ).aggregate(
        total=Coalesce(Sum('total_amount'), Value(Decimal('0.00')))
    )['total'] or Decimal('0.00')
    revenue_growth = 0
    if last_month_revenue > 0:
        revenue_growth = round(((monthly_revenue - last_month_revenue) / last_month_revenue) * 100, 1)
    vendor_products = Product.objects.filter(vendor=vendor)
    total_products = vendor_products.filter(status='active').count()
    out_of_stock = vendor_products.filter(status='out_of_stock').count()
    top_products = vendor_products.annotate(
        sold_count=Coalesce(
            Sum('order_items__quantity', 
                filter=Q(order_items__order__payment_status='paid')
            ), 
            Value(0)
        )
    ).order_by('-sold_count')[:5]
    vendor_services = Service_db.objects.filter(vendor=vendor)
    total_services = vendor_services.count()
    top_services = vendor_services.order_by('-created_at')[:5]
    order_stats = {
        'pending': all_orders.filter(order_status='pending').count(),
        'confirmed': all_orders.filter(order_status='confirmed').count(),
        'processing': all_orders.filter(order_status='processing').count(),
        'shipped': all_orders.filter(order_status='shipped').count(),
        'delivered': all_orders.filter(order_status='delivered').count(),
        'cancelled': all_orders.filter(order_status='cancelled').count(),
    }
    total_status = sum(order_stats.values()) or 1
    pending_pct = round((order_stats['pending'] / total_status * 100))
    processing_pct = round((order_stats['processing'] / total_status * 100))
    shipped_pct = round((order_stats['shipped'] / total_status * 100))
    delivered_pct = round((order_stats['delivered'] / total_status * 100))
    try:
        wallet = VendorWallet.objects.get(vendor=vendor)
        wallet_balance = wallet.available_balance
    except VendorWallet.DoesNotExist:
        wallet_balance = Decimal('0.00')
    chart_dates = []
    chart_data = []
    for i in range(29, -1, -1):
        date = today - timedelta(days=i)
        daily_revenue = all_orders.filter(
            payment_status='paid',
            order_status__in=['delivered', 'shipped', 'processing'],
            created_at__date=date
        ).aggregate(
            total=Coalesce(Sum('total_amount'), Value(Decimal('0.00')))
        )['total'] or Decimal('0.00')
        
        chart_dates.append(date.strftime('%d %b'))
        chart_data.append(float(daily_revenue))
    recent_orders = all_orders.select_related('customer').order_by('-created_at')[:10]
    context = {
        'vendor': vendor,
        'page_title': 'Dashboard',
        'total_orders': total_orders,
        'monthly_orders': monthly_orders,
        'last_month_orders': last_month_orders,
        'orders_growth': orders_growth,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'last_month_revenue': last_month_revenue,
        'revenue_growth': revenue_growth,
        'total_products': total_products,
        'out_of_stock': out_of_stock,
        'top_products': top_products,
        'total_services': total_services,
        'top_services': top_services,
        'wallet_balance': wallet_balance,
        'order_stats': order_stats,
        'pending_pct': pending_pct,
        'processing_pct': processing_pct,
        'shipped_pct': shipped_pct,
        'delivered_pct': delivered_pct,
        'recent_orders': recent_orders,
        'chart_dates': json.dumps(chart_dates),
        'chart_data': json.dumps(chart_data),
    }
    return render(request, 'vendor/vendor_dashboard.html', context)

# ---------------LOGOUT----------------------------

def vendor_logout(request):
    request.session.flush()
    messages.success(request, "Logged out successfully.")
    return redirect('vendor_login')

# -----------INVOICES------------------------

@vendor_login_required
def vendor_invoices(request):
    try:
        vendor = request.vendor
    except AttributeError:
        vendor = Vendor_db.objects.get(username=request.user.username)
    invoices_queryset = Order_db.objects.filter(
        vendor=vendor
    ).select_related('customer').prefetch_related('items')
    invoice_status = request.GET.get('invoice_status', '')
    if invoice_status:
        invoices_queryset = invoices_queryset.filter(order_status=invoice_status)
    payment_status = request.GET.get('payment_status', '')
    if payment_status:
        invoices_queryset = invoices_queryset.filter(payment_status=payment_status)
    date_range = request.GET.get('date_range', '')
    today = timezone.now().date()
    if date_range == 'today':
        invoices_queryset = invoices_queryset.filter(created_at__date=today)
    elif date_range == 'this_week':
        week_start = today - timedelta(days=today.weekday())
        invoices_queryset = invoices_queryset.filter(created_at__date__gte=week_start)
    elif date_range == 'this_month':
        month_start = today.replace(day=1)
        invoices_queryset = invoices_queryset.filter(created_at__date__gte=month_start)
    elif date_range == 'last_30_days':
        invoices_queryset = invoices_queryset.filter(created_at__date__gte=today - timedelta(days=30))
    search = request.GET.get('search', '').strip()
    if search:
        invoices_queryset = invoices_queryset.filter(
            Q(order_number__icontains=search) |
            Q(order_id__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(customer__email__icontains=search)
        )
    sort_by = request.GET.get('sort', '-created_at')
    if sort_by in ['created_at', '-created_at', 'total_amount', '-total_amount', 'order_number']:
        invoices_queryset = invoices_queryset.order_by(sort_by)
    total_invoices = invoices_queryset.count()
    pending_invoices = invoices_queryset.filter(payment_status='unpaid').count()
    paid_invoices = invoices_queryset.filter(payment_status='paid').count()
    cancelled_invoices = invoices_queryset.filter(order_status='cancelled').count()
    total_pending_amount = invoices_queryset.filter(
        payment_status__in=['unpaid', 'partial', 'failed']
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    total_invoice_value = invoices_queryset.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0.00')
     # ================= EXCEL EXPORT =================

    if request.GET.get('export') == 'excel':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Vendor Invoices"

        # Headers
        worksheet.append([
            'Invoice Date',
            'Invoice Number',
            'Order ID',
            'Customer',
            'Total Amount',
            'Payment Status',
            'Invoice Status'
        ])

        # Export all filtered invoices (without pagination)
        for invoice in invoices_queryset:

            worksheet.append([
                invoice.created_at.strftime('%d-%m-%Y')
                if invoice.created_at else '',

                invoice.order_number or '',

                invoice.order_id or '',

                invoice.customer.full_name
                if invoice.customer else '',

                float(invoice.total_amount or 0),

                invoice.payment_status or '',

                invoice.order_status or ''
            ])

        # Currency formatting
        for row in range(2, worksheet.max_row + 1):
            worksheet.cell(
                row=row,
                column=5
            ).number_format = '₹#,##0.00'

        # Header styling
        for cell in worksheet[1]:
            cell.font = Font(
                bold=True,
                color='FFFFFF'
            )
            cell.fill = PatternFill(
                start_color='2563EB',
                end_color='2563EB',
                fill_type='solid'
            )
            cell.alignment = Alignment(
                horizontal='center'
            )

        # Column widths
        widths = [18, 22, 18, 28, 18, 20, 20]

        for index, width in enumerate(widths, start=1):
            worksheet.column_dimensions[
                worksheet.cell(row=1, column=index).column_letter
            ].width = width

        worksheet.freeze_panes = 'A2'

        # Response
        response = HttpResponse(
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            )
        )

        response['Content-Disposition'] = (
            'attachment; filename="vendor_invoices.xlsx"'
        )

        workbook.save(response)

        return response
    paginator = Paginator(invoices_queryset, 10) 
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    context = {
        'page_obj': page_obj,
        'invoices': page_obj.object_list,
        'total_invoices': total_invoices,
        'pending_invoices': pending_invoices,
        'paid_invoices': paid_invoices,
        'cancelled_invoices': cancelled_invoices,
        'total_pending_amount': total_pending_amount,
        'total_invoice_value': total_invoice_value,
        'vendor': vendor,
        'current_invoice_status': invoice_status,
        'current_payment_status': payment_status,
        'current_date_range': date_range,
        'current_search': search,
        'current_sort': sort_by,
    }
    return render(request, 'vendor/vendor_invoices.html', context)

# ------------CUSTOMERS----------------------------


@vendor_login_required
def vendor_customers(request):
    vendor_id = request.session.get('vendor_id')

    try:
        vendor = Vendor_db.objects.get(id=vendor_id)
    except Vendor_db.DoesNotExist:
        return redirect('vendor_login')

    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    date_filter = request.GET.get('date', '')

    # Current and previous month dates
    now = timezone.now()

    current_month_start = now.replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    previous_month_start = (
        current_month_start - timedelta(days=1)
    ).replace(day=1)

    # Vendor orders only
    vendor_orders = Order_db.objects.filter(
        vendor=vendor,
        order_type='vendor'
    )

    # Growth calculation
    def calculate_growth(current, previous):
        if previous == 0:
            return 100 if current > 0 else 0

        return round(
            ((current - previous) / previous) * 100, 1
        )

    # Total customers
    total_customers = Customer_db.objects.filter(
        orders__in=vendor_orders
    ).distinct().count()

    # Monthly customer count
    current_customers = vendor_orders.filter(
        created_at__gte=current_month_start
    ).values('customer').distinct().count()

    previous_customers = vendor_orders.filter(
        created_at__gte=previous_month_start,
        created_at__lt=current_month_start
    ).values('customer').distinct().count()

    customer_growth = calculate_growth(
        current_customers, previous_customers
    )

    # Total orders
    total_orders = vendor_orders.count()

    current_orders = vendor_orders.filter(
        created_at__gte=current_month_start
    ).count()

    previous_orders = vendor_orders.filter(
        created_at__gte=previous_month_start,
        created_at__lt=current_month_start
    ).count()

    orders_growth = calculate_growth(
        current_orders, previous_orders
    )

    # Total revenue
    total_revenue = vendor_orders.aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    current_revenue = vendor_orders.filter(
        created_at__gte=current_month_start
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    previous_revenue = vendor_orders.filter(
        created_at__gte=previous_month_start,
        created_at__lt=current_month_start
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    revenue_growth = calculate_growth(
        current_revenue, previous_revenue
    )

    # Service Requests
    service_bookings = ServiceBooking_db.objects.filter(
        vendor=vendor
    )

    service_requests = service_bookings.count()

    current_services = service_bookings.filter(
        created_at__gte=current_month_start
    ).count()

    previous_services = service_bookings.filter(
        created_at__gte=previous_month_start,
        created_at__lt=current_month_start
    ).count()

    services_growth = calculate_growth(
        current_services, previous_services
    )

    # Customer list
    customers_list = Customer_db.objects.filter(
        orders__in=vendor_orders
    ).annotate(
        order_count=Count(
            'orders',
            filter=Q(
                orders__vendor=vendor,
                orders__order_type='vendor'
            ),
            distinct=True
        ),
        total_spent=Sum(
            'orders__total_amount',
            filter=Q(
                orders__vendor=vendor,
                orders__order_type='vendor'
            )
        ),
        last_order_date=Max(
            'orders__created_at',
            filter=Q(
                orders__vendor=vendor,
                orders__order_type='vendor'
            )
        ),
        pending_amt=Sum(
            'orders__total_amount',
            filter=Q(
                orders__vendor=vendor,
                orders__order_type='vendor',
                orders__payment_status='unpaid'
            )
        )
    ).distinct()

    if search_query:
        customers_list = customers_list.filter(
            Q(full_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    formatted_customers = []

    for customer in customers_list:

        latest_order = vendor_orders.filter(
            customer_id=customer.id
        ).order_by('-created_at').first()

        formatted_customers.append({
            'customer': customer,
            'latest_order': latest_order,
            'order_count': customer.order_count,
            'total_spent': customer.total_spent or 0,
            'pending_amount': customer.pending_amt or 0,
            'last_order_date': customer.last_order_date,
            'order_status': latest_order.order_status if latest_order else 'N/A',
            'payment_status': latest_order.payment_status if latest_order else 'N/A',
        })
    paginator = Paginator(formatted_customers, 10)
    page_number = request.GET.get('page')
    customers_page = paginator.get_page(page_number)
    context = {
        'customers': formatted_customers,
        'total_customers': total_customers,
        'customer_growth': customer_growth,

        'total_orders': total_orders,
        'orders_growth': orders_growth,

        'service_requests': service_requests,
        'services_growth': services_growth,

        'total_revenue': total_revenue,
        'revenue_growth': revenue_growth,

        'search_query': search_query,
        'status_filter': status_filter,
        'date_filter': date_filter,
        'customers': customers_page,
        'page_obj': customers_page,
    }

    return render(
        request,
        'vendor/vendor_customers.html',
        context
    )
# ----------------- CUSTOMER DETAIL ----------------------------

@vendor_login_required
def vendor_customer_detail(request, customer_id):

    vendor_id = request.session.get('vendor_id')

    try:
        vendor = Vendor_db.objects.get(id=vendor_id)
    except Vendor_db.DoesNotExist:
        return redirect('vendor_login')

    customer = get_object_or_404(Customer_db, id=customer_id)

    # PRODUCT ORDERS
    orders = Order_db.objects.filter(
        vendor=vendor,
        customer=customer,
        order_type='vendor'
    ).order_by('-created_at')

    order_count = orders.count()

    total_spent = orders.filter(
        payment_status='paid'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    pending_amount = orders.filter(
        payment_status='unpaid'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    # SERVICE BOOKINGS
    bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        customer=customer
    ).select_related(
        'service'
    ).order_by('-created_at')

    booking_count = bookings.count()

    service_total_spent = bookings.filter(
        payment_status='paid'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    service_pending_amount = bookings.filter(
        payment_status='unpaid'
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    latest_activities = []
    for order in orders:
        latest_activities.append({
            'type': 'Product Order',
            'reference': order.order_id,
            'date': order.created_at,
            'amount': order.total_amount,
            'status': order.order_status,
            'payment_status': order.payment_status,
        })
    for booking in bookings:
        latest_activities.append({
            'type': 'Service Booking',
            'reference': booking.booking_id,
            'date': booking.created_at,
            'amount': booking.total_amount,
            'status': booking.booking_status,
            'payment_status': booking.payment_status,
        })
    latest_activities.sort(key=lambda x: x['date'], reverse=True)

    # Pagination
    paginator = Paginator(latest_activities, 5)
    page_number = request.GET.get('page')
    transactions_page = paginator.get_page(page_number)
    saved_addresses = CustomerAddress_db.objects.filter(
        customer=customer
    ).order_by('-is_default', '-created_at')
    context = {
        'customer': customer,
        'vendor': vendor,
        'transactions_page': transactions_page,
        # Product Orders
        'orders': orders,
        'order_count': order_count,
        'total_spent': total_spent,
        'pending_amount': pending_amount,

        # Service Bookings
        'bookings': bookings,
        'booking_count': booking_count,
        'service_total_spent': service_total_spent,
        'service_pending_amount': service_pending_amount,
        'saved_addresses':saved_addresses,
        # Combined Transactions
        'latest_activities': latest_activities,
    }

    return render(request, 'vendor/vendor_customer_detail.html', context)
# -----------------SALES RETURNS----------------------------

@vendor_login_required
def vendor_sales_returns(request):
    try:
        vendor = request.vendor
    except AttributeError:
        vendor = Vendor_db.objects.get(username=request.user.username)
    returns_queryset = SalesReturn.objects.filter(
        vendor=vendor
    ).select_related('customer', 'order', 'created_by').prefetch_related('items')
    return_status = request.GET.get('return_status', '')
    if return_status:
        returns_queryset = returns_queryset.filter(return_status=return_status)
    payment_status = request.GET.get('payment_status', '')
    if payment_status:
        returns_queryset = returns_queryset.filter(payment_status=payment_status)
    date_range = request.GET.get('date_range', '')
    today = timezone.now().date()
    if date_range == 'today':
        returns_queryset = returns_queryset.filter(date=today)
    elif date_range == 'this_week':
        week_start = today - timedelta(days=today.weekday())
        returns_queryset = returns_queryset.filter(date__gte=week_start)
    elif date_range == 'this_month':
        month_start = today.replace(day=1)
        returns_queryset = returns_queryset.filter(date__gte=month_start)
    elif date_range == 'last_30_days':
        returns_queryset = returns_queryset.filter(date__gte=today - timedelta(days=30))
    search = request.GET.get('search', '').strip()
    if search:
        returns_queryset = returns_queryset.filter(
            Q(return_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(customer__email__icontains=search) |
            Q(order__order_number__icontains=search)
        )
    sort_by = request.GET.get('sort', '-date')
    if sort_by in ['date', '-date', 'grand_total', '-grand_total', 'return_number']:
        returns_queryset = returns_queryset.order_by(sort_by)
    total_returns = returns_queryset.count()
    pending_returns = returns_queryset.filter(return_status='pending').count()
    received_returns = returns_queryset.filter(return_status='received').count()
    total_refund_due = returns_queryset.filter(
        payment_status__in=['unpaid', 'overdue']
    ).aggregate(total=Sum('due_amount'))['total'] or Decimal('0.00')
    paid_refunds = returns_queryset.filter(payment_status='paid').count()
    unpaid_refunds = returns_queryset.filter(
        payment_status__in=['unpaid', 'overdue']
    ).count()
    overdue_returns = returns_queryset.filter(
        payment_status='overdue',
        return_status='received'
    ).count()
    total_refunded = returns_queryset.filter(
        payment_status='paid'
    ).aggregate(total=Sum('grand_total'))['total'] or Decimal('0.00')
    paginator = Paginator(returns_queryset, 10) 
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    returns = page_obj.object_list
    context = {
        'page_obj': page_obj,
        'returns': returns,
        'total_returns': total_returns,
        'pending_returns': pending_returns,
        'received_returns': received_returns,
        'total_refund_due': total_refund_due,
        'paid_refunds': paid_refunds,
        'unpaid_refunds': unpaid_refunds,
        'overdue_returns': overdue_returns,
        'total_refunded': total_refunded,
        'vendor': vendor,
        'current_return_status': return_status,
        'current_payment_status': payment_status,
        'current_date_range': date_range,
        'current_search': search,
        'current_sort': sort_by,
    }
    return render(request, 'vendor/vendor_sales_return.html', context)

@vendor_login_required
def vendor_get_sales_return_data(request, pk):

    try:
        vendor = request.vendor
    except AttributeError:
        vendor = Vendor_db.objects.get(username=request.user.username)

    sales_return = get_object_or_404(
        SalesReturn.objects.select_related(
            'customer', 'order', 'vendor'
        ).prefetch_related('items'),
        pk=pk,
        vendor=vendor
    )

    customer = sales_return.customer
    order = sales_return.order

    items = []

    for item in sales_return.items.all():
        items.append({
            'product_name': item.product_name or '',
            'product_image': (
                str(item.product_image)
                if item.product_image else ''
            ),
            'unit_price': str(item.unit_price or 0),
            'quantity': item.quantity or 0,
            'discount': str(item.discount_amount or 0),
            'line_total': str(item.line_total or 0),
        })

    return JsonResponse({
        'id': sales_return.pk,
        'return_number': sales_return.return_number or '',
        'customer_name': getattr(customer, 'full_name', '') if customer else '',
        'customer_email': getattr(customer, 'email', '') if customer else '',
        'order_number': order.order_id if order else '',
        'date': (
            sales_return.date.strftime('%d-%m-%Y')
            if sales_return.date else ''
        ),
        'return_reason': sales_return.return_reason or '',
        'return_status': sales_return.return_status or '',
        'subtotal': str(sales_return.subtotal or 0),
        'discount': str(sales_return.discount or 0),
        'order_tax': str(sales_return.order_tax or 0),
        'shipping': str(sales_return.shipping or 0),
        'grand_total': str(sales_return.grand_total or 0),
        'items': items,
    })

@vendor_login_required
@require_POST
def vendor_update_sales_return_status(request, pk):

    try:
        vendor = request.vendor
    except AttributeError:
        vendor = Vendor_db.objects.get(username=request.user.username)

    sales_return = get_object_or_404(
        SalesReturn,
        pk=pk,
        vendor=vendor
    )

    new_status = request.POST.get('return_status', '').strip()

    current_status = sales_return.return_status

    allowed_transitions = {
        'pending': ['accepted', 'rejected'],
        'accepted': ['received'],
        'received': [],
        'rejected': [],
    }

    if new_status not in allowed_transitions.get(current_status, []):

        messages.error(
            request,
            "Invalid return status update."
        )

        return redirect('vendor_sales_returns')

    sales_return.return_status = new_status

    sales_return.save(update_fields=[
        'return_status',
        'updated_at'
    ])

    messages.success(
        request,
        "Return status updated successfully."
    )

    return redirect('vendor_sales_returns')
# ------------------SALES RETURN DETAIL----------------------------

# @vendor_login_required
# def vendor_sales_return_detail(request, return_id):
#     try:
#         vendor = request.vendor
#     except AttributeError:
#         vendor = Vendor_db.objects.get(username=request.user.username)
#     sales_return = SalesReturn.objects.get(return_number=return_id,order__vendor=vendor)
#     context = {
#         'sales_return': sales_return,
#         'vendor': vendor,
#     }
#     return render(request, 'vendor/vendor_sales_return_detail.html', context)



# @vendor_login_required
# def vendor_sales_return_add(request):
#     if request.method == 'POST':
#         pass
#     try:
#         vendor = request.vendor
#     except AttributeError:
#         vendor = Vendor_db.objects.get(username=request.user.username)
#     orders = Order_db.objects.filter(vendor=vendor).select_related('customer') 
#     context = {
#         'orders': orders,
#         'vendor': vendor,
#     }
#     return render(request, 'vendor/vendor_sales_return_add.html', context)


# @vendor_login_required
# def vendor_sales_return_edit(request, return_id):
#     try:
#         vendor = request.vendor
#     except AttributeError:
#         vendor = Vendor_db.objects.get(username=request.user.username)
#     sales_return = SalesReturn.objects.get(return_number=return_id,order__vendor=vendor)
#     if request.method == 'POST':
#         pass
#     context = {
#         'sales_return': sales_return,
#         'vendor': vendor,
#     }
#     return render(request, 'vendor/vendor_sales_return_edit.html', context)


# @vendor_login_required
# def vendor_sales_return_delete(request, return_id):
#     try:
#         vendor = request.vendor
#     except AttributeError:
#         vendor = Vendor_db.objects.get(username=request.user.username)
#     sales_return = SalesReturn.objects.get( return_number=return_id,order__vendor=vendor)
#     if request.method == 'POST':
#         sales_return.delete()
#         from django.shortcuts import redirect
#         return redirect('vendor_sales_returns')
#     context = {
#         'sales_return': sales_return,
#         'vendor': vendor,
#     } 
#     return render(request, 'vendor/vendor_sales_return_confirm_delete.html', context)


# ------------------SERVICE CATEGORIES----------------------------

# @vendor_login_required
# def vendor_service_categories(request):
#     vendor = request.vendor
#     search = request.GET.get('search', '')
#     status_filter = request.GET.get('status', '')

#     categories = ServiceCategory_db.objects.all()
#     if search:
#         categories = categories.filter(name__icontains=search)
#     if status_filter == 'active':
#         categories = categories.filter(is_active=True)
#     elif status_filter == 'inactive':
#         categories = categories.filter(is_active=False)

#     context = {
#         'vendor': vendor,
#         'page_title': 'Service Categories',
#         'categories': categories,
#         'search': search,
#         'status_filter': status_filter,
#         'total_categories': ServiceCategory_db.objects.all().count(),
#         'active_count': ServiceCategory_db.objects.filter(vendor=vendor, is_active=True).count(),
#         'inactive_count': ServiceCategory_db.objects.filter(vendor=vendor, is_active=False).count(),
#         'total_services': Service_db.objects.filter(vendor=vendor).count(),
#     }
#     return render(request, 'vendor/vendor_service_category.html', context)


# @vendor_login_required
# def vendor_service_category_add(request):
#     vendor = request.vendor
#     if request.method == 'POST':
#         name        = request.POST.get('name', '').strip()
#         description = request.POST.get('description', '')
#         order       = request.POST.get('order', 0)
#         is_active   = request.POST.get('is_active', 'true') == 'true'
#         icon        = request.FILES.get('icon')
#         if not name:
#             messages.error(request, "Category name is required.")
#             return redirect('vendor_service_categories')
#         cat = ServiceCategory_db(
#                 name=name,
#                 description=description,
#                 order=order,
#                 is_active=is_active,
#                 vendor=vendor,        
#             )
#         if icon:
#             cat.icon = icon
#         cat.save()
#         messages.success(request, f"Category '{name}' created successfully.")
#     return redirect('vendor_service_categories')



# @vendor_login_required
# def vendor_service_category_edit(request, category_id):
#     vendor = request.vendor
#     try:
#         cat = ServiceCategory_db.objects.get(id=category_id, vendor=vendor)
#     except ServiceCategory_db.DoesNotExist:
#         messages.error(request, "Category not found.")
#         return redirect('vendor_service_categories')
#     if request.method == 'POST':
#         cat.name        = request.POST.get('name', '').strip()
#         cat.description = request.POST.get('description', '')
#         cat.order       = request.POST.get('order', 0)
#         cat.is_active   = request.POST.get('is_active', 'true') == 'true'
#         if request.FILES.get('icon'):
#             cat.icon = request.FILES['icon']
#         cat.slug = ''  
#         cat.save()
#         messages.success(request, f"Category '{cat.name}' updated successfully.")
#     return redirect('vendor_service_categories')



# @vendor_login_required
# def vendor_service_category_delete(request, category_id):
#     vendor = request.vendor
#     try:
#         cat = ServiceCategory_db.objects.get(id=category_id, vendor=vendor)
#         name = cat.name
#         cat.delete()
#         messages.success(request, f"Category '{name}' deleted.")
#     except ServiceCategory_db.DoesNotExist:
#         messages.error(request, "Category not found.")
#     return redirect('vendor_service_categories')


# ------------------SERVICES----------------------------
 
@vendor_login_required
def vendor_services(request):
    vendor = request.vendor
    search          = request.GET.get('search', '')
    status_filter   = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    service_mode_filter = request.GET.get('service_mode', '')
    services = Service_db.objects.filter(vendor=vendor).select_related('service_category').order_by('-created_at')
    if search:
        services = services.filter(name__icontains=search)
    if status_filter:
        services = services.filter(status=status_filter)
    if category_filter:
        services = services.filter(service_category_id=category_filter)
    if service_mode_filter:
        services = services.filter(service_mode=service_mode_filter)
    # if home_filter == '1':
    #     services = services.filter(is_home_service=True)
    # elif home_filter == '0':
    #     services = services.filter(is_home_service=False)
    paginator = Paginator(services, 12)
    page_obj  = paginator.get_page(request.GET.get('page'))
    context = {
        'vendor':           vendor,
        'page_title':       'Services',
        'page_obj':         page_obj,
        'categories': ServiceCategory_db.objects.all().filter(is_active=True),
        'search':           search,
        'status_filter':    status_filter,
        'category_filter':  category_filter,
        # 'home_filter':      home_filter,
        'total_count':    Service_db.objects.filter(vendor=vendor).count(),
        'active_count':   Service_db.objects.filter(vendor=vendor, status='active').count(),
        'home_count':     Service_db.objects.filter(vendor=vendor, is_home_service=True).count(),
        'category_count': ServiceCategory_db.objects.count(),
        'service_mode_filter': service_mode_filter,
    }
    return render(request, 'vendor/vendor_services.html', context)

def _save_service_from_post(request, svc, package_data=None):

    name = request.POST.get('name', '').strip()
    if not name:
        return False, "Service name is required."
    # Service Mode
    service_mode = request.POST.get('service_mode', '').strip()
    if service_mode not in ['online', 'offline', 'hybrid']:
        return False, "Please select a valid service mode."
    # Location Details
    location_type = 'vendor_shop'
    location_scope = ''
    locations = []
    service_radius = None
    if service_mode != 'online':
        location_type = request.POST.get('location_type', '').strip()
        if location_type not in ['customer_home', 'vendor_shop', 'both']:
            return False, "Please select a valid location type."
        is_home = location_type in ['customer_home', 'both']
        has_provider_location = location_type in ['vendor_shop', 'both']
        # Home Service Location
        if is_home:
            location_scope = request.POST.get('location_scope', '').strip()
            valid_scopes = ['specific', 'city', 'district', 'state', 'country']
            if location_scope not in valid_scopes:
                return False, "Please select a valid location scope."
            radius = request.POST.get('service_radius', '').strip()
            try:
                service_radius = Decimal(radius)
                if not service_radius.is_finite() or service_radius <= 0:
                    raise ValueError
            except (InvalidOperation, ValueError):
                return False, "Enter a valid service radius."
        # Provider Locations
        if has_provider_location:
            locations = [
                location.strip()
                for location in request.POST.getlist('service_locations')
                if location.strip()
            ]
            # Remove duplicate locations
            locations = list(dict.fromkeys(locations))
            if not locations:
                return False, "Please add at least one service location."
    # Basic Service Details
    svc.name = name
    svc.service_category_id = request.POST.get('service_category') or None
    svc.short_description = request.POST.get('short_description', '')
    svc.description = request.POST.get('description', '')
    svc.requirements = request.POST.get('requirements', '')
    # Use first package amount as service base price
    if package_data:
        svc.price = package_data[0]['amount']
    svc.duration = request.POST.get('duration', 60)
    svc.duration_unit = request.POST.get('duration_unit', 'minutes')
    svc.tags = request.POST.get('tags', '')
    # Location Management
    svc.service_mode = service_mode
    svc.location_type = location_type
    svc.is_home_service = (
        service_mode != 'online'
        and location_type in ['customer_home', 'both']
    )
    svc.location_scope = location_scope
    svc.service_radius = service_radius
    svc.service_location = ', '.join(locations)
    svc.status = request.POST.get('status', 'active')
    svc.min_notice = request.POST.get('min_notice', 2)
    svc.cancellation_policy = request.POST.get('cancellation_policy', 'flexible')
    # Cancellation Time
    try:
        cancellation_time = int(
            request.POST.get('cancellation_time', 0) or 0
        )
        if cancellation_time < 0:
            return False, "Cancellation time cannot be negative."
    except (ValueError, TypeError):
        return False, "Enter a valid cancellation time."
    cancellation_unit = request.POST.get('cancellation_unit', 'hours')
    if cancellation_unit not in ['minutes', 'hours', 'days']:
        return False, "Please select a valid cancellation unit."
    svc.cancellation_time = cancellation_time
    svc.cancellation_unit = cancellation_unit
    # Service Availability
    svc.availability_type = request.POST.get('availability_type', 'all')
    svc.available_days = request.POST.getlist('available_days')
    svc.start_time = request.POST.get('start_time') or None
    svc.end_time = request.POST.get('end_time') or None
    if request.FILES.get('cover_image'):
        svc.cover_image = request.FILES['cover_image']
    svc.save()
    # Delete old locations (useful during edit)
    ServiceLocation_db.objects.filter(service=svc).delete()
    # Save provider locations
    if locations:
        ServiceLocation_db.objects.bulk_create([
            ServiceLocation_db(
                service=svc,
                location_name=location
            )
            for location in locations
        ])
    return True, svc

@vendor_login_required
def vendor_service_add(request):

    vendor = request.vendor
    categories = ServiceCategory_db.objects.filter(is_active=True)

    if request.method == 'POST':

        gallery_images = request.FILES.getlist('gallery_images')

        # Maximum 5 gallery images validation
        if len(gallery_images) > 5:
            messages.error(request, "Maximum 5 gallery images are allowed.")

            return render(request, 'vendor/vendor_service_form.html', {
                'vendor': vendor,
                'page_title': 'Add Service',
                'categories': categories,
            })

        # Get Package Details
        package_names = request.POST.getlist('package_name[]')
        package_amounts = request.POST.getlist('package_amount[]')
        pricing_units = request.POST.getlist('pricing_unit[]')
        package_indexes = request.POST.getlist('package_index[]')

        package_data = []

        for name, amount, unit, index in zip(
            package_names,
            package_amounts,
            pricing_units,
            package_indexes
        ):
            name = name.strip()
            amount = amount.strip()
            unit = unit.strip()

            # Skip completely empty rows
            if not name and not amount and not unit:
                continue

            # Validate required fields
            if not name or not amount or not unit:
                messages.error(request, "Please complete all package fields.")
                return render(request, 'vendor/vendor_service_form.html', {
                    'vendor': vendor,
                    'page_title': 'Add Service',
                    'categories': categories,
                })

            try:
                amount = Decimal(amount)

                if not amount.is_finite() or amount <= 0:
                    raise ValueError

            except (InvalidOperation, ValueError):
                messages.error(request, "Enter a valid package amount.")
                return render(request, 'vendor/vendor_service_form.html', {
                    'vendor': vendor,
                    'page_title': 'Add Service',
                    'categories': categories,
                })

            # Get points belonging to this package
            points = [
                point.strip()
                for point in request.POST.getlist(
                    f'package_points_{index}[]'
                )
                if point.strip()
            ]

            package_data.append({
                'name': name,
                'amount': amount,
                'unit': unit,
                'points': points,
            })
        if not package_data:
            messages.error(request, "Please add at least one service package.")
            return render(request, 'vendor/vendor_service_form.html', {
                'vendor': vendor,
                'page_title': 'Add Service',
                'categories': categories,
            })
        svc = Service_db(vendor=vendor, added_by_admin=False)

        # ok, result = _save_service_from_post(request, svc)
        ok, result = _save_service_from_post(
            request, svc, package_data
        )

        if ok:
            # Save Service Packages
            for package in package_data:
                saved_package = ServicePackage.objects.create(
                    service=result,
                    package_name=package['name'],
                    amount=package['amount'],
                    pricing_unit=package['unit']
                )
                # Save Package Points
                ServicePackagePoint.objects.bulk_create([
                    ServicePackagePoint(
                        package=saved_package,
                        point=point
                    )
                    for point in package['points']
                ])

            delete_image_ids = request.POST.getlist('delete_images')

            print("Deleted Image IDs:", delete_image_ids)

            ServiceImage.objects.filter(
                id__in=delete_image_ids,
                service=result
            ).delete()

            for img_file in request.FILES.getlist('gallery_images'):
                ServiceImage.objects.create(
                    service=result,
                    image=img_file
                )

            messages.success(request, "Service created successfully!")

            return redirect('vendor_services')

    context = {
        'vendor': vendor,
        'page_title': 'Add Service',
        'categories': categories,
        'days': Service_db.DAY_CHOICES,
        'service_locations': [],
    }

    return render(request, 'vendor/vendor_service_form.html', context)
# @vendor_login_required
# def vendor_service_add(request):
#     vendor     = request.vendor
#     categories = ServiceCategory_db.objects.all().filter(is_active=True)
#     if request.method == 'POST':
#         svc = Service_db(vendor=vendor, added_by_admin=False)
#         ok, result = _save_service_from_post(request, svc)
#         if ok:
#             messages.success(request, f"Service '{result.name}' added successfully!")
#             return redirect('vendor_services')
#         else:
#            messages.error(request, result)
#     context = {
#         'vendor':     vendor,
#         'page_title': 'Add Service',
#         'categories': categories,
#     }
#     return render(request, 'vendor/vendor_service_form.html', context)


@vendor_login_required
def vendor_service_edit(request, service_id):
    vendor = request.vendor
    try:
        svc = Service_db.objects.get(id=service_id, vendor=vendor)
    except Service_db.DoesNotExist:
        messages.error(request, "Service not found.")
        return redirect('vendor_services')
    categories = ServiceCategory_db.objects.filter(is_active=True)
    service_locations = svc.service_locations.all()
    if request.method == 'POST':
        gallery_images = request.FILES.getlist('gallery_images')
        # Existing images count
        existing_count = svc.images.count()

        # Images marked for deletion
        delete_image_ids = request.POST.getlist('delete_images')
        delete_count = ServiceImage.objects.filter(
            id__in=delete_image_ids,
            service=svc
        ).count()
        remaining_count = existing_count - delete_count
        # Maximum 5 images validation
        if remaining_count + len(gallery_images) > 5:
            messages.error(
                request,
                "Maximum 5 gallery images are allowed."
            )
            return render(request, 'vendor/vendor_service_form.html', {
                'vendor': vendor,
                'page_title': f'Edit — {svc.name}',
                'service': svc,
                'categories': categories,
                'packages': svc.packages.all(),
                'service_locations': service_locations,
                'days': Service_db.DAY_CHOICES,
            })
        # Get Package Details
        package_ids = request.POST.getlist('package_id[]')
        package_names = request.POST.getlist('package_name[]')
        package_amounts = request.POST.getlist('package_amount[]')
        pricing_units = request.POST.getlist('pricing_unit[]')
        package_indexes = request.POST.getlist('package_index[]')
        package_data = []
        validation_error = None
        # Check field counts
        if not (
            len(package_ids) == len(package_names)
            == len(package_amounts) == len(pricing_units)
            == len(package_indexes)
        ):
            validation_error = "Invalid package details."
        else:
            for package_id, name, amount, unit, index in zip(
                package_ids,
                package_names,
                package_amounts,
                pricing_units,
                package_indexes
            ):
                name = name.strip()
                amount = amount.strip()
                unit = unit.strip()
                # Skip completely empty rows
                if not name and not amount and not unit:
                    continue
                if not name or not amount or not unit:
                    validation_error = "Please complete all package fields."
                    break
                if len(name) > 255 or len(unit) > 50:
                    validation_error = "Package name or pricing unit is too long."
                    break

                try:
                    amount = Decimal(amount)

                    if not amount.is_finite() or amount <= 0:
                        raise ValueError
                except (InvalidOperation, ValueError):
                    validation_error = "Enter a valid package amount."
                    break
                points = [
                    point.strip()
                    for point in request.POST.getlist(
                        f'package_points_{index}[]'
                    )
                    if point.strip()
                ]

                package_data.append({
                    'id': package_id,
                    'name': name,
                    'amount': amount,
                    'unit': unit,
                    'points': points,
                })
        if not package_data:
            validation_error = "Please add at least one service package."
        if validation_error:
            messages.error(request, validation_error)

            return render(request, 'vendor/vendor_service_form.html', {
                'vendor': vendor,
                'page_title': f'Edit — {svc.name}',
                'service': svc,
                'categories': categories,
                'packages': svc.packages.all(),
                'service_locations': service_locations,
                'days': Service_db.DAY_CHOICES,
            })
        # Validate package IDs belong to this service
        submitted_ids = [
            item['id'] for item in package_data if item['id']
        ]
        existing_ids = set(
            svc.packages.filter(
                id__in=submitted_ids
            ).values_list('id', flat=True)
        )
        if len(existing_ids) != len(submitted_ids):
            messages.error(request, "Invalid package selected.")

            return render(request, 'vendor/vendor_service_form.html', {
                'vendor': vendor,
                'page_title': f'Edit — {svc.name}',
                'service': svc,
                'categories': categories,
                'packages': svc.packages.all(),
                'service_locations': service_locations,
                'days': Service_db.DAY_CHOICES,
            })
        # Update service details
        ok, result = _save_service_from_post(request, svc, package_data)
        if ok:

            # Delete removed packages
            svc.packages.exclude(
                id__in=submitted_ids
            ).delete()
            # Update existing packages and create new packages
            for package in package_data:

                if package['id']:

                    saved_package = svc.packages.get(
                        id=package['id']
                    )
                    saved_package.package_name = package['name']
                    saved_package.amount = package['amount']
                    saved_package.pricing_unit = package['unit']
                    saved_package.save()
                else:
                    saved_package = ServicePackage.objects.create(
                        service=result,
                        package_name=package['name'],
                        amount=package['amount'],
                        pricing_unit=package['unit']
                    )
                # Update package points
                saved_package.points.all().delete()

                ServicePackagePoint.objects.bulk_create([
                    ServicePackagePoint(
                        package=saved_package,
                        point=point
                    )
                    for point in package['points']
                ])
            delete_image_ids = request.POST.getlist('delete_images')
            print("Deleted Image IDs:", delete_image_ids)
            ServiceImage.objects.filter(
                id__in=delete_image_ids,
                service=result
            ).delete()
            for img_file in request.FILES.getlist('gallery_images'):
                ServiceImage.objects.create(
                    service=result,
                    image=img_file
                )
            messages.success(request, "Service updated successfully!")

            return redirect('vendor_services')
    context = {
        'vendor': vendor,
        'page_title': f'Edit — {svc.name}',
        'service': svc,
        'categories': categories,
        'packages': svc.packages.all(),
        'days': Service_db.DAY_CHOICES,
        'service_locations': service_locations,
    }
    return render(request, 'vendor/vendor_service_form.html', context)

# @vendor_login_required
# def vendor_service_edit(request, service_id):
#     vendor = request.vendor
#     try:
#         svc = Service_db.objects.get(id=service_id, vendor=vendor)
#     except Service_db.DoesNotExist:
#         messages.error(request, "Service not found.")
#         return redirect('vendor_services')
#     categories = ServiceCategory_db.objects.all().filter(is_active=True)
#     if request.method == 'POST':
#         ok, result = _save_service_from_post(request, svc)
#         if ok:
#             messages.success(request, f"Service '{result.name}' updated successfully!")
#             return redirect('vendor_services')
#         else:
#             messages.error(request, result)
#     context = {
#         'vendor':     vendor,
#         'page_title': f'Edit — {svc.name}',
#         'service':    svc,
#         'categories': categories,
#     }
#     return render(request, 'vendor/vendor_service_form.html', context)
 

 
@vendor_login_required
def vendor_service_delete(request, service_id):
    vendor = request.vendor
    try:
        svc  = Service_db.objects.get(id=service_id, vendor=vendor)
        name = svc.name
        svc.delete()
        messages.success(request, f"Service '{name}' deleted.")
    except Service_db.DoesNotExist:
        messages.error(request, "Service not found.")
    return redirect('vendor_services')


def calculate_service_discount(service):

    today = timezone.localdate()
    current_day = today.strftime('%A')

    original_price = Decimal(str(service.price))

    discount_amount = Decimal('0.00')
    discount_pct = 0
    has_discount = False
    applied_discount = None

    discounts = service.standalone_discounts.filter(
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    ).filter(
        Q(vendor__isnull=True) |
        Q(vendor=service.vendor)
    )

    for discount in discounts:

        if discount.valid_days:
            valid_days = [
                day.strip()
                for day in discount.valid_days.split(',')
            ]

            if current_day not in valid_days:
                continue

        value = Decimal(str(discount.value))

        if discount.discount_type == 'percentage':
            amount = original_price * value / Decimal('100')

        elif discount.discount_type == 'flat':
            amount = value

        else:
            continue

        amount = min(amount, original_price)

        if amount > discount_amount:
            discount_amount = amount
            applied_discount = discount

    if discount_amount > 0:

        discount_pct = round(
            (discount_amount / original_price) * 100
        )

        has_discount = True

    final_price = original_price - discount_amount

    return {
        'service_final_price': final_price,
        'service_discount_amount': discount_amount,
        'service_discount_pct': discount_pct,
        'service_has_discount': has_discount,
        'service_applied_discount': applied_discount,
    }


@vendor_login_required
def vendor_service_detail(request, service_id):
    vendor = request.vendor
    try:
        service = Service_db.objects.select_related(
            'service_category',
            'vendor'
        ).prefetch_related(
            'images',
            'standalone_discounts',
            'service_locations'
        ).get(
            id=service_id,
            vendor=vendor
        )
    except Service_db.DoesNotExist:
        messages.error(request, "Service not found.")
        return redirect('vendor_services')
    discount_data = calculate_service_discount(service)
    total_bookings     = 0   
    completed_bookings = 0  
    cancelled_bookings = 0  
    avg_rating         = None  
    context = {
        'vendor':              vendor,
        'page_title':          service.name,
        'service':             service,
        'total_bookings':      total_bookings,
        'completed_bookings':  completed_bookings,
        'cancelled_bookings':  cancelled_bookings,
        'avg_rating':          avg_rating,
        **discount_data,
        'days': Service_db.DAY_CHOICES,
    }
    return render(request, 'vendor/vendor_service_detail.html', context)


# -------------service Booking----------
def vendor_bookings(request):

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(Vendor_db, id=vendor_id)

    # All bookings belonging to this vendor
    all_bookings = ServiceBooking_db.objects.filter(
        vendor=vendor
    ).select_related(
        'customer', 'service'
    ).order_by('-created_at')
    # KPI counts
    pending_count = all_bookings.filter( booking_status='pending').count()
    confirmed_count = all_bookings.filter( booking_status='confirmed').count()
    rejected_count = all_bookings.filter(booking_status='rejected').count()
    in_progress_count = all_bookings.filter( booking_status='in_progress').count()
    completed_count = all_bookings.filter( booking_status='completed').count()
    cancelled_count = all_bookings.filter(booking_status='cancelled').count()
    cancellation_request_count = all_bookings.filter( cancellation_status='pending').count()
    unpaid_count = all_bookings.filter(payment_status='unpaid').count()
    active_count = all_bookings.filter(booking_status__in=['pending', 'confirmed', 'in_progress']).count()

    
    # Booking Status Filter
    selected_status = request.GET.get('status', 'all')

    bookings = all_bookings

    if selected_status in dict(ServiceBooking_db.BOOKING_STATUS_CHOICES):
        bookings = bookings.filter(
            booking_status=selected_status
        )
    else:
        selected_status = 'all'

    # Date Filter
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    if start_date:
        bookings = bookings.filter(
            created_at__date__gte=start_date
        )
    if end_date:
        bookings = bookings.filter(
        created_at__date__lte=end_date
    )
    # Global Search
    search_query = request.GET.get('search', '').strip()
    if search_query:
        bookings = bookings.annotate(
            created_date_text=Cast(
                'created_at',
                output_field=CharField()
            ),
            total_amount_text=Cast(
                'total_amount',
                output_field=CharField()
            ),
        ).filter(
            Q(booking_id__icontains=search_query) |
            Q(service_name__icontains=search_query) |
            Q(service__name__icontains=search_query) |
            Q(created_date_text__icontains=search_query) |
            Q(customer__full_name__icontains=search_query) |
            Q(total_amount_text__icontains=search_query) |
            Q(payment_status__icontains=search_query) |
            Q(booking_status__icontains=search_query) |
            Q(service_address__icontains=search_query)
        ).distinct()

    # Pagination
    paginator = Paginator(bookings, 50)
    page_number = request.GET.get('page')
    bookings = paginator.get_page(page_number)
    context = {
        'vendor': vendor,
        'bookings': bookings,
        'search_query': search_query,

        # KPI counts
        'pending_count': pending_count,
        'confirmed_count': confirmed_count,
        'rejected_count': rejected_count,
        'in_progress_count': in_progress_count,
        'completed_count': completed_count,
        'cancelled_count': cancelled_count,
        'cancellation_request_count': cancellation_request_count,
        'unpaid_count': unpaid_count,
        'active_count': active_count,
        'selected_status': selected_status,
        # Choices
        'booking_status_choices':
            ServiceBooking_db.BOOKING_STATUS_CHOICES,
        'payment_status_choices':
            ServiceBooking_db.PAYMENT_STATUS_CHOICES,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(
        request,
        'vendor/vendor_booking.html',
        context
    )

def vendor_all_service_bookings(request):

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(Vendor_db, id=vendor_id)

    # All bookings belonging to this vendor
    bookings = ServiceBooking_db.objects.filter(
        vendor=vendor
    ).select_related(
        'customer', 'service'
    ).order_by('-created_at')
    customer_list = Customer_db.objects.filter(
        service_bookings__vendor=vendor
    ).distinct().order_by('full_name')
    # Search
    search_query = request.GET.get('search', '').strip()

    if search_query:
        bookings = bookings.annotate(
            created_date_text=Cast(
                'created_at',
                output_field=CharField()
            ),
            total_amount_text=Cast(
                'total_amount',
                output_field=CharField()
            ),
        ).filter(
            Q(booking_id__icontains=search_query) |
            Q(service_name__icontains=search_query) |
            Q(service__name__icontains=search_query) |
            Q(customer__full_name__icontains=search_query) |
            Q(created_date_text__icontains=search_query) |
            Q(total_amount_text__icontains=search_query) |
            Q(payment_status__icontains=search_query) |
            Q(booking_status__icontains=search_query) |
            Q(service_address__icontains=search_query)
        ).distinct()

    # Date Filter
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    if start_date:
        bookings = bookings.filter(
            created_at__date__gte=start_date
        )

    if end_date:
        bookings = bookings.filter(
            created_at__date__lte=end_date
        )

    # Booking Status Filter
    selected_status = request.GET.get('status', '')

    if selected_status in dict(ServiceBooking_db.BOOKING_STATUS_CHOICES):
        bookings = bookings.filter(
            booking_status=selected_status
        )
    else:
        selected_status = ''
    # Customer Filter
    selected_customer = request.GET.get('customer', '')

    if selected_customer.isdigit():
        bookings = bookings.filter(
            customer_id=selected_customer
        )
    else:
        selected_customer = ''

    # Payment Status Filter
    selected_payment_status = request.GET.get('payment_status', '')

    if selected_payment_status in dict(ServiceBooking_db.PAYMENT_STATUS_CHOICES):
        bookings = bookings.filter(
            payment_status=selected_payment_status
        )
    else:
        selected_payment_status = ''
    # Sorting
    allowed_sort_fields = [
        'booking_id',
        'created_at',
        'customer__full_name',
        'service_name',
        'total_amount',
        'payment_status',
        'booking_status',
    ]

    sort_by = request.GET.get('sort', 'created_at')
    sort_direction = request.GET.get('direction', 'desc')

    if sort_by not in allowed_sort_fields:
        sort_by = 'created_at'

    if sort_direction not in ['asc', 'desc']:
        sort_direction = 'desc'

    order_field = sort_by if sort_direction == 'asc' else f'-{sort_by}'

    bookings = bookings.order_by(order_field)

    # =================================
    # EXPORT DATA (JSON RESPONSE)
    # =================================

    if request.GET.get('export') == '1':
        export_bookings = bookings.select_related(
            'customer', 'service'
        )
        headers = [
            'Booking ID',
            'Booking Date',
            'Customer Name',
            'Service Name',
            'Service Date',
            'Total Amount',
            'Payment Status',
            'Booking Status',
        ]
        rows = []
        for booking in export_bookings:
            rows.append([
                booking.booking_id,

                booking.created_at.strftime('%d-%m-%Y')
                if booking.created_at else '',

                booking.customer.full_name
                if booking.customer else 'Guest',

                booking.service_name,

                booking.service_date.strftime('%d-%m-%Y')
                if booking.service_date else '',

                float(booking.total_amount),

                booking.get_payment_status_display(),

                booking.get_booking_status_display(),
            ])
        return JsonResponse(
            {
                'headers': headers,
                'rows': rows,
                'total_bookings': len(rows),
            },
            encoder=DjangoJSONEncoder
        )

    # Pagination
    paginator = Paginator(bookings, 50)
    page_number = request.GET.get('page')
    bookings = paginator.get_page(page_number)

    context = {
        'vendor': vendor,
        'bookings': bookings,

        'search_query': search_query,
        'start_date': start_date,
        'end_date': end_date,

        'selected_status': selected_status,
        'selected_payment_status': selected_payment_status,

        'booking_status_choices':
            ServiceBooking_db.BOOKING_STATUS_CHOICES,

        'payment_status_choices':
            ServiceBooking_db.PAYMENT_STATUS_CHOICES,
        'customer_list':customer_list,
        'selected_customer': selected_customer,
        'sort_by': sort_by,
        'sort_direction': sort_direction,
    }

    return render(
        request,
        'vendor/vendor_all_service_bookings.html',
        context
    )

def vendor_booking_detail(request, booking_id):

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(
        Vendor_db,
        id=vendor_id
    )

    # Get booking belonging to this vendor
    booking = get_object_or_404(
        ServiceBooking_db.objects.select_related(
            'customer',
            'service',
            'vendor',
            'package'
        ).prefetch_related(
            'package__points'
        ),
        booking_id=booking_id,
        vendor=vendor
    )
    booking_status_history = booking.status_history.select_related(
        'changed_by'
    ).all()

    booking_progress = booking.progress_updates.prefetch_related(
        'images'
    ).all()
    
    # Add-on Amount Update
    if request.method == 'POST' and request.POST.get('action') == 'update_addon':

        try:
            addon_amount = Decimal(
                request.POST.get('addon_amount', '0')
            )

            addon_reason = request.POST.get(
                'addon_reason', ''
            ).strip()

            if not addon_amount.is_finite() or addon_amount < 0:
                messages.error(
                    request,
                    "Invalid additional amount."
                )

            elif addon_amount > 0 and not addon_reason:
                messages.error(
                    request,
                    "Please enter a reason for the additional charge."
                )

            else:
                addon_amount = addon_amount.quantize(
                    Decimal('0.01'),
                    rounding=ROUND_HALF_UP
                )

                # Store old amount before updating
                # old_addon_amount = (
                #     booking.addon_amount or Decimal('0.00')
                # )

                # Update add-on details
                booking.addon_amount = addon_amount
                booking.addon_reason = (
                    addon_reason if addon_amount > 0 else ''
                )

                
                # Update total amount
                if booking.package_id:
                    base_amount = (
                        booking.package_price
                        if booking.package_price is not None
                        else booking.package.amount
                    )
                else:
                    base_amount = booking.service_price

                base_amount = base_amount or Decimal('0.00')

                discount_amount = (
                    booking.discount_amount or Decimal('0.00')
                )

                # Calculate final package price after discount
                final_package_price = base_amount - discount_amount

                # Add additional charges
                booking.total_amount = (
                    final_package_price + addon_amount
                )

                booking.save(update_fields=[
                    'addon_amount',
                    'addon_reason',
                    'total_amount',
                    'updated_at'
                ])

                # Update commission
                booking.calculate_commission()

                messages.success(
                    request,
                    "Additional charges updated successfully."
                )

        except (InvalidOperation, TypeError, ValueError):
            messages.error(
                request,
                "Invalid additional amount."
            )

        return redirect(
            'vendor_booking_detail',
            booking_id=booking_id
        )

    # Recent Activity
    recent_activities = []

    # Booking Placed
    recent_activities.append({
        'type': 'created',
        'date': booking.created_at,
        'title': 'Booking Placed',
        'by': str(booking.customer),
    })

    # Status Changes
    status_labels = dict(ServiceBooking_db.BOOKING_STATUS_CHOICES)

    for history in booking_status_history:
        recent_activities.append({
            'type': 'status',
            'date': history.changed_at,
            'title': f"Status changed to {status_labels.get(history.new_status, history.new_status)}",
            'by': str(history.changed_by) if history.changed_by else 'System',
            'description': history.note,
        })

    # Progress Updates
    for progress in booking_progress:

        images = []

        # Multiple uploaded images
        for progress_image in progress.images.all().order_by('created_at'):
            if progress_image.image:
                images.append(progress_image.image.url)

        # Single image (if available)
        if progress.image:
            images.insert(0, progress.image.url)

        recent_activities.append({
            'type': 'progress',
            'date': progress.created_at,
            'title': 'Progress Update',
            'status': progress.get_booking_status_display(),
            'description': progress.description,
            'by': 'Vendor',
            'images': images,
        })
    # Latest activity first
    recent_activities.sort(
        key=lambda x: x['date'],
        reverse=True
    )
   # Calculate Booking Amount Details

    if booking.package_id:
        base_amount = (
            booking.package_price
            if booking.package_price is not None
            else booking.package.amount
        )
    else:
        base_amount = booking.service_price

    base_amount = base_amount or Decimal('0.00')

    discount_amount = (
        booking.discount_amount or Decimal('0.00')
    )

    addon_amount = (
        booking.addon_amount or Decimal('0.00')
    )

    # FINAL PACKAGE PRICE AFTER DISCOUNT
    booking_package_final = (
        base_amount - discount_amount
        if booking.package_id else None
    )

    # EXPECTED TOTAL AMOUNT
    calculated_total_amount = (
        base_amount - discount_amount + addon_amount
    )

    # DISPLAY TOTAL AMOUNT
    display_total_amount = booking.total_amount or Decimal('0.00')


    # Commission calculation for display
    commission_rate = booking.commission_rate or Decimal('0.00')

    if commission_rate == 0 and booking.vendor and booking.vendor.plan:
        commission_rate = (
            booking.vendor.plan.commission_rate or Decimal('0.00')
        )

    admin_commission = (
        display_total_amount * commission_rate / Decimal('100')
    ).quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP
    )

    vendor_amount = display_total_amount - admin_commission
    context = {
        'booking': booking,
        'vendor': vendor,
        'booking_status_choices': ServiceBooking_db.BOOKING_STATUS_CHOICES,
        'payment_status_choices': ServiceBooking_db.PAYMENT_STATUS_CHOICES,
        'booking_status_history': booking_status_history,
        'booking_progress': booking_progress,

        'display_commission_rate': commission_rate,
        'display_admin_commission': admin_commission,
        'display_vendor_amount': vendor_amount,
        'recent_activities': recent_activities,
        'display_total_amount': display_total_amount,
        'booking_package_final': booking_package_final,
        'calculated_total_amount': calculated_total_amount,
    }
    return render(
        request,
        'vendor/vendor_booking_detail.html',
        context
    )

def vendor_booking_edit(request, booking_id):

    # Get vendor ID from session
    vendor_id = request.session.get('vendor_id')
    if not vendor_id:
        return redirect('vendor_login')
    # Get vendor object
    vendor = get_object_or_404(
        Vendor_db,
        id=vendor_id
    )
    # Get booking belonging to this vendor
    booking = get_object_or_404(
        ServiceBooking_db,
        booking_id=booking_id,
        vendor=vendor
    )
    if request.method != 'POST':
        return redirect(
            'vendor_booking_detail',
            booking_id=booking_id
        )
    # Terminal statuses
    if booking.booking_status in [
        'completed',
        'rejected',
        'cancelled'
    ]:
        messages.error(
            request,
            f"Bookings with {booking.booking_status} status cannot be updated."
        )
        return redirect(
            'vendor_booking_detail',
            booking_id=booking_id
        )
    # Cancellation request must be handled separately
    if booking.booking_status == 'cancel_requested':
        messages.error(
            request,
            "Please handle this booking through the cancellation process."
        )
        return redirect(
            'vendor_booking_detail',
            booking_id=booking_id
        )

    booking_status = request.POST.get('booking_status')
    vendor_note = request.POST.get(
        'vendor_note',
        ''
    ).strip()
    progress_images = request.FILES.getlist('progress_images')
    progress_description = request.POST.get(
        'progress_description',
        ''
    ).strip()
    # Validate status
    if booking_status not in dict(
        ServiceBooking_db.BOOKING_STATUS_CHOICES
    ):
        messages.error(request, "Invalid booking status.")
        return redirect(
            'vendor_booking_detail',
            booking_id=booking_id
        )

    # Vendor cannot directly cancel booking
    if booking_status == 'cancelled':
        messages.error(
            request,
            "Please use the cancellation process."
        )
        return redirect(
            'vendor_booking_detail',
            booking_id=booking_id
        )
    # Allowed status transitions
    allowed_transitions = {
        'pending': ['confirmed', 'rejected'],
        'confirmed': ['in_progress'],
        'in_progress': ['completed'],
    }
    old_status = booking.booking_status
    # Validate transition
    if booking_status != old_status:
        if booking_status not in allowed_transitions.get(
            old_status, []
        ):
            messages.error(
                request,
                f"Cannot change booking status from "
                f"{old_status} to {booking_status}."
            )
            return redirect(
                'vendor_booking_detail',
                booking_id=booking_id
            )
    # Update booking
    booking.booking_status = booking_status
    booking.vendor_note = vendor_note
    booking.save()
    # Save status history only when status changes
    if old_status != booking_status:
        ServiceBookingStatusHistory_db.objects.create(
            booking=booking,
            old_status=old_status,
            new_status=booking_status,
            changed_by=(
                request.user
                if request.user.is_authenticated
                else None
            ),
            note=vendor_note
        )
    # Save progress update if images or description are provided
    if progress_images or progress_description:
        progress_update = ServiceBookingProgress_db.objects.create(
            booking=booking,
            booking_status=booking_status,
            description=progress_description
        )
        # Save multiple images
        for image in progress_images:

            ServiceBookingProgressImage_db.objects.create(
                progress=progress_update,
                image=image
            )

    messages.success(
        request,
        "Service booking updated successfully."
    )

    # IMPORTANT: Keep this return outside the if condition
    return redirect(
        'vendor_booking_detail',
        booking_id=booking_id
    )
def vendor_booking_cancel(request, booking_id):

    if request.method != 'POST':
        return redirect('vendor_booking_detail', booking_id=booking_id)

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(Vendor_db, id=vendor_id)

    booking = get_object_or_404(
        ServiceBooking_db,
        booking_id=booking_id,
        vendor=vendor
    )

    # Cancellation allowed only before completion
    if booking.booking_status not in [
        'pending',
        'confirmed',
        'in_progress'
    ]:
        messages.error(request, "This booking cannot be cancelled.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    # Cancel booking
    booking.booking_status = 'cancelled'

    booking.refund_status = 'not_required'

    booking.save()

    if booking.refund_status == 'pending':
        messages.success(
            request,
            "Booking cancelled. Refund is pending."
        )
    else:
        messages.success(
            request,
            "Booking cancelled successfully."
        )

    return redirect('vendor_booking_detail', booking_id=booking_id)

def vendor_booking_refund(request, booking_id):

    if request.method != 'POST':
        return redirect('vendor_booking_detail', booking_id=booking_id)

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(Vendor_db, id=vendor_id)

    booking = get_object_or_404(
        ServiceBooking_db,
        booking_id=booking_id,
        vendor=vendor
    )

    # Refund only for cancelled and paid bookings
    if booking.booking_status != 'cancelled':
        messages.error(request, "Only cancelled bookings can be refunded.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    if booking.payment_status != 'paid':
        messages.error(request, "This booking has not been paid.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    if booking.refund_status in ['pending', 'refunded']:
        messages.error(request, "Refund has already been initiated.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    booking.refund_status = 'pending'
    booking.refund_note = request.POST.get('refund_note', '').strip()
    booking.save()

    messages.success(request, "Refund initiated. Refund is now pending.")

    return redirect('vendor_booking_detail', booking_id=booking_id)

def vendor_booking_mark_refunded(request, booking_id):

    if request.method != 'POST':
        return redirect('vendor_booking_detail', booking_id=booking_id)

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(Vendor_db, id=vendor_id)

    booking = get_object_or_404(
        ServiceBooking_db,
        booking_id=booking_id,
        vendor=vendor
    )

    if booking.booking_status != 'cancelled':
        messages.error(request, "Only cancelled bookings can be refunded.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    if booking.payment_status != 'paid':
        messages.error(request, "This booking is not eligible for refund.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    if booking.refund_status != 'pending':
        messages.error(request, "This booking is not awaiting a refund.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    try:
        refund_amount = Decimal(request.POST.get('refund_amount', '0'))
    except (InvalidOperation, TypeError):
        messages.error(request, "Invalid refund amount.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    if refund_amount <= 0 or refund_amount > booking.total_amount:
        messages.error(request, "Please enter a valid refund amount.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    refund_payment_method = request.POST.get(
        'refund_payment_method', ''
    ).strip()

    refund_transaction_id = request.POST.get(
        'refund_transaction_id', ''
    ).strip()

    if not refund_payment_method:
        messages.error(request, "Please select refund payment method.")
        return redirect('vendor_booking_detail', booking_id=booking_id)

    # Save refund details
    booking.refund_amount = refund_amount
    booking.refund_payment_method = refund_payment_method
    booking.refund_transaction_id = refund_transaction_id
    booking.refund_date = timezone.now()

    # Update refund/payment status
    booking.refund_status = 'refunded'
    booking.payment_status = 'refunded'

    # Keep refund note if provided
    refund_note = request.POST.get('refund_note', '').strip()
    if refund_note:
        booking.refund_note = refund_note

    booking.save()

    messages.success(request, "Booking refund marked as completed.")

    return redirect('vendor_booking_detail', booking_id=booking_id)

def vendor_refunded_bookings(request):

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(Vendor_db, id=vendor_id)

    bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        refund_status__in=['pending', 'refunded']
    ).select_related(
        'customer',
        'service'
    ).order_by('-updated_at')

    # Search
    search = request.GET.get('search', '').strip()

    if search:
        bookings = bookings.filter(
            Q(booking_id__icontains=search) |
            Q(service_name__icontains=search) |
            Q(customer__full_name__icontains=search)
        )

    # Refund Date Filter
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if start_date:
        bookings = bookings.filter(
            refund_date__date__gte=start_date
        )

    if end_date:
        bookings = bookings.filter(
            refund_date__date__lte=end_date
        )

    # Pagination
    paginator = Paginator(bookings, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'bookings': page_obj,
        'search': search,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(
        request,
        'vendor/refunded_bookings.html',
        context
    )
# def vendor_booking_cancel(request, booking_id):

#     if request.method != 'POST':
#         return redirect('vendor_booking_detail', booking_id=booking_id)

#     vendor_id = request.session.get('vendor_id')

#     if not vendor_id:
#         return redirect('vendor_login')

#     vendor = get_object_or_404(Vendor_db, id=vendor_id)

#     booking = get_object_or_404(
#         ServiceBooking_db,
#         booking_id=booking_id,
#         vendor=vendor
#     )

#     # Only these statuses can be cancelled
#     if booking.booking_status not in [
#         'pending',
#         'confirmed',
#         'in_progress'
#     ]:
#         messages.error(request, "This booking cannot be cancelled.")
#         return redirect('vendor_booking_detail', booking_id=booking_id)

#     # Update booking status
#     booking.booking_status = 'cancelled'
#     booking.save(update_fields=['booking_status'])

#     messages.success(request, "Booking cancelled successfully.")

#     return redirect('vendor_booking_detail', booking_id=booking_id)

def vendor_export_all_bookings(request):

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(
        Vendor_db,
        id=vendor_id
    )

    # Vendor bookings
    bookings = ServiceBooking_db.objects.filter(
        vendor=vendor
    ).order_by('-created_at')

    # Search filter
    search_query = request.GET.get('search', '').strip()

    # Date filter
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    if start_date:
        bookings = bookings.filter(
            created_at__date__gte=start_date
        )

    if end_date:
        bookings = bookings.filter(
            created_at__date__lte=end_date
        )

    # Get booking records
    bookings = list(bookings)

    # Search across booking details
    if search_query:

        search_text = search_query.lower()

        filtered_bookings = []

        for booking in bookings:

            customer = getattr(booking, 'customer', None)
            service = getattr(booking, 'service', None)

            customer_name = (
                getattr(customer, 'full_name', None)
                or str(customer or '')
            )

            service_name = (
                getattr(service, 'name', None)
                or getattr(service, 'service_name', None)
                or str(service or '')
            )

            payment_status = (
                booking.get_payment_status_display()
                if hasattr(booking, 'get_payment_status_display')
                else getattr(booking, 'payment_status', '')
            )

            booking_status = booking.get_booking_status_display()

            searchable_values = [
                booking.booking_id,
                booking.created_at,
                customer_name,
                service_name,
                getattr(booking, 'service_date', ''),
                getattr(booking, 'total_amount', ''),
                payment_status,
                booking_status
            ]

            if any(
                search_text in str(value).lower()
                for value in searchable_values
            ):
                filtered_bookings.append(booking)

        bookings = filtered_bookings

    # Create Excel workbook
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Bookings"

    headers = [
        'Booking ID',
        'Booking Date',
        'Customer',
        'Service',
        'Service Date',
        'Total',
        'Payment Status',
        'Booking Status',
    ]

    worksheet.append(headers)

    # Header styling
    for cell in worksheet[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            start_color="1565C0",
            end_color="1565C0",
            fill_type="solid"
        )

        cell.alignment = Alignment(
            horizontal="center"
        )

    # Add booking data
    for booking in bookings:

        customer = getattr(booking, 'customer', None)
        service = getattr(booking, 'service', None)

        customer_name = (
            getattr(customer, 'full_name', None)
            or str(customer or 'Guest')
        )

        service_name = (
            getattr(service, 'name', None)
            or getattr(service, 'service_name', None)
            or str(service or '')
        )

        booking_date = (
            booking.created_at.strftime('%Y-%m-%d %H:%M:%S')
            if booking.created_at else ''
        )

        service_date = (
            booking.service_date.strftime('%Y-%m-%d %H:%M:%S')
            if getattr(booking, 'service_date', None)
            else ''
        )

        payment_status = (
            booking.get_payment_status_display()
            if hasattr(booking, 'get_payment_status_display')
            else getattr(booking, 'payment_status', '')
        )

        booking_status = booking.get_booking_status_display()

        worksheet.append([
            booking.booking_id,
            booking_date,
            customer_name,
            service_name,
            service_date,
            float(booking.total_amount)
            if booking.total_amount else 0,
            payment_status,
            booking_status,
        ])

    # Auto column width
    for column in worksheet.columns:

        max_length = max(
            (len(str(cell.value)) for cell in column if cell.value),
            default=0
        )

        worksheet.column_dimensions[
            column[0].column_letter
        ].width = max_length + 3

    # Freeze header row and enable filter
    worksheet.freeze_panes = 'A2'
    worksheet.auto_filter.ref = worksheet.dimensions

    # Create response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="vendor_bookings.xlsx"'
    )

    workbook.save(response)

    return response
# --------------orders--------------------------

def vendor_orders(request):

    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(Vendor_db, id=vendor_id)
    # All vendor orders
    quotation_items = OrderItem_db.objects.filter(
        order_id=OuterRef('pk'),
        vendor=vendor,
        quantity__gte=F('product__min_order_quantity')
    )
    cancellation_requests = OrderCancellationRequest_db.objects.filter(
        order_item__order_id=OuterRef('pk'),
        order_item__vendor=vendor,
        request_status='pending'
    )
    all_orders = Order_db.objects.filter(
        vendor=vendor,
        order_type='vendor'
    ).select_related(
        'customer'
    ).annotate(
        is_quotation_order=Exists(quotation_items),
        has_cancellation_request=Exists(cancellation_requests)
    ).order_by('-created_at')
    
    # all_orders = Order_db.objects.filter(
    #     vendor=vendor
    # ).select_related('customer').order_by('-created_at')

    # KPI counts
    pending_count = all_orders.filter(order_status='pending').count()
    confirmed_count = all_orders.filter(order_status='confirmed').count()
    processing_count = all_orders.filter(order_status='processing').count()
    shipped_count = all_orders.filter(order_status='shipped').count()
    delivered_count = all_orders.filter(order_status='delivered').count()
    cancelled_count = all_orders.filter(order_status='cancelled').count()
    returned_count = all_orders.filter(order_status='returned').count()
    # Order View Filter
    selected_view = request.GET.get('view', 'recent')

    if selected_view not in ['recent', 'all']:
        selected_view = 'recent'

    # Order Status Filter
    selected_status = request.GET.get('status', 'all')

    orders = all_orders

    if selected_status in [
        'pending',
        'confirmed',
        'processing',
        'shipped',
        'delivered',
        'cancelled',
        'returned',
        'refunded'
    ]:
        orders = orders.filter(order_status=selected_status)
    else:
        selected_status = 'all'
    # Date filter
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    # orders = all_orders

    if start_date:
        orders = orders.filter(created_at__date__gte=start_date)

    if end_date:
        orders = orders.filter(created_at__date__lte=end_date)

    # Global Search
    search_query = request.GET.get('search', '').strip()
    if search_query:

        orders = orders.annotate(
            created_date_text=Cast('created_at', output_field=CharField()),
            total_amount_text=Cast('total_amount', output_field=CharField()),
        ).filter(
            Q(order_id__icontains=search_query) |
            Q(order_number__icontains=search_query) |
            Q(created_date_text__icontains=search_query) |
            Q(customer__full_name__icontains=search_query) |
            Q(total_amount_text__icontains=search_query) |
            Q(payment_status__icontains=search_query) |
            Q(items__product__name__icontains=search_query) |
            Q(tracking_number__icontains=search_query) |
            Q(order_status__icontains=search_query)
        ).distinct()
    # Order Type Filter
    selected_order_type = request.GET.get('order_type', '').strip()
    if selected_order_type == 'quotation':
        orders = orders.filter(is_quotation_order=True)
    elif selected_order_type == 'normal':
        orders = orders.filter(is_quotation_order=False)
    # Recent Orders - Latest 50 only
    orders = orders[:50]

    paginator = Paginator(orders, 50)
    page_number = request.GET.get('page')
    orders = paginator.get_page(page_number)

    context = {
        'orders': orders,
        'search_query': search_query,
        'pending_count': pending_count,
        'cancelled_count': cancelled_count,
        'shipped_count': shipped_count,
        'confirmed_count': confirmed_count,
        'returned_count': returned_count,
        'delivered_count': delivered_count,
        'processing_count': processing_count,

        'order_status_choices': Order_db.ORDER_STATUS_CHOICES,
        'payment_status_choices': Order_db.PAYMENT_STATUS_CHOICES,
        'shipping_status_choices': Order_db.SHIPPING_STATUS_CHOICES,

        'start_date': start_date,
        'end_date': end_date,

        'selected_order_type': selected_order_type,
        'selected_status': selected_status,
    }
    return render(request, 'vendor/vendor_orders.html', context)

def vendor_all_orders(request):
    vendor_id = request.session.get('vendor_id')
    if not vendor_id:
        return redirect('vendor_login')
    vendor = get_object_or_404(Vendor_db, id=vendor_id)
    # All Vendor Orders
    quotation_items = OrderItem_db.objects.filter(
        order_id=OuterRef('pk'),
        vendor=vendor,
        quantity__gte=F('product__min_order_quantity')
    )
    orders = Order_db.objects.filter(
        vendor=vendor,
        order_type='vendor'
    ).select_related(
        'customer'
    ).annotate(
        is_quotation_order=Exists(quotation_items)
    ).order_by('-created_at')
    # Date Filter
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    if start_date:
        orders = orders.filter(created_at__date__gte=start_date)

    if end_date:
        orders = orders.filter(created_at__date__lte=end_date)

    customer_list = Customer_db.objects.filter(
        orders__vendor=vendor,
        full_name__isnull=False
    ).exclude(
        full_name=''
    ).distinct().order_by('full_name')
    # Global Search
    search_query = request.GET.get('search', '').strip()
    if search_query:
        orders = orders.annotate(
            created_date_text=Cast(
                'created_at',
                output_field=CharField()
            ),
            total_amount_text=Cast(
                'total_amount',
                output_field=CharField()
            )
        ).filter(
            Q(order_id__icontains=search_query) |
            Q(order_number__icontains=search_query) |
            Q(created_date_text__icontains=search_query) |
            Q(customer__full_name__icontains=search_query) |
            Q(total_amount_text__icontains=search_query) |
            Q(payment_status__icontains=search_query) |
            Q(items__product__name__icontains=search_query) |
            Q(tracking_number__icontains=search_query) |
            Q(order_status__icontains=search_query)
        ).distinct()
    # Order Status Filter
    selected_status = request.GET.get('status', '').strip()
    if selected_status:
        orders = orders.filter(order_status=selected_status)
    # Payment Status Filter
    selected_payment = request.GET.get('payment_status', '').strip()
    if selected_payment:
        orders = orders.filter(payment_status=selected_payment)
    # Shipping Status Filter
    selected_shipping = request.GET.get('shipping_status', '').strip()

    if selected_shipping:
        orders = orders.filter(shipping_status=selected_shipping)
    # Order Type Filter
    selected_order_type = request.GET.get('order_type', '').strip()
    if selected_order_type == 'quotation':
        orders = orders.filter(is_quotation_order=True)

    elif selected_order_type == 'normal':
        orders = orders.filter(is_quotation_order=False)

    # Customer Filter
    selected_customer = request.GET.get('customer', '').strip()

    if selected_customer:
        orders = orders.filter(customer_id=selected_customer)
    # =================================
    # EXPORT DATA (JSON RESPONSE)
    # =================================

    if request.GET.get('export') == '1':

        export_orders = orders.select_related(
            'customer'
        ).prefetch_related('items')

        headers = [
            'Order ID',
            'Order Date',
            'Customer Name',
            'Order Type',
            'Products',
            'Subtotal',
            'Discount',
            'Tax',
            'Shipping Charge',
            'Total Amount',
            'Payment Method',
            'Payment Status',
            'Order Status',
            'Shipping Status',
        ]

        rows = []

        for order in export_orders:

            product_names = [
                item.product_name
                for item in order.items.all()
                if item.product_name
            ]

            rows.append([
                order.order_number,
                order.created_at,
                order.customer.full_name if order.customer else 'Guest',
                'B2B' if order.is_quotation_order else 'B2C',
                '\n'.join(product_names),
                order.subtotal,
                order.discount_amount,
                order.tax_amount,
                order.shipping_charge,
                order.total_amount,
                order.get_payment_method_display(),
                order.get_payment_status_display(),
                order.get_order_status_display(),
                order.get_shipping_status_display(),
            ])

        return JsonResponse(
            {
                'headers': headers,
                'rows': rows,
                'total_orders': len(rows),
            },
            encoder=DjangoJSONEncoder
        )
    # Pagination
    paginator = Paginator(orders, 50)
    page_number = request.GET.get('page')
    orders = paginator.get_page(page_number)

    context = {
        'orders': orders,
        'search_query': search_query,

        'selected_status': selected_status,
        'selected_payment': selected_payment,
        'selected_shipping': selected_shipping,
        'selected_order_type': selected_order_type,

        'start_date': start_date,
        'end_date': end_date,

        'order_status_choices': Order_db.ORDER_STATUS_CHOICES,
        'payment_status_choices': Order_db.PAYMENT_STATUS_CHOICES,
        'shipping_status_choices': Order_db.SHIPPING_STATUS_CHOICES,

        'customer_list':customer_list,
    }

    return render(
        request,
        'vendor/vendor_all_orders.html',
        context
    )
# def vendor_orders(request):
#     vendor_id = request.session.get('vendor_id')
#     if not vendor_id:
#         return redirect('vendor_login')
#     vendor = get_object_or_404(Vendor_db, id=vendor_id)
#     # orders = Order_db.objects.filter(
#     #     items__product__vendor=vendor
#     # ).distinct().select_related('customer').order_by('-created_at')
#     orders = Order_db.objects.filter(
#         vendor=vendor
#     ).select_related('customer').order_by('-created_at')
#     context = {
#         'orders':           orders,
#         'refund_count':     orders.filter(payment_status='refunded').count(),
#         'cancelled_count':  orders.filter(order_status='cancelled').count(),
#         'shipped_count':    orders.filter(order_status='shipped').count(),
#         'delivering_count': orders.filter(shipping_status='out_for_delivery').count(),
#         'review_count':     orders.filter(order_status='pending').count(),
#         'unpaid_count':     orders.filter(payment_status='unpaid').count(),
#         'delivered_count':  orders.filter(order_status='delivered').count(),
#         'processing_count': orders.filter(order_status='processing').count(),
#         'order_status_choices': Order_db.ORDER_STATUS_CHOICES,
#         'payment_status_choices': Order_db.PAYMENT_STATUS_CHOICES,
#         'shipping_status_choices': Order_db.SHIPPING_STATUS_CHOICES,
#     }
#     return render(request, 'vendor/vendor_orders.html', context)

@vendor_login_required
def vendor_order_detail(request, order_id):

    vendor = request.vendor

    # Vendor can access orders containing their own products,
    # including mixed orders
    order = get_object_or_404(
        Order_db.objects
        .filter(
            order_id=order_id,
            items__vendor=vendor
        )
        .select_related(
            'customer', 'vendor', 'coupon',
            'gift_card', 'vendor__plan'
        )
        .distinct()
    )

    # Only this vendor's products
    vendor_items = order.items.filter(
        vendor=vendor
    ).select_related('product')

    # Check whether this vendor has already submitted a refund request
    existing_refund_request = OrderRefundRequest_db.objects.filter(
        order=order,
        vendor=vendor
    ).first()

    # Refund eligibility
    can_request_refund = (
        order.order_status == 'cancelled'
        and order.payment_status == 'paid'
        and vendor_items.exists()
        and existing_refund_request is None
    )

    status_history = OrderStatusHistory_db.objects.filter(
        order=order
    ).select_related('changed_by')

    allowed_transitions = {
        'pending': ['confirmed'],
        'confirmed': ['processing'],
        'processing': ['shipped'],
        'shipped': ['delivered'],
        'delivered': [],
        'cancelled': [],
        'returned': [],
        'refunded': [],
    }

    context = {
        'order': order,
        'vendor_items': vendor_items,
        'vendor': vendor,

        'order_status_choices': Order_db.ORDER_STATUS_CHOICES,
        'payment_status_choices': Order_db.PAYMENT_STATUS_CHOICES,
        'shipping_status_choices': Order_db.SHIPPING_STATUS_CHOICES,

        'status_history': status_history,

        'allowed_order_transitions': allowed_transitions.get(
            order.order_status, []
        ),

        'can_request_refund': can_request_refund,
        'existing_refund_request': existing_refund_request,
    }

    return render(
        request,
        'vendor/vendor_order_detail.html',
        context
    )

@vendor_login_required
def vendor_order_edit(request, order_id):
    vendor = request.vendor

    try:
        order = Order_db.objects.get(
            order_id=order_id,
            vendor=vendor,
            order_type='vendor'
        )
    except Order_db.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect('vendor_orderss')

    if request.method != 'POST':
        return redirect(
            'vendor_order_detailss',
            order_id=order_id
        )

    # Terminal statuses
    if order.order_status in [
        'cancelled', 'delivered', 'returned', 'refunded'
    ]:
        messages.error(
            request,
            f"Orders with {order.order_status} status cannot be updated."
        )
        return redirect(
            'vendor_order_detailss',
            order_id=order_id
        )

    # ==================================
    # 1. ORDER STATUS UPDATE
    # ==================================
    if 'order_status' in request.POST:

        new_status = request.POST.get('order_status')
        note = request.POST.get('note', '').strip()

        if new_status not in dict(Order_db.ORDER_STATUS_CHOICES):
            messages.error(request, "Invalid order status.")
            return redirect(
                'vendor_order_detailss',
                order_id=order_id
            )

        allowed_transitions = {
            'pending': ['confirmed'],
            'confirmed': ['processing'],
            'processing': ['shipped'],
            'shipped': ['delivered'],
        }

        old_status = order.order_status

        if new_status not in allowed_transitions.get(old_status, []):
            messages.error(
                request,
                f"Cannot change order status from {old_status} to {new_status}."
            )
            return redirect(
                'vendor_order_detailss',
                order_id=order_id
            )

        if new_status == 'delivered' and order.shipping_status != 'delivered':
            messages.error(
                request,
                "Shipping status must be Delivered before completing the order."
            )
            return redirect(
                'vendor_order_detailss',
                order_id=order_id
            )

        order.order_status = new_status
        order.save(update_fields=['order_status'])

        OrderStatusHistory_db.objects.create(
            order=order,
            old_status=old_status,
            new_status=new_status,
            changed_by=None,
            note=note or f"Order status updated by {vendor.name}"
        )

        messages.success(
            request,
            "Order status updated successfully!"
        )

    # ==================================
    # 2. SHIPPING STATUS UPDATE
    # ==================================
    elif 'shipping_status' in request.POST:

        new_shipping_status = request.POST.get('shipping_status')

        tracking_number = request.POST.get(
            'tracking_number', ''
        ).strip()

        shipping_carrier = request.POST.get(
            'shipping_carrier', ''
        ).strip()

        if new_shipping_status not in dict(Order_db.SHIPPING_STATUS_CHOICES):
            messages.error(request, "Invalid shipping status.")
            return redirect(
                'vendor_order_detailss',
                order_id=order_id
            )

        allowed_shipping_transitions = {
            'not_shipped': ['dispatched'],
            'processing': ['dispatched'],
            'dispatched': ['in_transit', 'failed'],
            'in_transit': ['out_for_delivery', 'failed'],
            'out_for_delivery': ['delivered', 'failed'],
            'failed': ['dispatched'],
            'delivered': [],
            'returned': [],
        }

        old_shipping_status = order.shipping_status

        if new_shipping_status not in allowed_shipping_transitions.get(
            old_shipping_status, []
        ):
            messages.error(
                request,
                f"Cannot change shipping status from "
                f"{old_shipping_status} to {new_shipping_status}."
            )
            return redirect(
                'vendor_order_detailss',
                order_id=order_id
            )

        order.shipping_status = new_shipping_status
        order.tracking_number = tracking_number
        order.shipping_carrier = shipping_carrier

        order.save(update_fields=[
            'shipping_status',
            'tracking_number',
            'shipping_carrier'
        ])

        messages.success(
            request,
            "Shipping details updated successfully!"
        )

    else:
        messages.error(request, "Invalid update request.")

    return redirect(
        'vendor_order_detailss',
        order_id=order_id
    )

# ---refund view------

# @require_POST
# def vendor_order_refund(request, order_id):
#     vendor_id = request.session.get('vendor_id')
#     if not vendor_id:
#         return redirect('vendor_login')

#     vendor = get_object_or_404(Vendor_db, id=vendor_id)

#     order = get_object_or_404(
#         Order_db,
#         order_id=order_id,
#         vendor=vendor
#     )
#     # Prevent duplicate refund request
#     if order.refund_status in ['pending', 'refunded']:
#         messages.error(request, "Refund has already been requested.")
#         return redirect('vendor_order_detailss', order_id=order.order_id)
#     # Paid orders only
#     if order.payment_status != 'paid':
#         messages.error(request, "Only paid orders can be refunded.")
#         return redirect('vendor_order_detailss', order_id=order.order_id)

#     # Get refund amount
#     try:
#         refund_amount = Decimal(
#             request.POST.get('refund_amount', '').strip()
#         )
#     except (InvalidOperation, ValueError):
#         messages.error(request, "Please enter a valid refund amount.")
#         return redirect('vendor_order_detailss', order_id=order.order_id)

#     # Check refund amount
#     if refund_amount <= 0:
#         messages.error(request, "Refund amount must be greater than zero.")
#         return redirect('vendor_order_detailss', order_id=order.order_id)

#     # Refund amount cannot exceed order amount
#     if refund_amount > order.total_amount:
#         messages.error(
#             request,
#             f"Refund amount cannot exceed the order amount (₹{order.total_amount})."
#         )
#         return redirect('vendor_order_detailss', order_id=order.order_id)

#     # Save refund details
#     with transaction.atomic():
#         order.refund_status = 'pending'
#         order.refund_amount = refund_amount
#         order.refund_date = None
#         order.refund_transaction_id = request.POST.get(
#             'refund_transaction_id', ''
#         ).strip()
#         order.refund_note = request.POST.get(
#             'refund_note', ''
#         ).strip()

#         # Refund actually completed alla
#         order.payment_status = 'paid'

#         order.save()

#     messages.success(request, "Refund confirmed successfully.")

#     return redirect('vendor_order_detailss', order_id=order.order_id)

# @require_POST
# def vendor_mark_refunded(request, order_id):
#     vendor_id = request.session.get('vendor_id')

#     if not vendor_id:
#         return redirect('vendor_login')

#     vendor = get_object_or_404(Vendor_db, id=vendor_id)

#     order = get_object_or_404(
#         Order_db,
#         order_id=order_id,
#         vendor=vendor
#     )

#     if order.refund_status != 'pending':
#         messages.error(request, "This order is not awaiting a refund.")
#         return redirect('vendor_order_detailss', order_id=order.order_id)

#     refund_method = request.POST.get('refund_method', '').strip()
#     transaction_id = request.POST.get('refund_transaction_id', '').strip()

#     if not refund_method or not transaction_id:
#         messages.error(request, "Payment method and transaction ID are required.")
#         return redirect('vendor_order_detailss', order_id=order.order_id)

#     with transaction.atomic():
#         order.refund_status = 'refunded'
#         order.payment_status = 'refunded'
#         order.refund_date = timezone.now()

#         order.refund_method = refund_method
#         order.refund_transaction_id = transaction_id

#         order.save()

#     messages.success(request, "Refund marked as completed.")

#     return redirect('vendor_order_detailss', order_id=order.order_id)


@vendor_login_required
def vendor_refunds(request):

    vendor = request.vendor

    # Existing refund requests: Cancellation + Product Return
    refunds = list(
        OrderRefundRequest_db.objects.filter(
            vendor=vendor
        ).select_related(
            'order',
            'order__customer',
            'sales_return'
        ).order_by('-requested_at')
    )

    # Eligible cancelled orders without cancellation refund request
    eligible_orders = Order_db.objects.filter(
        order_status='cancelled',
        payment_status='paid',
        items__vendor=vendor,
        items__product__added_by_admin=False
    ).exclude(
        Q(
            refund_requests__vendor=vendor,
            refund_requests__sales_return__isnull=True
        )
    ).distinct().select_related(
        'customer'
    ).prefetch_related('items__product')

    for order in eligible_orders:

        vendor_amount = sum(
            (
                item.line_total
                for item in order.items.all()
                if item.vendor_id == vendor.id
                and item.product
                and not item.product.added_by_admin
            ),
            Decimal('0.00')
        )

        refunds.append({
            'order': order,
            'refund_amount': vendor_amount,
            'request_status': 'not_requested',
            'refund_status': 'not_requested',
            'requested_at': None,
            'refund_date': None,
            'refund_transaction_id': '',
            'is_eligible': True,
        })

    # Eligible received product returns without refund request
    eligible_returns = SalesReturn.objects.filter(
        vendor=vendor,
        return_status='received',
        order__payment_status='paid'
    ).exclude(
        refund_requests__sales_return_id=F('id'),
        refund_requests__vendor=vendor
    ).select_related(
        'order',
        'customer'
    ).prefetch_related(
        'items'
    )

    for sales_return in eligible_returns:

        refunds.append({
            'order': sales_return.order,
            'sales_return': sales_return,
            'refund_amount': sales_return.grand_total,
            'request_status': 'pending',
            'refund_status': 'pending',
            'requested_at': sales_return.date,
            'refund_date': None,
            'refund_transaction_id': '',
            'is_eligible': True,
            'is_sales_return': True,
        })

    refunds.sort(
        key=lambda x: str(
            x.get('requested_at') if isinstance(x, dict)
            else x.requested_at
        ),
        reverse=True
    )
    # Search
    search_query = request.GET.get('search', '').strip()

    if search_query:
        filtered_refunds = []

        for refund in refunds:

            order = (
                refund['order']
                if isinstance(refund, dict)
                else refund.order
            )

            customer_name = (
                order.customer.full_name
                if order and order.customer else ''
            )

            order_id = order.order_id if order else ''
            order_number = order.order_number if order else ''

            return_number = ''

            if isinstance(refund, dict):
                sales_return = refund.get('sales_return')
            else:
                sales_return = refund.sales_return

            if sales_return:
                return_number = sales_return.return_number or ''

            if (
                search_query.lower() in str(order_id).lower()
                or search_query.lower() in str(order_number).lower()
                or search_query.lower() in str(customer_name).lower()
                or search_query.lower() in str(return_number).lower()
            ):
                filtered_refunds.append(refund)

        refunds = filtered_refunds

    context = {
        'vendor': vendor,
        'refunds': refunds,
        'search_query': search_query,
    }

    return render(
        request,
        'vendor/vendor_refunds.html',
        context
    )

@vendor_login_required
@require_POST
def vendor_request_refund(request, order_id):

    vendor = request.vendor
    action = request.POST.get('action')
    return_id = request.POST.get('return_id')

    # ==========================================
    # PRODUCT RETURN REFUND ACCEPT / REJECT
    # ==========================================
    if return_id:

        if action not in ['accept', 'reject']:
            messages.error(request, "Invalid return refund action.")
            return redirect('vendor_refunds')

        with transaction.atomic():

            sales_return = get_object_or_404(
                SalesReturn.objects.select_for_update().select_related('order'),
                pk=return_id,
                vendor=vendor,
                order__order_id=order_id,
                return_status='received'
            )

            if not sales_return.order:
                messages.error(request, "Related order not found.")
                return redirect('vendor_refunds')

            if sales_return.order.payment_status != 'paid':
                messages.error(
                    request,
                    "Refund is available only for paid orders."
                )
                return redirect('vendor_refunds')

            existing_request = OrderRefundRequest_db.objects.filter(
                sales_return=sales_return
            ).exists()

            if existing_request:
                messages.warning(
                    request,
                    "Refund request already exists for this return."
                )
                return redirect('vendor_refunds')

            if action == 'accept':

                sales_return.return_status = 'accepted'

                sales_return.save(update_fields=[
                    'return_status',
                    'updated_at'
                ])

                OrderRefundRequest_db.objects.create(
                    order=sales_return.order,
                    vendor=vendor,
                    sales_return=sales_return,
                    refund_amount=sales_return.grand_total,
                    request_status='accepted',
                    refund_status='pending',
                    refund_requested=True,
                    request_note=(
                        f"Product return refund accepted by vendor: "
                        f"{vendor.shop_name}. Sent to Admin for processing."
                    )
                )

                messages.success(
                    request,
                    "Product return accepted. Refund request sent to Admin."
                )

            else:

                sales_return.return_status = 'rejected'

                sales_return.save(update_fields=[
                    'return_status',
                    'updated_at'
                ])

                messages.success(
                    request,
                    "Product return refund rejected successfully."
                )

        return redirect('vendor_refunds')

    # ==========================================
    # EXISTING ORDER CANCELLATION REFUND
    # ==========================================
    if action not in ['accept', 'reject']:
        messages.error(request, "Invalid refund action.")
        return redirect('vendor_refunds')

    with transaction.atomic():

        order = get_object_or_404(
            Order_db.objects.select_for_update().filter(
                order_id=order_id,
                items__vendor=vendor
            ).distinct()
        )

        if order.order_status != 'cancelled':
            messages.error(request, "Only cancelled orders are eligible.")
            return redirect('vendor_refunds')

        if order.payment_status != 'paid':
            messages.error(
                request,
                "Refund is not eligible for this payment status."
            )
            return redirect('vendor_refunds')

        vendor_items = order.items.filter(
            vendor=vendor,
            product__added_by_admin=False
        )

        if not vendor_items.exists():
            messages.error(request, "No products found for this vendor.")
            return redirect('vendor_refunds')

        refund_request = OrderRefundRequest_db.objects.select_for_update().filter(
            order=order,
            vendor=vendor,
            sales_return__isnull=True
        ).first()

        if not refund_request:
            messages.error(request, "No refund request found for this order.")
            return redirect('vendor_refunds')

        if refund_request.request_status != 'pending':
            messages.warning(
                request,
                "You have already responded to this request."
            )
            return redirect('vendor_refunds')

        refund_amount = sum(
            (item.line_total for item in vendor_items),
            Decimal('0.00')
        )

        refund_request.refund_amount = refund_amount

        if action == 'accept':

            refund_request.request_status = 'accepted'
            refund_request.refund_status = 'pending'
            refund_request.refund_requested = True
            refund_request.request_note = (
                f"Refund accepted by vendor: {vendor.shop_name}. "
                "Sent to Admin for approval."
            )

            messages.success(
                request,
                "Refund request accepted and sent to Admin."
            )

        else:

            refund_request.request_status = 'rejected'
            refund_request.refund_requested = False
            refund_request.request_note = (
                f"Refund rejected by vendor: {vendor.shop_name}."
            )

            messages.success(
                request,
                "Refund request rejected successfully."
            )

        refund_request.save()

    return redirect('vendor_refunds')

@vendor_login_required
def vendor_get_refund_details(request, refund_type, pk):

    vendor = request.vendor

    if refund_type == 'cancellation':

        refund_request = get_object_or_404(
            OrderRefundRequest_db.objects.select_related(
                'order',
                'order__customer'
            ).filter(
                order__pk=pk,
                vendor=vendor,
                sales_return__isnull=True
            )
        )

        order = refund_request.order

        order_date = getattr(order, 'created_at', None)

        data = {
            'type': 'cancellation',

            # Reference Details
            'reference_number': order.order_id or '',
            'order_number': order.order_id or '',

            # Customer Details
            'customer_name': (
                getattr(order.customer, 'full_name', '')
                if order.customer else ''
            ),
            # Cancellation Details
            'cancellation_date': (
                order.cancelled_at.strftime('%d-%m-%Y')
                if order.cancelled_at else ''
            ),
            'cancellation_reason': order.cancellation_reason or '',
            # Order Details
            'order_date': (
                order_date.strftime('%d-%m-%Y')
                if order_date else ''
            ),
            'date': (
                order_date.strftime('%d-%m-%Y')
                if order_date else ''
            ),
            'order_status': order.order_status or '',
            'payment_status': order.payment_status or '',

            # Return Details
            'return_id': '',
            'return_number': '',
            'return_date': '',
            'return_status': '',
            'return_reason': '',

            # Refund Details
            'refund_amount': str(refund_request.refund_amount or 0),
            'request_date': (
                refund_request.requested_at.strftime('%d-%m-%Y %I:%M %p')
                if refund_request.requested_at else ''
            ),
            'refund_date': (
                refund_request.refund_date.strftime('%d-%m-%Y %I:%M %p')
                if refund_request.refund_date else ''
            ),
            'refund_request_status': refund_request.request_status or '',
            'refund_status': refund_request.refund_status or '',
            'transaction_id': refund_request.refund_transaction_id or '',
        }

    elif refund_type == 'return':

        sales_return = get_object_or_404(
            SalesReturn.objects.select_related(
                'order',
                'customer'
            ),
            pk=pk,
            vendor=vendor
        )

        refund_request = OrderRefundRequest_db.objects.filter(
            sales_return=sales_return,
            vendor=vendor
        ).first()

        order = sales_return.order

        data = {
            'type': 'return',

            # Reference Details
            'reference_number': sales_return.return_number or '',
            'order_number': order.order_id if order else '',

            # Customer Details
            'customer_name': (
                getattr(sales_return.customer, 'full_name', '')
                if sales_return.customer else ''
            ),

            # Order Details
            'order_date': (
                order.created_at.strftime('%d-%m-%Y')
                if order and getattr(order, 'created_at', None) else ''
            ),
            'date': (
                order.created_at.strftime('%d-%m-%Y')
                if order and getattr(order, 'created_at', None) else ''
            ),
            'order_status': order.order_status if order else '',
            'payment_status': order.payment_status if order else '',

            # Return Details
            'return_id': sales_return.pk,
            'return_number': sales_return.return_number or '',
            'return_date': (
                sales_return.date.strftime('%d-%m-%Y')
                if sales_return.date else ''
            ),
            'return_status': sales_return.return_status or '',
            'return_reason': sales_return.return_reason or '',

            # Refund Details
            'refund_amount': str(
                refund_request.refund_amount
                if refund_request else sales_return.grand_total or 0
            ),
            'request_date': (
                refund_request.requested_at.strftime('%d-%m-%Y %I:%M %p')
                if refund_request and refund_request.requested_at else ''
            ),
            'refund_date': (
                refund_request.refund_date.strftime('%d-%m-%Y %I:%M %p')
                if refund_request and refund_request.refund_date else ''
            ),
            'refund_request_status': (
                refund_request.request_status
                if refund_request else 'not_requested'
            ),
            'refund_status': (
                refund_request.refund_status
                if refund_request else 'not_requested'
            ),
            'transaction_id': (
                refund_request.refund_transaction_id or ''
                if refund_request else ''
            ),
        }

    else:
        return JsonResponse(
            {'error': 'Invalid refund type.'},
            status=400
        )

    return JsonResponse(data)

# @vendor_login_required
# def vendor_order_edit(request, order_id):

#     vendor = request.vendor

#     try:
#         order = Order_db.objects.get(
#             order_id=order_id,
#             vendor=vendor
#         )
#     except Order_db.DoesNotExist:
#         messages.error(request, "Order not found.")
#         return redirect('vendor_orderss')

#     if request.method == 'POST':

#         order_status = request.POST.get('order_status')
#         payment_status = request.POST.get('payment_status')
#         shipping_status = request.POST.get('shipping_status')

#         tracking_number = request.POST.get('tracking_number', '').strip()

#         if order_status not in dict(Order_db.ORDER_STATUS_CHOICES):
#             messages.error(request, "Invalid order status.")
#             return redirect('vendor_order_detailss', order_id=order_id)

#         if order.order_status == 'cancelled':
#             messages.error(
#                 request,
#                 "Cancelled orders cannot be updated."
#             )
#             return redirect(
#                 'vendor_order_detailss',
#                 order_id=order_id
#             )

#         if payment_status not in dict(Order_db.PAYMENT_STATUS_CHOICES):
#             messages.error(request, "Invalid payment status.")
#             return redirect('vendor_order_detailss', order_id=order_id)

#         if shipping_status not in dict(Order_db.SHIPPING_STATUS_CHOICES):
#             messages.error(request, "Invalid shipping status.")
#             return redirect('vendor_order_detailss', order_id=order_id)

#         old_status = order.order_status

#         order.order_status = order_status
#         order.payment_status = payment_status
#         order.shipping_status = shipping_status
#         order.tracking_number = tracking_number

#         # Vendor should not modify admin's internal note.
#         order.save()

#         # Save status history if status changed
#         if old_status != order_status:
#             OrderStatusHistory_db.objects.create(
#                 order=order,
#                 old_status=old_status,
#                 new_status=order_status,
#                 changed_by=None,
#                 note="Order status updated by vendor."
#             )

#         messages.success(request, "Order updated successfully!")

#         return redirect('vendor_order_detailss', order_id=order_id)

#     return redirect('vendor_order_detailss', order_id=order_id)


@vendor_login_required
@require_POST
def vendor_review_cancellation(request, request_id):

    vendor = request.vendor

    cancellation = get_object_or_404(
        OrderCancellationRequest_db.objects.select_related(
            'order_item',
            'order_item__order'
        ),
        id=request_id,
        order_item__order__vendor=vendor
    )

    order = cancellation.order_item.order

    if cancellation.request_status != 'pending':
        messages.warning(request, "This request has already been reviewed.")
        return redirect(
            'vendor_order_detailss',
            order_id=order.order_id
        )

    action = request.POST.get('action')
    review_note = request.POST.get('review_note', '').strip()

    if action not in ['accepted', 'rejected']:
        messages.error(request, "Invalid action.")
        return redirect(
            'vendor_order_detailss',
            order_id=order.order_id
        )

    cancellation.request_status = action
    cancellation.review_note = review_note
    cancellation.reviewed_at = timezone.now()

    cancellation.save(update_fields=[
        'request_status',
        'review_note',
        'reviewed_at',
        'updated_at'
    ])

    if action == 'accepted':

        # Accept cheythal order cancel aakanam
        order.order_status = 'cancelled'
        order.cancelled_at = timezone.now()

        order.save(update_fields=[
            'order_status',
            'cancelled_at',
            'updated_at'
        ])

        messages.success(
            request,
            "Cancellation accepted. Order has been cancelled."
        )

    else:
        messages.success(
            request,
            "Cancellation request rejected."
        )

    return redirect(
        'vendor_order_detailss',
        order_id=order.order_id
    )


# @vendor_login_required
# def vendor_order_cancel(request, order_id):

#     if request.method != 'POST':
#         return redirect('vendor_orderss')

#     vendor = request.vendor

#     with transaction.atomic():

#         order = get_object_or_404(
#             Order_db.objects.select_for_update(),
#             order_id=order_id,
#             vendor=vendor
#         )

#         # Already cancelled
#         if order.order_status == 'cancelled':
#             messages.warning(request, "This order is already cancelled.")
#             return redirect('vendor_order_detailss', order_id=order_id)

#         # Only allow cancellation before shipping
#         if order.order_status not in ['pending', 'confirmed', 'processing']:
#             messages.error(
#                 request,
#                 "This order cannot be cancelled at its current status."
#             )
#             return redirect('vendor_order_detailss', order_id=order_id)

#         old_status = order.order_status

#         order.order_status = 'cancelled'
#         order.cancelled_at = timezone.now()

#         order.save(update_fields=[
#             'order_status',
#             'cancelled_at',
#             'updated_at'
#         ])

#         # Save order status history
#         OrderStatusHistory_db.objects.create(
#             order=order,
#             old_status=old_status,
#             new_status='cancelled',
#             changed_by=None,
#             note="Order cancelled by vendor."
#         )

#     messages.success(request, "Order cancelled successfully!")

#     return redirect('vendor_order_detailss', order_id=order_id)
# def vendor_order_detail(request, order_id):
#     vendor_id = request.session.get('vendor_id')

#     if not vendor_id:
#         return redirect('vendor_login')

#     vendor = get_object_or_404(Vendor_db, id=vendor_id)

#     order = get_object_or_404(
#         Order_db.objects.filter(
#             Q(vendor=vendor) |
#             Q(items__vendor=vendor) |
#             Q(items__product__vendor=vendor)
#         ).distinct().select_related(
#             'customer', 'vendor', 'coupon', 'gift_card'
#         ),
#         order_id=order_id
#     )
#     items = order.items.select_related('product', 'vendor').all()
#     status_history = order.status_history.select_related('changed_by').order_by('-changed_at')
#     context = {
#         'order': order,
#         'items': items,
#         'status_history': status_history,
#     }
#     if order.is_mixed_order():
#         context['admin_items_total'] = order.get_admin_items_total()
#         context['vendor_items_total'] = order.get_vendor_items_total()
#         context['vendors_involved'] = order.get_vendors()  
#     return render(request, 'vendor/vendor_order_detail.html', context)

# -------------------------------coupons----------------------------------------

def vendor_coupon_list(request):
    vendor_id = request.session.get('vendor_id')
    if not vendor_id:
        return redirect('vendor_login')
    vendor_obj = get_object_or_404(Vendor_db, id=vendor_id)
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip().upper()
        coupon_type = request.POST.get('type', '')
        discount = request.POST.get('discount', 0)
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        if not all([name, code, coupon_type, discount, start_date, end_date]):
            messages.error(request, "All fields are required.")
            return redirect('vendor_coupon_list')
        if Coupon.objects.filter(code=code, vendor=vendor_obj).exists():
            messages.error(request, f'You already have a coupon with code "{code}".')
            return redirect('vendor_coupon_list')
        Coupon.objects.create(
            vendor=vendor_obj,
            name=name,
            code=code,
            coupon_type=coupon_type,
            discount=float(discount),
            start_date=start_date,
            end_date=end_date,
            is_active=True 
        )
        messages.success(request, "Coupon created successfully!")
        return redirect('vendor_coupon_list')
    coupons = Coupon.objects.filter(vendor=vendor_obj).order_by('-id')
    return render(request, 'vendor/vendor_coupons.html', {'coupons': coupons})


def vendor_edit_coupon(request, id):
    vendor_id = request.session.get('vendor_id')
    if not vendor_id:
        return redirect('vendor_login')
    vendor_obj = get_object_or_404(Vendor_db, id=vendor_id)
    coupon = get_object_or_404(Coupon, id=id, vendor=vendor_obj)
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        coupon_type = request.POST.get('type', '')
        discount = request.POST.get('discount', 0)
        end_date = request.POST.get('end_date')
        if not all([name, coupon_type, discount, end_date]):
            messages.error(request, "All fields are required.")
            return redirect('vendor_coupon_list')
        coupon.name = name
        coupon.coupon_type = coupon_type
        coupon.discount = float(discount)
        coupon.end_date = end_date
        coupon.is_active = 'status' in request.POST 
        coupon.save()
        messages.success(request, "Coupon updated successfully!")
    return redirect('vendor_coupon_list')


def vendor_delete_coupon(request, id):
    vendor_id = request.session.get('vendor_id')
    if not vendor_id:
        return redirect('vendor_login')
    vendor_obj = get_object_or_404(Vendor_db, id=vendor_id)
    coupon = get_object_or_404(Coupon, id=id, vendor=vendor_obj)
    if request.method == "POST":
        coupon.delete()
        messages.success(request, "Coupon deleted successfully!")
    return redirect('vendor_coupon_list')

# -------------------------------collections----------------------------------------
@vendor_login_required
def vendor_collections(request):
    vendor = request.vendor
    collections = Collection_db.objects.filter(
        created_by='vendor',
        vendor=vendor
    ).prefetch_related('products').all()
    search = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '').strip()
    sort_filter = request.GET.get('sort', 'order').strip()
    if search:
        collections = collections.filter(name__icontains=search)
    if status_filter and status_filter != 'all':
        collections = collections.filter(status=status_filter)
    if sort_filter == 'recent':
        collections = collections.order_by('-created_at')
    elif sort_filter == 'name':
        collections = collections.order_by('name')
    elif sort_filter == 'expiry':
        collections = collections.order_by('expiry_date')
    else:
        collections = collections.order_by('order_id', '-created_at')
    today = date.today()
    expiry_threshold = today + timedelta(days=7)
    for col in collections:
        if col.expiry_date:
            col.is_expiring_soon = (
                col.expiry_date >= today and 
                col.expiry_date <= expiry_threshold
            )
        else:
            col.is_expiring_soon = False
    context = {
        'vendor': vendor,
        'page_title': 'Collections',
        'collections': collections,
        'search': search,
        'status_filter': status_filter,
        'sort_filter': sort_filter,
    }
    return render(request, 'vendor/vendor_collections_list.html', context)


@vendor_login_required
@require_POST
def vendor_add_collection(request):
    vendor = request.vendor
    name = request.POST.get('name', '').strip()
    expiry_date = request.POST.get('expiry_date') or None
    status = request.POST.get('status', 'show')
    image = request.FILES.get('image', None)  # ✅ NEW - Get image from request
    
    if not name:
        messages.error(request, "Collection name is required!")
        return redirect('vendor_collections')
    
    last = Collection_db.objects.order_by('-order_id').first()
    next_order = (last.order_id + 1) if last and last.order_id else 1 
    
    try:
        Collection_db.objects.create(
            name=name,
            expiry_date=expiry_date,
            status=status,
            order_id=next_order,
            created_by='vendor',
            vendor=vendor,
            image=image
        )
        messages.success(request, f"Collection '{name}' created successfully!")
    except Exception as e:
        messages.error(request, f"Error creating collection: {e}") 
    return redirect('vendor_collections')


@vendor_login_required
@require_POST
def vendor_edit_collection(request, pk):
    vendor = request.vendor
    collection = get_object_or_404(
        Collection_db, 
        pk=pk, 
        created_by='vendor',
        vendor=vendor
    ) 
    name = request.POST.get('name', '').strip()
    expiry_date = request.POST.get('expiry_date') or None
    status = request.POST.get('status', collection.status)
    new_order_id = request.POST.get('order_id')
    
    if not name:
        messages.error(request, "Collection name is required!")
        return redirect('vendor_collections')
    
    try:
        collection.name = name
        collection.expiry_date = expiry_date
        collection.status = status
        if 'image' in request.FILES:
            collection.image = request.FILES['image']
        
        if new_order_id:
            new_order_id = int(new_order_id)
            if new_order_id != collection.order_id:
                with transaction.atomic():
                    conflict = Collection_db.objects.filter(
                        order_id=new_order_id,
                        created_by='vendor',
                        vendor=vendor
                    ).exclude(pk=pk).first()
                    if conflict:
                        old_order = collection.order_id
                        conflict.order_id = 99999
                        conflict.save()
                        collection.order_id = new_order_id
                        collection.save()
                        conflict.order_id = old_order
                        conflict.save()
                    else:
                        collection.order_id = new_order_id
                        collection.save()
            else:
                collection.save()
        else:
            collection.save() 
        messages.success(request, "Collection updated successfully!")
    except Exception as e:
        messages.error(request, f"Error updating collection: {e}")   
    return redirect('vendor_collections')


@vendor_login_required
@require_POST
def vendor_delete_collection(request, pk):
    vendor = request.vendor
    collection = get_object_or_404(
        Collection_db, 
        pk=pk, 
        created_by='vendor',
        vendor=vendor
    )   
    name = collection.name
    try:
        collection.delete()
        messages.success(request, f"Collection '{name}' deleted successfully!")
    except Exception as e:
        messages.error(request, f"Error deleting collection: {e}")
    return redirect('vendor_collections')
# @vendor_login_required
# def vendor_collections(request):
#     vendor = request.vendor
#     collections = Collection_db.objects.filter(
#         created_by='vendor',
#         vendor=vendor
#     ).prefetch_related('products').all()
#     search = request.GET.get('search', '').strip()
#     status_filter = request.GET.get('status', '').strip()
#     sort_filter = request.GET.get('sort', 'order').strip()
#     if search:
#         collections = collections.filter(name__icontains=search)
#     if status_filter and status_filter != 'all':
#         collections = collections.filter(status=status_filter)
#     if sort_filter == 'recent':
#         collections = collections.order_by('-created_at')
#     elif sort_filter == 'name':
#         collections = collections.order_by('name')
#     elif sort_filter == 'expiry':
#         collections = collections.order_by('expiry_date')
#     else:
#         collections = collections.order_by('order_id', '-created_at')
#     today = date.today()
#     expiry_threshold = today + timedelta(days=7)
#     for col in collections:
#         if col.expiry_date:
#             col.is_expiring_soon = (
#                 col.expiry_date >= today and 
#                 col.expiry_date <= expiry_threshold
#             )
#         else:
#             col.is_expiring_soon = False
#     context = {
#         'vendor': vendor,
#         'page_title': 'Collections',
#         'collections': collections,
#         'search': search,
#         'status_filter': status_filter,
#         'sort_filter': sort_filter,
#     }
#     return render(request, 'vendor/vendor_collections_list.html', context)


# @vendor_login_required
# @require_POST
# def vendor_add_collection(request):
#     vendor = request.vendor
#     name = request.POST.get('name', '').strip()
#     expiry_date = request.POST.get('expiry_date') or None
#     status = request.POST.get('status', 'show') 
#     if not name:
#         messages.error(request, "Collection name is required!")
#         return redirect('vendor_collections')
#     last = Collection_db.objects.order_by('-order_id').first()
#     next_order = (last.order_id + 1) if last and last.order_id else 1 
#     try:
#         Collection_db.objects.create(
#             name=name,
#             expiry_date=expiry_date,
#             status=status,
#             order_id=next_order,
#             created_by='vendor',  
#             vendor=vendor  
#         )
#         messages.success(request, f"Collection '{name}' created successfully!")
#     except Exception as e:
#         messages.error(request, f"Error creating collection: {e}") 
#     return redirect('vendor_collections')


# @vendor_login_required
# @require_POST
# def vendor_edit_collection(request, pk):
#     vendor = request.vendor
#     collection = get_object_or_404(
#         Collection_db, 
#         pk=pk, 
#         created_by='vendor',
#         vendor=vendor
#     ) 
#     name = request.POST.get('name', '').strip()
#     expiry_date = request.POST.get('expiry_date') or None
#     status = request.POST.get('status', collection.status)
#     new_order_id = request.POST.get('order_id')
#     if not name:
#         messages.error(request, "Collection name is required!")
#         return redirect('vendor_collections')
#     try:
#         collection.name = name
#         collection.expiry_date = expiry_date
#         collection.status = status 
#         if new_order_id:
#             new_order_id = int(new_order_id)
#             if new_order_id != collection.order_id:
#                 with transaction.atomic():
#                     conflict = Collection_db.objects.filter(
#                         order_id=new_order_id,
#                         created_by='vendor',
#                         vendor=vendor
#                     ).exclude(pk=pk).first()
#                     if conflict:
#                         old_order = collection.order_id
#                         conflict.order_id = 99999
#                         conflict.save()
#                         collection.order_id = new_order_id
#                         collection.save()
#                         conflict.order_id = old_order
#                         conflict.save()
#                     else:
#                         collection.order_id = new_order_id
#                         collection.save()
#             else:
#                 collection.save()
#         else:
#             collection.save() 
#         messages.success(request, "Collection updated successfully!")
#     except Exception as e:
#         messages.error(request, f"Error updating collection: {e}")   
#     return redirect('vendor_collections')


# @vendor_login_required
# @require_POST
# def vendor_delete_collection(request, pk):
#     vendor = request.vendor
#     collection = get_object_or_404(
#         Collection_db, 
#         pk=pk, created_by='vendor',vendor=vendor)   
#     name = collection.name
#     try:
#         collection.delete()
#         messages.success(request, f"Collection '{name}' deleted successfully!")
#     except Exception as e:
#         messages.error(request, f"Error deleting collection: {e}")
#     return redirect('vendor_collections')


@vendor_login_required
def vendor_view_collection(request, pk):
    vendor = request.vendor
    collection = get_object_or_404(
        Collection_db, pk=pk,  created_by='vendor',vendor=vendor)
    collection_products = collection.products.filter(
        vendor=vendor
    ).select_related('vendor', 'category', 'unit').prefetch_related('images').all()
    context = {
        'vendor': vendor,
        'page_title': collection.name,
        'collection': collection,
        'collection_products': collection_products,
    }
    return render(request, 'vendor/vendor_view_collection.html', context)


@vendor_login_required
@require_POST
def vendor_remove_collection_product(request, pk):
    vendor = request.vendor
    collection = get_object_or_404(
        Collection_db, pk=pk, created_by='vendor',vendor=vendor)
    product_id = request.POST.get('product_id')
    if product_id:
        try:
            collection.products.remove(product_id)
            messages.success(request, "Product removed from collection.")
        except Exception as e:
            messages.error(request, f"Error removing product: {e}")
    return redirect('vendor_view_collection', pk=pk)


@vendor_login_required
@require_POST
def vendor_add_products_to_collection(request, pk):
    vendor = request.vendor
    collection = get_object_or_404(
        Collection_db, 
        pk=pk, 
        created_by='vendor',
        vendor=vendor
    )
    product_ids = request.POST.getlist('product_ids')
    if product_ids:
        try:
            vendor_products = Product.objects.filter(id__in=product_ids,vendor=vendor)
            existing_ids = collection.products.values_list('id', flat=True)
            new_product_ids = [
                p.id for p in vendor_products 
                if p.id not in existing_ids
            ]  
            if new_product_ids:
                collection.products.add(*new_product_ids)
                messages.success(
                    request, 
                    f"{len(new_product_ids)} product(s) added to collection."
                )
            else:
                messages.info(request, "Selected products are already in this collection.")
        except Exception as e:
            messages.error(request, f"Error adding products: {e}")
    else:
        messages.warning(request, "No products selected.") 
    return redirect('vendor_view_collection', pk=pk)


@vendor_login_required
def vendor_collection_search_products(request):
    vendor = request.vendor
    q = request.GET.get('q', '').strip()
    collection_id = request.GET.get('collection_id')
    if collection_id:
        try:
            col = Collection_db.objects.get(
                id=collection_id, 
                created_by='vendor',
                vendor=vendor
            )
        except Collection_db.DoesNotExist:
            return JsonResponse({'results': []}, status=403)
    else:
        return JsonResponse({'results': []}, status=400)
    products = Product.objects.filter(status='active', vendor=vendor)
    products = products.exclude(
        id__in=col.products.values_list('id', flat=True)
    )
    if q:
        numeric_part = re.sub(r'^[a-zA-Z]+0*', '', q)
        filters = (
            Q(name__icontains=q) |
            Q(brand__icontains=q) |
            Q(tags__icontains=q) |
            Q(slug__icontains=q) |
            Q(sku__icontains=q) |
            Q(product_id__icontains=q)
        ) 
        if numeric_part.isdigit():
            filters |= Q(id=int(numeric_part))
        products = products.filter(filters)
    products = products.select_related(
        'category', 'vendor'
    ).prefetch_related('images').order_by('name')[:100]
    results = []
    for p in products:
        first_image = p.images.first()
        results.append({
            'id': p.id,
            'name': p.name,
            'brand': p.brand or '',
            'price': str(p.price),
            'stock': p.stock,
            'sku': p.product_id or f"PRD{str(p.id).zfill(4)}",
            'image': first_image.image.url if first_image else '',
        })
    return JsonResponse({'results': results})

def get_vendor_from_session(request):
    vendor_id = request.session.get('vendor_id')
    if not vendor_id:
        return None
    try:
        return Vendor_db.objects.get(id=vendor_id, is_active=True)
    except Vendor_db.DoesNotExist:
        return None
 

# ----------------------------gift cards----------------------------

def vendor_gift_cards_list(request):
    vendor = get_vendor_from_session(request)
    if not vendor:
        return redirect('vendor_login')
    gift_cards = GiftCard.objects.filter(
        vendor=vendor
    ).select_related('issued_by').order_by('-created_at')
    status  = request.GET.get('status', '').strip()
    search  = request.GET.get('search', '').strip()
    sort    = request.GET.get('sort', '').strip()
    if status in ['active', 'redeemed', 'inactive', 'expired']:
        gift_cards = gift_cards.filter(status=status)
    if search:
        gift_cards = gift_cards.filter(code__icontains=search)
    if sort == 'asc':
        gift_cards = gift_cards.order_by('created_at')
    elif sort == 'desc':
        gift_cards = gift_cards.order_by('-created_at')
    elif sort == 'last_7':
        gift_cards = gift_cards.filter(created_at__gte=timezone.now() - timedelta(days=7))
    elif sort == 'last_month':
        gift_cards = gift_cards.filter(created_at__gte=timezone.now() - timedelta(days=30))
    vendor_cards  = GiftCard.objects.filter(vendor=vendor)
    total_cards   = vendor_cards.count()
    active_cards  = vendor_cards.filter(status='active').count()
    redeemed_cards = vendor_cards.filter(status='redeemed').count()
    total_value   = vendor_cards.aggregate(s=Sum('amount'))['s'] or 0
    return render(request, 'vendor/vendor_gift_cards.html', {
        'vendor':          vendor,
        'gift_cards':      gift_cards,
        'total_cards':     total_cards,
        'active_cards':    active_cards,
        'redeemed_cards':  redeemed_cards,
        'total_value':     total_value,
        'selected_status': status,
        'search':          search,
        'sort':            sort,
    })

@require_POST
def vendor_add_gift_card(request):
    vendor = get_vendor_from_session(request)
    if not vendor:
        messages.error(request, "Please log in to access your vendor dashboard.")
        return redirect('vendor_login')
    issued_date         = request.POST.get('issued_date', '').strip()
    expiry_date         = request.POST.get('expiry_date', '').strip() or None
    amount              = request.POST.get('amount', '').strip()
    balance             = request.POST.get('balance', '').strip()
    is_active           = request.POST.get('status') == 'on'
    min_purchase_amount = request.POST.get('min_purchase_amount', '').strip()
    if not all([issued_date, amount]):
        messages.error(request, 'Issued date and amount are required.')
        return redirect('vendor_gift_cards_list')
    try:
        amount_val = Decimal(amount)
        if amount_val <= 0:
            messages.error(request, 'Amount must be greater than zero.')
            return redirect('vendor_gift_cards_list')
    except (ValueError, InvalidOperation):
        messages.error(request, 'Invalid amount format.')
        return redirect('vendor_gift_cards_list')
    try:
        balance_val = Decimal(balance) if balance else amount_val
    except (ValueError, InvalidOperation):
        messages.error(request, 'Invalid balance format.')
        return redirect('vendor_gift_cards_list')
    try:
        min_purchase_val = Decimal(min_purchase_amount) if min_purchase_amount else None
    except (ValueError, InvalidOperation):
        messages.error(request, 'Invalid minimum purchase amount format.')
        return redirect('vendor_gift_cards_list')
    try:
        gift_card = GiftCard.objects.create(
            vendor              = vendor,  
            customer            = None,    
            issued_date         = issued_date,
            expiry_date         = expiry_date,
            amount              = amount_val,
            balance             = balance_val,
            status              = 'active' if is_active else 'inactive',
            issued_by           = request.user if request.user.is_authenticated else None,
            min_purchase_amount = min_purchase_val,
        )  
        messages.success(request, f'Gift card {gift_card.code} issued successfully.')        
    except Exception as e:
        messages.error(request, f'Error creating gift card: {e}')
    return redirect('vendor_gift_cards_list')


@require_POST
def vendor_edit_gift_card(request, pk):
    vendor = get_vendor_from_session(request)
    if not vendor:
        return redirect('vendor_login')
    gift_card = get_object_or_404(GiftCard, pk=pk, vendor=vendor)
    gift_card.issued_date = request.POST.get('issued_date', gift_card.issued_date)
    gift_card.expiry_date = request.POST.get('expiry_date', '').strip() or None
    gift_card.amount      = request.POST.get('amount', gift_card.amount)
    gift_card.balance     = request.POST.get('balance', gift_card.balance)
    gift_card.status      = request.POST.get('status', gift_card.status)
    min_purchase = request.POST.get('min_purchase_amount') or None
    gift_card.min_purchase_amount = Decimal(min_purchase) if min_purchase else None
    gift_card.save()
    messages.success(request, f'Gift card {gift_card.code} updated successfully.')
    return redirect('vendor_gift_cards_list')
 

@require_POST
def vendor_delete_gift_card(request, pk):
    vendor = get_vendor_from_session(request)
    if not vendor:
        return redirect('vendor_login')
    gift_card = get_object_or_404(GiftCard, pk=pk, vendor=vendor)
    code = gift_card.code
    gift_card.delete()
    messages.success(request, f'Gift card {code} deleted successfully.')
    return redirect('vendor_gift_cards_list')

def vendor_get_gift_card_data(request, pk):
    vendor = get_vendor_from_session(request)
    if not vendor:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    gc = get_object_or_404(GiftCard, pk=pk, vendor=vendor)
    return JsonResponse({
        'id':                  gc.pk,
        'code':                gc.code,
        'issued_date':         gc.issued_date.strftime('%Y-%m-%d') if gc.issued_date else '',
        'expiry_date':         gc.expiry_date.strftime('%Y-%m-%d') if gc.expiry_date else '',
        'amount':              str(gc.amount),
        'balance':             str(gc.balance),
        'status':              gc.status,
        'min_purchase_amount': str(gc.min_purchase_amount) if gc.min_purchase_amount else '',
    })
 
def vendor_gift_card_detail_data(request, pk):
    vendor = get_vendor_from_session(request)
    if not vendor:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    gc = get_object_or_404(GiftCard, pk=pk, vendor=vendor)
    transactions = gc.transactions.all().order_by('-date')
    txn_list = [
        {
            'date':             t.date.strftime('%d %b %Y'),
            'transaction_type': t.get_transaction_type_display(),
            'store':            t.store,
            'amount':           str(t.amount),
            'balance_after':    str(t.balance_after),
        }
        for t in transactions
    ]
    return JsonResponse({
        'code':                gc.code,
        'amount':              str(gc.amount),
        'balance':             str(gc.balance),
        'issued_date':         gc.issued_date.strftime('%d %b %Y') if gc.issued_date else '—',
        'expiry_date':         gc.expiry_date.strftime('%d %b %Y') if gc.expiry_date else 'No Expiry',
        'issued_by':           gc.issued_by.get_full_name() or gc.issued_by.username if gc.issued_by else 'You',
        'status':              gc.status,
        'min_purchase_amount': str(gc.min_purchase_amount) if gc.min_purchase_amount else '',
        'transactions':        txn_list,
    })

# ---------------------------vendor variants---------------------

@vendor_login_required
def vendor_variants(request):
    vendor = request.vendor
    variants_qs = ProductVariant_db.objects.all().annotate(
        usage_count=Count('productvariantvalue_db')
    ).order_by('-created_at')
    paginator = Paginator(variants_qs, 15)
    page_number = request.GET.get('page', 1)
    variants_page = paginator.get_page(page_number)
    return render(request, 'vendor/vendor_variant_attributes.html', {
        'vendor': vendor,
        'variants': variants_page,
        'total_count': paginator.count,
    })


@vendor_login_required
def vendor_variant_add(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, "Variant name is required.",extra_tags="variant")
            return redirect('vendor_variants')
        if ProductVariant_db.objects.filter(name__iexact=name).exists():
            messages.error(request, f'Variant "{name}" already exists.',extra_tags="variant")
            return redirect('vendor_variants')
        ProductVariant_db.objects.create(name=name, vendor=request.vendor)
        messages.success(request, f'Variant "{name}" added successfully!',extra_tags="variant")
    return redirect('vendor_variants')


@vendor_login_required
def vendor_variant_edit(request, pk):
    variant = get_object_or_404(ProductVariant_db, pk=pk, vendor=request.vendor)
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, "Variant name is required.",extra_tags="variant")
            return redirect('vendor_variants')
        if ProductVariant_db.objects.filter(name__iexact=name).exclude(pk=pk).exists():
            messages.error(request, f'Variant "{name}" already exists.',extra_tags="variant")
            return redirect('vendor_variants')
        variant.name = name
        variant.save()
        messages.success(request, f'Variant updated to "{name}" successfully!',extra_tags="variant")
    return redirect('vendor_variants')


@vendor_login_required
def vendor_variant_delete(request, pk):
    variant = get_object_or_404(ProductVariant_db, pk=pk, vendor=request.vendor)
    name = variant.name
    variant.delete()   
    messages.success(request, f'Variant "{name}" deleted successfully.',extra_tags="variant")
    return redirect('vendor_variants')

# -----------------------vendor products---------------------

@vendor_login_required

def vendor_products(request):
    vendor = request.vendor

    products = Product.objects.filter(
        vendor=vendor
    ).select_related(
        'category', 'subcategory', 'unit'
    ).prefetch_related(
        'images', 'productvariantvalue_db_set', 'reviews'
    )

    # Search
    search_query = request.GET.get('search', '').strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(brand__icontains=search_query) |
            Q(sku__icontains=search_query) |
            Q(tags__icontains=search_query)
        )

    # Category Filter
    category_filter = request.GET.get('category', '').strip()

    if category_filter:
        try:
            products = products.filter(
                category_id=int(category_filter)
            )
        except (ValueError, TypeError):
            pass

    # Status Filter
    status_filter = request.GET.get('status', '').strip()

    if status_filter in ['active', 'inactive', 'out_of_stock']:
        products = products.filter(status=status_filter)

    # Product Type Filter
    product_type_filter = request.GET.get('product_type', '').strip()

    if product_type_filter in ['physical', 'digital', 'service']:
        products = products.filter(product_type=product_type_filter)

    # Rating & Review Count
    products = products.annotate(
        review_count=Count(
            'reviews',
            filter=Q(reviews__status='published'),
            distinct=True
        ),
        avg_rating=Avg(
            'reviews__rating',
            filter=Q(reviews__status='published')
        )
    )

    # Sorting
    sort_by = request.GET.get('sort', '-created_at')

    allowed_sorting = [
        'name', '-name',
        'price', '-price',
        'stock', '-stock',
        'created_at', '-created_at',
        '-avg_rating',
    ]

    if sort_by not in allowed_sorting:
        sort_by = '-created_at'

    products = products.order_by(sort_by)

    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page', 1)
    products_page = paginator.get_page(page_number)

    # Categories
    categories = Category_db.objects.filter(
        is_active=True
    ).order_by('name')

    context = {
        'vendor': vendor,
        'products': products_page,
        'page_obj': products_page,
        'categories': categories,

        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'product_type_filter': product_type_filter,
        'sort_by': sort_by,

        'total_count': paginator.count,
    }

    return render(
        request,
        'vendor/vendor_products.html',
        context
    )

# def vendor_products(request):
#     vendor = request.vendor
#     products = Product.objects.filter(vendor=vendor).select_related(
#         'category', 'subcategory', 'unit'
#     ).prefetch_related('images', 'productvariantvalue_db_set', 'reviews').order_by('-created_at')
#     search_query = request.GET.get('search', '').strip()
#     if search_query:
#         products = products.filter(
#             Q(name__icontains=search_query) |
#             Q(brand__icontains=search_query) |
#             Q(sku__icontains=search_query) |
#             Q(tags__icontains=search_query)
#         )
#     status_filter = request.GET.get('status', '').strip()
#     if status_filter in ['active', 'inactive', 'out_of_stock']:
#         products = products.filter(status=status_filter)
#     category_filter = request.GET.get('category', '').strip()
#     if category_filter:
#         try:
#             products = products.filter(category_id=int(category_filter))
#         except (ValueError, TypeError):
#             pass
#     sort_by = request.GET.get('sort', '-created_at')
#     if sort_by in ['name', '-name', 'price', '-price', 'stock', '-stock', 'created_at', '-created_at']:
#         products = products.order_by(sort_by)
#     products = products.annotate(
#         review_count=Count('reviews'),
#         avg_rating=Avg('reviews__rating')
#     )
#     paginator = Paginator(products, 12)  
#     page_number = request.GET.get('page', 1)
#     products_page = paginator.get_page(page_number)
#     categories = Category_db.objects.filter(is_active=True).order_by('name')
#     context = {
#         'vendor': vendor,
#         'products': products_page,
#         'categories': categories,
#         'search_query': search_query,
#         'status_filter': status_filter,
#         'category_filter': category_filter,
#         'sort_by': sort_by,
#         'total_count': paginator.count,
#     }
#     return render(request, 'vendor/vendor_products.html', context)


@vendor_login_required
def vendor_product_add(request):
    vendor = request.vendor
    categories = Category_db.objects.filter(is_active=True).prefetch_related('subcategories')
    units = Unit_db.objects.filter(is_active=True)
    available_variants = ProductVariant_db.objects.all().order_by('name')
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        brand = request.POST.get('brand', '').strip()
        category_id = request.POST.get('category_id') or None
        subcategory_id = request.POST.get('subcategory_id') or None
        unit_id = request.POST.get('unit_id') or None
        short_description = request.POST.get('short_description', '').strip()
        description = request.POST.get('description', '').strip()
        price = request.POST.get('price') or 0
        compare_price = request.POST.get('compare_price') or None
        stock = request.POST.get('stock') or 0
        product_type = request.POST.get('product_type', '')
        status = request.POST.get('status', 'active')
        tags = request.POST.get('tags', '').strip()
        selling_type = request.POST.get('selling_type', 'b2c')
        min_order_quantity = 1

        if selling_type == 'b2b':
            try:
                min_order_quantity = int(request.POST.get('min_order_quantity', 0))

                if min_order_quantity < 1:
                    raise ValueError

            except (ValueError, TypeError):
                messages.error(request, "Please enter a valid minimum order quantity.")
                return redirect('vendor_product_add')
        if not name:
            messages.error(request, "Product name is required.")
            return render(request, 'vendor/vendor_add_product.html', {
                'vendor': vendor,
                'categories': categories,
                'units': units,
                'available_variants': available_variants,
                'form_data': request.POST,
            })
        base_slug = slugify(name)
        
        slug, counter = base_slug, 1
        while Product.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        product = Product.objects.create(
            name=name,
            slug=slug,
            brand=brand,
            short_description=short_description,
            description=description,
            price=price,
            compare_price=compare_price,
            stock=int(stock),
            product_type=product_type,
            status=status,
            tags=tags,
            vendor=vendor,
            added_by_admin=False,
            category_id=category_id,
            subcategory_id=subcategory_id,
            unit_id=unit_id,
            selling_type=selling_type,
            min_order_quantity=min_order_quantity,
        )
        cover = request.FILES.get('cover_image')
        if cover:
            product.cover_image = cover
            product.save(update_fields=['cover_image'])
        for img_file in request.FILES.getlist('product_images'):
            ProductImage.objects.create(product=product, image=img_file)
        variant_type_ids = request.POST.getlist('variant_id[]')
        variant_names = request.POST.getlist('variant_name[]')
        variant_values = request.POST.getlist('variant_value[]')
        for v_type_id, v_name, v_val in zip(variant_type_ids, variant_names, variant_values):
            if v_type_id.strip() and v_name.strip() and v_val.strip():
                try:
                    variant_obj = ProductVariant_db.objects.get(id=v_type_id)
                    ProductVariantValue_db.objects.create(
                        product_id=product,
                        variant=variant_obj,
                        name=v_name.strip(),
                        value=v_val.strip()
                    )
                except ProductVariant_db.DoesNotExist:
                    continue
        messages.success(request, f'"{product.name}" has been published successfully!')
        return redirect('vendor_products')
    context = {
        'vendor': vendor,
        'categories': categories,
        'units': units,
        'available_variants': available_variants,
    }
    return render(request, 'vendor/vendor_add_product.html', context)


@vendor_login_required
def vendor_product_edit(request, pk):
    vendor = request.vendor
    product = get_object_or_404(Product, pk=pk, vendor=vendor)
    categories = Category_db.objects.filter(is_active=True).prefetch_related('subcategories')
    units = Unit_db.objects.filter(is_active=True)
    available_variants = ProductVariant_db.objects.all().order_by('name')
    existing_variants = ProductVariantValue_db.objects.filter(product_id=product).values(
        'id','variant_id','name','value')
    existing_variants_json = json.dumps(list(existing_variants), cls=DjangoJSONEncoder)
    if request.method == 'POST':
        product.name = request.POST.get('name', '').strip()
        product.brand = request.POST.get('brand', '').strip()
        product.category_id = request.POST.get('category_id') or None
        product.subcategory_id = request.POST.get('subcategory_id') or None
        product.unit_id = request.POST.get('unit_id') or None
        product.short_description = request.POST.get('short_description', '').strip()
        product.description = request.POST.get('description', '').strip()
        product.price = request.POST.get('price') or 0
        product.compare_price = request.POST.get('compare_price') or None
        product.stock = int(request.POST.get('stock') or 0)
        product.product_type = request.POST.get('product_type', '')
        product.status = request.POST.get('status', 'active')
        product.tags = request.POST.get('tags', '').strip()
        cover = request.FILES.get('cover_image')
        selling_type = request.POST.get('selling_type', product.selling_type)
        if selling_type not in ['b2c', 'b2b']:
            messages.error(request, "Invalid selling type.")
            return redirect(request.path)

        # Minimum Order Quantity
        min_order_quantity = 1

        if selling_type == 'b2b':
            try:
                min_order_quantity = int(request.POST.get('min_order_quantity', 0))

                if min_order_quantity < 1:
                    raise ValueError

            except (ValueError, TypeError):
                messages.error(request, "Minimum Order Quantity must be at least 1.")
                return redirect(request.path)

        product.selling_type = selling_type
        product.min_order_quantity = min_order_quantity

        if cover:
            product.cover_image = cover
        product.save()
        deleted_image_ids = request.POST.get('deleted_images', '').strip()
        if deleted_image_ids:
            image_ids = [int(id) for id in deleted_image_ids.split(',') if id]
            ProductImage.objects.filter(id__in=image_ids, product=product).delete()
        for img_file in request.FILES.getlist('product_images'):
            ProductImage.objects.create(product=product, image=img_file)
        ProductVariantValue_db.objects.filter(product_id=product).delete()
        variant_type_ids = request.POST.getlist('variant_id[]')
        variant_names = request.POST.getlist('variant_name[]')
        variant_values = request.POST.getlist('variant_value[]')
        for v_type_id, v_name, v_val in zip(variant_type_ids, variant_names, variant_values):
            if v_type_id.strip() and v_name.strip() and v_val.strip():
                try:
                    variant_obj = ProductVariant_db.objects.get(id=v_type_id)
                    ProductVariantValue_db.objects.create(
                        product_id=product,
                        variant=variant_obj,
                        name=v_name.strip(),
                        value=v_val.strip()
                    )
                except ProductVariant_db.DoesNotExist:
                    continue
        messages.success(request, f'"{product.name}" updated successfully!')
        return redirect('vendor_products')
    context = {
        'vendor': vendor,
        'product': product,
        'categories': categories,
        'units': units,
        'available_variants': available_variants,
        'subcategories': product.category.subcategories.filter(is_active=True) if product.category else [],
        'existing_variants_json': existing_variants_json,
        'wholesale_prices': product.wholesale_prices.all(),
    }
    return render(request, 'vendor/vendor_edit_product.html', context)


@vendor_login_required
def vendor_product_delete(request, pk):
    vendor = request.vendor
    product = get_object_or_404(Product, pk=pk, vendor=vendor)
    name = product.name
    product.delete()
    messages.success(request, f'"{name}" deleted successfully.')
    return redirect('vendor_products')

from decimal import Decimal
from django.utils import timezone
from django.db.models import Q


def calculate_product_discount(product):

    today = timezone.localdate()
    current_day = today.strftime('%A')

    original_price = Decimal(str(product.price))

    discount_amount = Decimal('0.00')
    discount_pct = 0
    has_discount = False
    applied_discount = None

    discounts = product.standalone_discounts.filter(
        is_active=True,
        valid_from__lte=today,
        valid_till__gte=today
    )

    discounts = discounts.filter(
        Q(vendor__isnull=True) |
        Q(vendor=product.vendor)
    )

    for discount in discounts:

        if discount.valid_days:
            valid_days = [
                day.strip()
                for day in discount.valid_days.split(',')
            ]

            if current_day not in valid_days:
                continue

        value = Decimal(str(discount.value))

        if discount.discount_type == 'percentage':

            amount = original_price * value / Decimal('100')

        # Flat discount
        elif discount.discount_type == 'flat':

            amount = value

        else:
            continue
        amount = min(amount, original_price)

        if amount > discount_amount:

            discount_amount = amount
            applied_discount = discount

    if discount_amount > 0:

        discount_pct = round(
            (discount_amount / original_price) * 100
        )

        has_discount = True

    final_price = original_price - discount_amount

    return {
        'original_price': original_price,
        'discount_amount': discount_amount,
        'discount_pct': discount_pct,
        'final_price': final_price,
        'has_discount': has_discount,
        'applied_discount': applied_discount,
    }

@vendor_login_required
def vendor_product_detail(request, pk):
    vendor = request.vendor

    product = get_object_or_404(
        Product.objects.prefetch_related(
            'images',
            'productvariantvalue_db_set',
            'reviews',
            'standalone_discounts'
        ),
        pk=pk,
        vendor=vendor
    )
    # B2B Wholesale Price Slab Actions
    if request.method == 'POST' and product.selling_type == 'b2b':
        action = request.POST.get('action', 'add_wholesale_price')
        # DELETE WHOLESALE PRICE SLAB
        if action == 'delete_wholesale_price':
            slab_id = request.POST.get('slab_id')
            slab = get_object_or_404(
                WholesalePrice,
                id=slab_id,
                product=product
            )
            slab.delete()
            request.session['slab_message'] = {
                'type': 'success',
                'text': 'Wholesale price slab removed successfully!'
            }
            return redirect(request.path)
        # ADD / UPDATE WHOLESALE PRICE SLAB
        if action in ['add_wholesale_price', 'update_wholesale_price']:
            slab = None
            # UPDATE: Get the existing slab
            if action == 'update_wholesale_price':
                slab_id = request.POST.get('slab_id')
                slab = get_object_or_404(
                    WholesalePrice,
                    id=slab_id,
                    product=product
                )
            try:
                min_quantity = int(request.POST.get('min_quantity', 0))
                max_quantity = int(request.POST.get('max_quantity', 0))
                unit_price = Decimal(
                    request.POST.get('unit_price', '0')
                )
                if min_quantity < product.min_order_quantity:
                    request.session['slab_message'] = {
                        'type': 'error',
                        'text': f'Minimum quantity must be at least {product.min_order_quantity}.'
                    }
                elif max_quantity < min_quantity:
                    request.session['slab_message'] = {
                        'type': 'error',
                        'text': 'Maximum quantity must be greater than or equal to minimum quantity.'
                    }
                elif unit_price <= 0:
                    request.session['slab_message'] = {
                        'type': 'error',
                        'text': 'Unit price must be greater than zero.'
                    }
                else:
                    # Check overlapping quantity ranges
                    overlapping_slabs = WholesalePrice.objects.filter(
                        product=product,
                        min_quantity__lte=max_quantity,
                        max_quantity__gte=min_quantity
                    )
                    # During update, exclude the current slab
                    if slab:
                        overlapping_slabs = overlapping_slabs.exclude(
                            id=slab.id
                        )
                    if overlapping_slabs.exists():
                        request.session['slab_message'] = {
                            'type': 'error',
                            'text': 'This quantity range overlaps with an existing price slab.'
                        }
                    else:
                        if action == 'update_wholesale_price':
                            # Update existing slab
                            slab.min_quantity = min_quantity
                            slab.max_quantity = max_quantity
                            slab.unit_price = unit_price
                            slab.save()

                            request.session['slab_message'] = {
                                'type': 'success',
                                'text': 'Wholesale price slab updated successfully!'
                            }
                        else:
                            # Create new slab
                            WholesalePrice.objects.create(
                                product=product,
                                min_quantity=min_quantity,
                                max_quantity=max_quantity,
                                unit_price=unit_price
                            )
                            request.session['slab_message'] = {
                                'type': 'success',
                                'text': 'Wholesale price slab added successfully!'
                            }

            except (ValueError, TypeError, ArithmeticError):
                request.session['slab_message'] = {
                    'type': 'error',
                    'text': 'Please enter valid price slab details.'
                }
            return redirect(request.path)
    # Reviews
    reviews = product.reviews.filter(
        status='published'
    ).order_by('-created_at')

    review_count = reviews.count()

    avg_rating = reviews.aggregate(
        avg=Avg('rating')
    )['avg'] or 0

    top_review = reviews.order_by(
        '-rating', '-created_at'
    ).first()

    discount_data = calculate_product_discount(product)

    # Discount Calculation
    # discount_pct = 0
    # discount_amount = 0

    # if product.compare_price and product.compare_price > product.price:
    #     discount_amount = product.compare_price - product.price

    #     discount_pct = round(
    #         (discount_amount / product.compare_price) * 100
    #     )

    # has_discount = discount_pct > 0

    # Stock Status
    in_stock = product.stock > 0 and product.status == 'active'

    # Product Variants
    all_variants = ProductVariantValue_db.objects.filter(
        product_id=product
    ).select_related('variant').order_by(
        'variant__name', 'name'
    )

    variant_list = []

    for variant in all_variants:
        variant_type = variant.variant.name

        variant_obj = type('Variant', (), {
            'id': variant.id,
            'variant_type': variant_type,
            'name': variant.name,
            'value': variant.value,
        })()

        variant_list.append(variant_obj)

    class VariantManager:
        def __init__(self, variants):
            self._variants = variants

        def all(self):
            return self._variants

    product.variants = VariantManager(variant_list)
    slab_message = request.session.pop('slab_message', None)
    # Context
    context = {
        'vendor': vendor,
        'product': product,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'review_count': reviews.count(),
        # 'discount_pct': discount_pct,
        # 'discount_amount': discount_amount,
        # 'has_discount': has_discount,
        **discount_data,
        'in_stock': in_stock,
        'top_review': top_review,
        'review_count': review_count,
        'wholesale_prices': product.wholesale_prices.all(),
        'slab_message': slab_message,
    }

    return render(
        request,
        'vendor/vendor_product_detail.html',
        context
    )



# ------------------------discounts---------------------


@vendor_login_required
def vendor_discounts(request):
    vendor = request.vendor

    discounts = Discount.objects.filter(
        vendor=vendor
    ).prefetch_related(
        'products',
        'services'
    ).order_by('-created_at')

    # FILTERS
    status_filter = request.GET.get('status', '').strip()
    type_filter = request.GET.get('type', '').strip()
    search = request.GET.get('search', '').strip()

    if status_filter == 'active':
        discounts = discounts.filter(is_active=True)

    elif status_filter == 'inactive':
        discounts = discounts.filter(is_active=False)

    if type_filter in ['percentage', 'flat']:
        discounts = discounts.filter(discount_type=type_filter)

    if search:
        discounts = discounts.filter(name__icontains=search)

    # PRODUCT / SERVICE IDS
    for discount in discounts:
        discount.product_ids_list = list(
            discount.products.values_list('id', flat=True)
        )

        discount.service_ids_list = list(
            discount.services.values_list('id', flat=True)
        )

    # DISCOUNT COUNTS
    today = date.today()

    all_discounts = Discount.objects.filter(vendor=vendor)

    total_count = all_discounts.count()

    active_count = all_discounts.filter(
        is_active=True,
        valid_till__gte=today
    ).count()

    expired_count = all_discounts.filter(
        valid_till__lt=today
    ).count()

    scheduled_count = all_discounts.filter(
        is_active=True,
        valid_from__gt=today
    ).count()

    # ACTIVE PRODUCTS
    products = Product.objects.filter(
        vendor=vendor,
        status='active'
    ).order_by('name')

    # ACTIVE SERVICES
    services = Service_db.objects.filter(
        vendor=vendor,
        status='active'
    ).order_by('name')

    return render(request, 'vendor/vendor_discounts.html', {
        'vendor': vendor,
        'discounts': discounts,
        'products': products,
        'services': services,
        'today': today,
        'total_count': total_count,
        'active_count': active_count,
        'expired_count': expired_count,
        'scheduled_count': scheduled_count,
        'selected_status': status_filter,
        'selected_type': type_filter,
        'search': search,
    })


@vendor_login_required
def vendor_add_discount(request):

    if request.method != 'POST':
        return redirect('vendor_discounts')

    vendor = request.vendor

    name = request.POST.get('name', '').strip()
    discount_type = request.POST.get('discount_type', '').strip()
    value = request.POST.get('value', '0').strip()
    valid_from = request.POST.get('valid_from', '').strip()
    valid_till = request.POST.get('valid_till', '').strip()
    valid_days = ','.join(request.POST.getlist('valid_days'))

    item_type = request.POST.get('item_type', '').strip()

    product_ids = request.POST.getlist('product_id')
    service_ids = request.POST.getlist('service_id')

    image = request.FILES.get('image')
    is_active = request.POST.get('status') == 'on'

    # BASIC VALIDATION
    if not all([name, discount_type, value, valid_from, valid_till]):
        messages.error(request, 'Please fill in all required fields.')
        return redirect('vendor_discounts')

    if discount_type not in ['percentage', 'flat']:
        messages.error(request, 'Invalid discount type.')
        return redirect('vendor_discounts')

    if item_type not in ['product', 'service']:
        messages.error(request, 'Please select Product or Service.')
        return redirect('vendor_discounts')

    # VALIDATE SELECTED ITEMS
    products = Product.objects.none()
    services = Service_db.objects.none()

    if item_type == 'product':

        product_ids = list(set(product_ids))

        if not product_ids:
            messages.error(request, 'Please select at least one product.')
            return redirect('vendor_discounts')

        products = Product.objects.filter(
            id__in=product_ids,
            vendor=vendor,
            status='active'
        )

        if products.count() != len(product_ids):
            messages.error(request, 'Invalid product selection.')
            return redirect('vendor_discounts')

    elif item_type == 'service':

        service_ids = list(set(service_ids))

        if not service_ids:
            messages.error(request, 'Please select at least one service.')
            return redirect('vendor_discounts')

        services = Service_db.objects.filter(
            id__in=service_ids,
            vendor=vendor,
            status='active'
        )

        if services.count() != len(service_ids):
            messages.error(request, 'Invalid service selection.')
            return redirect('vendor_discounts')

    # DISCOUNT VALUE VALIDATION
    try:
        discount_value = Decimal(value)

        if discount_value <= 0:
            raise InvalidOperation

        if discount_type == 'percentage' and discount_value > 100:
            messages.error(request, 'Percentage discount cannot exceed 100%.')
            return redirect('vendor_discounts')

    except (InvalidOperation, ValueError):
        messages.error(request, 'Invalid discount value.')
        return redirect('vendor_discounts')

    # CREATE DISCOUNT
    try:

        discount = Discount.objects.create(
            vendor=vendor,
            name=name,
            image=image,
            discount_type=discount_type,
            value=discount_value,
            applicable_for='specific',
            valid_from=valid_from,
            valid_till=valid_till,
            valid_days=valid_days,
            is_active=is_active,
        )

        if item_type == 'product':
            discount.products.set(products)

        else:
            discount.services.set(services)

        messages.success(
            request,
            f'Discount "{name}" created successfully.'
        )

    except Exception as e:
        messages.error(request, f'Error creating discount: {e}')

    return redirect('vendor_discounts')

# @vendor_login_required
# def vendor_add_discount(request):

#     if request.method != 'POST':
#         return redirect('vendor_discounts')

#     vendor = request.vendor

#     name          = request.POST.get('name', '').strip()
#     discount_type = request.POST.get('discount_type', '').strip()
#     value         = request.POST.get('value', '0').strip()
#     valid_from    = request.POST.get('valid_from', '').strip()
#     valid_till    = request.POST.get('valid_till', '').strip()
#     valid_days    = ','.join(request.POST.getlist('valid_days'))

#     product_ids   = request.POST.getlist('product_ids')
#     service_ids   = request.POST.getlist('service_ids')

#     is_active     = request.POST.get('status') == 'on'

#     # ====================================
#     # VALIDATION
#     # ====================================

#     if not all([name, discount_type, value, valid_from, valid_till]):

#         messages.error(request, 'Please fill in all required fields.')
#         return redirect('vendor_discounts')

#     if discount_type not in ['percentage', 'flat']:

#         messages.error(request, 'Invalid discount type.')
#         return redirect('vendor_discounts')

#     try:
#         discount_value = Decimal(value)

#         if discount_value <= 0:
#             raise InvalidOperation

#         if discount_type == 'percentage' and discount_value > 100:
#             messages.error(request, 'Percentage discount cannot exceed 100%.')
#             return redirect('vendor_discounts')

#     except InvalidOperation:

#         messages.error(request, 'Invalid discount value.')
#         return redirect('vendor_discounts')

#     # ====================================
#     # CREATE DISCOUNT
#     # ====================================

#     try:

#         discount = Discount.objects.create(

#             vendor=vendor,

#             name=name,

#             discount_type=discount_type,

#             value=discount_value,

#             applicable_for='specific' if product_ids or service_ids else 'all',

#             valid_from=valid_from,

#             valid_till=valid_till,

#             valid_days=valid_days,

#             is_active=is_active,

#         )

#         # ====================================
#         # SAVE SELECTED PRODUCTS
#         # ====================================

#         if product_ids:

#             vendor_product_ids = Product.objects.filter(
#                 id__in=product_ids,
#                 vendor=vendor
#             ).values_list('id', flat=True)

#             discount.products.set(vendor_product_ids)

#         # ====================================
#         # SAVE SELECTED SERVICES
#         # ====================================

#         if service_ids:

#             vendor_service_ids = Service_db.objects.filter(
#                 id__in=service_ids,
#                 vendor=vendor
#             ).values_list('id', flat=True)

#             discount.services.set(vendor_service_ids)

#         messages.success(
#             request,
#             f'Discount "{name}" created successfully.'
#         )

#     except Exception as e:

#         messages.error(request, f'Error creating discount: {e}')

#     return redirect('vendor_discounts')

# def vendor_add_discount(request):
#     if request.method != 'POST':
#         return redirect('vendor_discounts')
#     vendor = request.vendor
#     name          = request.POST.get('name', '').strip()
#     discount_type = request.POST.get('discount_type', '').strip()
#     value         = request.POST.get('value', '0').strip()
#     valid_from    = request.POST.get('valid_from', '').strip()
#     valid_till    = request.POST.get('valid_till', '').strip()
#     valid_days    = ','.join(request.POST.getlist('valid_days'))
#     product_ids   = request.POST.getlist('product_ids')
#     is_active     = request.POST.get('status') == 'on'
#     if not all([name, discount_type, value, valid_from, valid_till]):
#         messages.error(request, 'Please fill in all required fields.')
#         return redirect('vendor_discounts')
#     try:
#         Decimal(value)
#     except InvalidOperation:
#         messages.error(request, 'Invalid discount value.')
#         return redirect('vendor_discounts')
#     try:
#         discount = Discount.objects.create(
#             vendor         = vendor,          
#             name           = name,
#             discount_type  = discount_type,
#             value          = value,
#             applicable_for = 'specific' if product_ids else 'all',
#             valid_from     = valid_from,
#             valid_till     = valid_till,
#             valid_days     = valid_days,
#             is_active      = is_active,
#         )
#         if product_ids:
#             vendor_product_ids = Product.objects.filter(
#                 id__in=product_ids, vendor=vendor
#             ).values_list('id', flat=True)
#             discount.products.set(vendor_product_ids)
#         messages.success(request, f'Discount "{name}" created successfully.')
#     except Exception as e:
#         messages.error(request, f'Error creating discount: {e}')
#     return redirect('vendor_discounts')
 

@vendor_login_required
def vendor_edit_discount(request, pk):

    if request.method != 'POST':
        return redirect('vendor_discounts')

    vendor = request.vendor

    discount = get_object_or_404(
        Discount,
        pk=pk,
        vendor=vendor
    )

    name = request.POST.get('name', '').strip()
    discount_type = request.POST.get('discount_type', '').strip()
    value = request.POST.get('value', '0').strip()
    valid_from = request.POST.get('valid_from', '').strip()
    valid_till = request.POST.get('valid_till', '').strip()
    valid_days = ','.join(request.POST.getlist('valid_days'))

    item_type = request.POST.get('edit_item_type', '').strip()

    product_ids = request.POST.getlist('product_id')
    service_ids = request.POST.getlist('service_id')

    is_active = request.POST.get('status') == 'on'
    image = request.FILES.get('image')

    if not all([name, discount_type, value, valid_from, valid_till, item_type]):
        messages.error(request, 'Please fill in all required fields.')
        return redirect('vendor_discounts')

    if discount_type not in ['percentage', 'flat']:
        messages.error(request, 'Invalid discount type.')
        return redirect('vendor_discounts')

    if item_type not in ['product', 'service']:
        messages.error(request, 'Invalid discount target.')
        return redirect('vendor_discounts')

    try:
        discount_value = Decimal(value)

        if discount_value <= 0:
            raise InvalidOperation

        if discount_type == 'percentage' and discount_value > 100:
            messages.error(request, 'Percentage discount cannot exceed 100%.')
            return redirect('vendor_discounts')

        # VALIDATE SELECTED ITEMS
        products = Product.objects.none()
        services = Service_db.objects.none()

        if item_type == 'product':

            product_ids = list(set(product_ids))

            if not product_ids:
                messages.error(request, 'Please select at least one product.')
                return redirect('vendor_discounts')

            products = Product.objects.filter(
                id__in=product_ids,
                vendor=vendor,
                status='active'
            )

            if products.count() != len(product_ids):
                messages.error(request, 'Invalid product selection.')
                return redirect('vendor_discounts')

        else:

            service_ids = list(set(service_ids))

            if not service_ids:
                messages.error(request, 'Please select at least one service.')
                return redirect('vendor_discounts')

            services = Service_db.objects.filter(
                id__in=service_ids,
                vendor=vendor,
                status='active'
            )

            if services.count() != len(service_ids):
                messages.error(request, 'Invalid service selection.')
                return redirect('vendor_discounts')

        # UPDATE DISCOUNT
        discount.name = name
        discount.discount_type = discount_type
        discount.value = discount_value
        discount.applicable_for = 'specific'
        discount.valid_from = valid_from
        discount.valid_till = valid_till
        discount.valid_days = valid_days
        discount.is_active = is_active

        if image:
            discount.image = image

        discount.save()

        # UPDATE MULTIPLE SELECTIONS
        discount.products.set(products)
        discount.services.set(services)

        messages.success(
            request,
            f'Discount "{discount.name}" updated successfully.'
        )

    except (InvalidOperation, ValueError):
        messages.error(request, 'Invalid discount value.')

    except Exception as e:
        messages.error(request, f'Error updating discount: {e}')

    return redirect('vendor_discounts')


# def vendor_edit_discount(request, pk):
#     if request.method != 'POST':
#         return redirect('vendor_discounts')
#     vendor   = request.vendor
#     discount = get_object_or_404(Discount, pk=pk, vendor=vendor) 
#     name          = request.POST.get('name', '').strip()
#     discount_type = request.POST.get('discount_type', '').strip()
#     value         = request.POST.get('value', '0').strip()
#     valid_from    = request.POST.get('valid_from', '').strip()
#     valid_till    = request.POST.get('valid_till', '').strip()
#     valid_days    = ','.join(request.POST.getlist('valid_days'))
#     product_ids   = request.POST.getlist('product_ids')
#     is_active     = request.POST.get('status') == 'on'
#     if not all([name, discount_type, value, valid_from, valid_till]):
#         messages.error(request, 'Please fill in all required fields.')
#         return redirect('vendor_discounts')
#     try:
#         discount.name           = name
#         discount.discount_type  = discount_type
#         discount.value          = value
#         discount.applicable_for = 'specific' if product_ids else 'all'
#         discount.valid_from     = valid_from
#         discount.valid_till     = valid_till
#         discount.valid_days     = valid_days
#         discount.is_active      = is_active
#         discount.save()
#         if product_ids:
#             vendor_product_ids = Product.objects.filter(
#                 id__in=product_ids, vendor=vendor
#             ).values_list('id', flat=True)
#             discount.products.set(vendor_product_ids)
#         else:
#             discount.products.clear()
#         messages.success(request, f'Discount "{discount.name}" updated successfully.')
#     except Exception as e:
#         messages.error(request, f'Error updating discount: {e}')
#     return redirect('vendor_discounts')
 
@vendor_login_required
def vendor_delete_discount(request, pk):
    """Delete a discount — only if it belongs to the logged-in vendor."""
    vendor   = request.vendor
    discount = get_object_or_404(Discount, pk=pk, vendor=vendor)  
    try:
        name = discount.name
        discount.delete()
        messages.success(request, f'Discount "{name}" deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting discount: {e}')
    return redirect('vendor_discounts')
 

@vendor_login_required
def vendor_get_discount_data(request, pk):
    vendor   = request.vendor
    discount = get_object_or_404(Discount, pk=pk, vendor=vendor) 
    return JsonResponse({
        'id':             discount.pk,
        'name':           discount.name,
        'discount_type':  discount.discount_type,
        'value':          str(discount.value),
        'applicable_for': discount.applicable_for,
        'product_ids':    list(discount.products.values_list('id', flat=True)),
        'valid_from':     discount.valid_from.strftime('%Y-%m-%d'),
        'valid_till':     discount.valid_till.strftime('%Y-%m-%d'),
        'valid_days':     discount.get_valid_days_list(),
        'is_active':      discount.is_active,
    })
 



# -------------------------vendorprofile-------------------------

@vendor_login_required
def vendor_profile(request):
    vendor = request.vendor
    if request.method == 'POST':
        vendor.name = request.POST.get('name', '').strip()
        vendor.legal_name = request.POST.get('legal_name', '').strip()
        vendor.shop_name = request.POST.get('shop_name', '').strip()
        vendor.tagline = request.POST.get('tagline', '').strip()
        vendor.contact_person = request.POST.get('contact_person', '').strip()
        vendor.phone = request.POST.get('phone', '').strip()
        vendor.support_email = request.POST.get('support_email', '').strip()
        vendor.whatsapp = request.POST.get('whatsapp', '').strip()
        vendor.address = request.POST.get('address', '').strip()
        vendor.city = request.POST.get('city', '').strip()
        vendor.state = request.POST.get('state', '').strip()
        vendor.pincode = request.POST.get('pincode', '').strip()
        if request.FILES.get('logo'):
            vendor.logo = request.FILES['logo']
        try:
            vendor.save()
            messages.success(request, 'Profile updated successfully!')
        except Exception as e:
            messages.error(request, f'Error updating profile: {e}')
        return redirect('vendor_profile')
    context = {
        'vendor': vendor,
        'page_title': 'Vendor Profile',
        'INDIA_STATES': INDIA_STATES,
    }
    return render(request, 'vendor/vendor_profile.html', context)

# -----------------------vendor settings----------------------------

@vendor_login_required
def vendor_settings(request):
    vendor = request.vendor
    context = {
        'vendor': vendor,
        'page_title': 'Settings',
    }
    return render(request, 'vendor/vendor_settings.html', context)


@vendor_login_required
def vendor_change_password(request):
    if request.method != 'POST':
        return redirect('vendor_settings')
    vendor = request.vendor
    current_password = request.POST.get('current_password', '').strip()
    new_password     = request.POST.get('new_password', '').strip()
    confirm_password = request.POST.get('confirm_password', '').strip()
    if vendor.password != current_password:
        messages.error(request, 'Current password is incorrect.')
        return redirect('vendor_settings')
    if len(new_password) < 6:
        messages.error(request, 'New password must be at least 6 characters.')
        return redirect('vendor_settings')
    if new_password != confirm_password:
        messages.error(request, 'New passwords do not match.')
        return redirect('vendor_settings')
    if new_password == current_password:
        messages.error(request, 'New password must be different from current password.')
        return redirect('vendor_settings')
    vendor.password = new_password
    vendor.save(update_fields=['password'])
    messages.success(request, 'Password changed successfully!')
    return redirect('vendor_settings')


@vendor_login_required
def vendor_delete_account(request):
    if request.method != 'POST':
        return redirect('vendor_settings')
    vendor = request.vendor
    reason      = request.POST.get('reason', '')
    reason_text = request.POST.get('reason_text', '')
    vendor.delete()
    request.session.flush()
    messages.success(request, 'Your account has been permanently deleted.')
    return redirect('vendor_login')


# -----------------------vendor reviews-----------------------

@vendor_login_required
def vendor_reviews(request):
    vendor = request.vendor
    reviews = Review.objects.filter(
        product__vendor=vendor
    ).select_related('product', 'customer').order_by('-created_at')
    status_filter = request.GET.get('status', '').strip()
    rating_filter = request.GET.get('rating', '').strip()
    search        = request.GET.get('search', '').strip()
    if status_filter in ['published', 'pending', 'rejected']:
        reviews = reviews.filter(status=status_filter)
    if rating_filter.isdigit():
        reviews = reviews.filter(rating=int(rating_filter))
    if search:
        reviews = reviews.filter(
            Q(reviewer_name__icontains=search) |
            Q(product__name__icontains=search) |
            Q(title__icontains=search) |
            Q(body__icontains=search)
        )
    all_reviews     = Review.objects.filter(product__vendor=vendor)
    total_count     = all_reviews.count()
    published_count = all_reviews.filter(status='published').count()
    pending_count   = all_reviews.filter(status='pending').count()
    rejected_count  = all_reviews.filter(status='rejected').count()
    avg_rating      = all_reviews.filter(
                          status='published'
                      ).aggregate(avg=Avg('rating'))['avg'] or 0
    rating_breakdown = {}
    for i in range(1, 6):
        rating_breakdown[i] = all_reviews.filter(rating=i).count()
    paginator = Paginator(reviews, 10)
    page_obj  = paginator.get_page(request.GET.get('page', 1))
    context = {
        'vendor':           vendor,
        'page_title':       'Reviews',
        'page_obj':         page_obj,
        'total_count':      total_count,
        'published_count':  published_count,
        'pending_count':    pending_count,
        'rejected_count':   rejected_count,
        'avg_rating':       avg_rating,
        'rating_breakdown': rating_breakdown,
        'status_filter':    status_filter,
        'rating_filter':    rating_filter,
        'search':           search,
    }
    return render(request, 'vendor/vendor_reviews.html', context)



@vendor_login_required
def vendor_review_action(request, review_id):
    if request.method != 'POST':
        return redirect('vendor_reviews')
    vendor = request.vendor
    review = get_object_or_404(Review, id=review_id, product__vendor=vendor)
    action = request.POST.get('action', '')
    if action == 'approve':
        review.status = 'published'
        review.save(update_fields=['status'])
        messages.success(request, f'Review by {review.reviewer_name} approved.')
    elif action == 'reject':
        review.status = 'rejected'
        review.save(update_fields=['status'])
        messages.success(request, f'Review by {review.reviewer_name} rejected.')
    elif action == 'delete':
        review.delete()
        messages.success(request, 'Review deleted successfully.')
        return redirect('vendor_reviews')
    elif action == 'reply':
        reply = request.POST.get('admin_reply', '').strip()
        if reply:
            review.admin_reply = reply
            review.save(update_fields=['admin_reply'])
            messages.success(request, 'Reply saved successfully.')
        else:
            messages.error(request, 'Reply cannot be empty.')
    return redirect('vendor_reviews')


def vendor_review_detail_ajax(request, review_id):
    vendor_id = request.session.get('vendor_id')
    if not vendor_id:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    review = get_object_or_404(
        Review.objects.select_related('product', 'customer'),
        id=review_id, product__vendor_id=vendor_id
    )
    return JsonResponse({
        'id':            review.id,
        'reviewer_name': review.reviewer_name or 'Anonymous',
        'reviewer_email':review.reviewer_email,
        'rating':        review.rating,
        'title':         review.title,
        'body':          review.body,
        'status':        review.status,
        'admin_reply':   review.admin_reply,
        'product_name':  review.product.name,
        'product_id':    review.product.id,
        'created_at':    review.created_at.strftime('%d %b %Y, %H:%M'),
    })


# -------------------global search----------------------

@vendor_login_required
def vendor_global_search(request):
    vendor = request.vendor
    query  = request.GET.get('q', '').strip()
    if not query or len(query) < 2:
        return JsonResponse({'results': []})
    results = []
    products = Product.objects.filter(
        vendor=vendor
    ).filter(
        Q(name__icontains=query) |
        Q(brand__icontains=query) |
        Q(sku__icontains=query) |
        Q(product_id__icontains=query)
    )[:5]
    for p in products:
        results.append({
            'type':     'Product',
            'icon':     'solar:box-minimalistic-bold-duotone',
            'title':    p.name,
            'subtitle': f'₹{p.price} · {p.get_status_display()}',
            'url':      f'/vendor/products/{p.pk}/detail/',
            'color':    'primary',
        })
    orders = Order_db.objects.filter(
        vendor=vendor
    ).filter(
        Q(order_number__icontains=query) |
        Q(order_id__icontains=query) |
        Q(shipping_name__icontains=query) |
        Q(shipping_phone__icontains=query)
    )[:5]
    for o in orders:
        results.append({
            'type':     'Order',
            'icon':     'solar:bag-smile-bold-duotone',
            'title':    o.order_number,
            'subtitle': f'{o.shipping_name or "Guest"} · ₹{o.total_amount}',
            'url':      f'/vendor/orders/{o.pk}/',
            'color':    'success',
        })
    customers = Customer_db.objects.filter(
        Q(full_name__icontains=query) |
        Q(email__icontains=query) |
        Q(phone__icontains=query) |
        Q(username__icontains=query)
    )[:4]
    for c in customers:
        results.append({
            'type':     'Customer',
            'icon':     'solar:users-group-rounded-bold-duotone',
            'title':    c.full_name,
            'subtitle': f'{c.email} · {c.phone}',
            'url':      f'/vendor/customers/',
            'color':    'info',
        })
    coupons = Coupon.objects.filter(
        Q(name__icontains=query) |
        Q(code__icontains=query)
    )[:3]
    for c in coupons:
        results.append({
            'type':     'Coupon',
            'icon':     'solar:ticket-sale-bold-duotone',
            'title':    c.name,
            'subtitle': f'Code: {c.code}',
            'url':      f'/vendor/coupons/',
            'color':    'warning',
        })
    variants = ProductVariant_db.objects.filter(
        name__icontains=query
    )[:3]
    for v in variants:
        results.append({
            'type':     'Variant',
            'icon':     'solar:box-bold-duotone',
            'title':    v.name,
            'subtitle': 'Variant Attribute',
            'url':      '/vendor/variants/',
            'color':    'secondary',
        })
    return JsonResponse({'results': results, 'query': query})



# ----------------------sales report-----------------------
@vendor_login_required
def vendor_sales_report(request):
    vendor = request.vendor
    date_range = request.GET.get('range', 'last_30')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    report_type = request.GET.get('report_type', 'all')
    payment_status = request.GET.get('payment_status', '')
    order_status = request.GET.get('order_status', '')
    booking_status = request.GET.get('booking_status', '')

    today = timezone.now().date()

    show_sales = vendor.vendor_type in ['product', 'both']
    show_bookings = vendor.vendor_type in ['service', 'both']

    order_items = OrderItem_db.objects.none()

    if show_sales:

        order_items = OrderItem_db.objects.filter(
            vendor=vendor
        ).select_related(
            'order',
            'order__customer',
            'product'
        )
        if date_range == 'last_7':
            order_items = order_items.filter(
                order__created_at__date__gte=today - timedelta(days=7)
            )

        elif date_range == 'this_month':
            order_items = order_items.filter(
                order__created_at__month=today.month,
                order__created_at__year=today.year
            )

        elif date_range == 'this_year':
            order_items = order_items.filter(
                order__created_at__year=today.year
            )

        elif date_range == 'custom' and from_date and to_date:
            order_items = order_items.filter(
                order__created_at__date__range=[from_date, to_date]
            )

        else:
            order_items = order_items.filter(
                order__created_at__date__gte=today - timedelta(days=30)
            )
        if payment_status:
            order_items = order_items.filter(
                order__payment_status=payment_status
            )
        if order_status:
            order_items = order_items.filter(
                order__order_status=order_status
            )

    bookings = ServiceBooking_db.objects.none()
    booking_metrics = {
        'revenue': Decimal('0.00')
    }
    if show_bookings:

        bookings = ServiceBooking_db.objects.filter(
            vendor=vendor
        ).select_related(
            'customer',
            'service'
        )
        if date_range == 'last_7':
            bookings = bookings.filter(
                created_at__date__gte=today - timedelta(days=7)
            )

        elif date_range == 'this_month':
            bookings = bookings.filter(
                created_at__month=today.month,
                created_at__year=today.year
            )

        elif date_range == 'this_year':
            bookings = bookings.filter(
                created_at__year=today.year
            )

        elif date_range == 'custom' and from_date and to_date:
            bookings = bookings.filter(
                created_at__date__range=[from_date, to_date]
            )

        else:
            bookings = bookings.filter(
                created_at__date__gte=today - timedelta(days=30)
            )
        if payment_status:
            bookings = bookings.filter(
                payment_status=payment_status
            )
        if booking_status:
            bookings = bookings.filter(
                booking_status=booking_status
            )
        if order_status:
            bookings = bookings.filter(
                booking_status=order_status
            )
    if report_type == 'sales':
        bookings = ServiceBooking_db.objects.none()

    elif report_type == 'bookings':
        order_items = OrderItem_db.objects.none()


    sales_metrics = order_items.aggregate(
        revenue=Sum('line_total'),
        orders_count=Count('order', distinct=True),
        units_sold=Sum('quantity'),
        avg_val=Avg('line_total')
    )

    total_sales = sales_metrics['revenue'] or Decimal('0.00')

    total_orders = sales_metrics['orders_count'] or 0

    items_sold = sales_metrics['units_sold'] or 0

    avg_order_value = sales_metrics['avg_val'] or Decimal('0.00')


    booking_metrics = bookings.aggregate(
        total_amount=Sum('total_amount'),
        total_bookings=Count('id'),
        vendor_earnings=Sum('vendor_amount'),
        refund_amount=Sum('refund_amount')
    )

    total_booking_amount = (
        booking_metrics['total_amount'] or Decimal('0.00')
    )
    total_revenue = total_sales + total_booking_amount
    total_bookings = booking_metrics['total_bookings'] or 0

    booking_vendor_earnings = (
        booking_metrics['vendor_earnings'] or Decimal('0.00')
    )

    booking_refund = (
        booking_metrics['refund_amount'] or Decimal('0.00')
    )

    sales_refund = Decimal('0.00')
    sales_net_earnings = Decimal('0.00')

    sales_rows = []

    grouped_items = defaultdict(list)

    for item in order_items.order_by('-order__created_at'):
        grouped_items[item.order_id].append(item)

    for order_id, items in grouped_items.items():

        order = items[0].order

        vendor_items_total = sum(
            (item.line_total for item in items),
            Decimal('0.00')
        )

        order_refund = order.refund_amount or Decimal('0.00')
        order_subtotal = order.subtotal or Decimal('0.00')

        if order_subtotal > 0:
            vendor_refund = (
                order_refund * vendor_items_total / order_subtotal
            ).quantize(Decimal('0.01'))
        else:
            vendor_refund = Decimal('0.00')

        for index, item in enumerate(items):

            if index == len(items) - 1:
                item_refund = vendor_refund - sum(
                    (row.get('refund_amount', Decimal('0.00'))
                     for row in sales_rows
                     if row.get('order_id') == order.order_id),
                    Decimal('0.00')
                )
            elif vendor_items_total > 0:
                item_refund = (
                    vendor_refund * item.line_total / vendor_items_total
                ).quantize(Decimal('0.01'))
            else:
                item_refund = Decimal('0.00')

            commission = (
                item.line_total * (order.commission_rate or Decimal('0.00'))
                / Decimal('100')
            ).quantize(Decimal('0.01'))

            net_amount = item.line_total - commission - item_refund

            sales_refund += item_refund
            sales_net_earnings += net_amount

            sales_rows.append({
                'date': order.created_at,
                'type': 'Sale',
                'order_id': order.order_id,
                'customer': order.customer,
                'item_name': item.product_name,
                'quantity': item.quantity,
                'total_amount': item.line_total,
                'refund_amount': item_refund,
                'net_amount': net_amount,
                'payment_method': order.get_payment_method_display(),
                'payment_status': order.get_payment_status_display(),
                'transaction_status': order.get_order_status_display(),
                'order': order,
                'booking': None,
            })
    booking_rows = []

    for booking in bookings.order_by('-created_at'):

        refund = booking.refund_amount or Decimal('0.00')

        vendor_amount = booking.vendor_amount or Decimal('0.00')

        net_amount = vendor_amount - refund

        booking_rows.append({
            'date': booking.created_at,
            'type': 'Booking',
            'order_id': booking.booking_id,
            'customer': booking.customer,
            'item_name': booking.service_name,
            'quantity': 1,
            'total_amount': booking.total_amount,
            'refund_amount': refund,
            'net_amount': net_amount,
            'payment_method': booking.get_payment_method_display(),
            'payment_status': booking.get_payment_status_display(),
            'transaction_status': booking.get_booking_status_display(),
            'order': None,
            'booking': booking,
        })
    report_rows = sales_rows + booking_rows

    report_rows.sort(
        key=lambda row: row['date'],
        reverse=True
    )
    # Excel Export
    if request.GET.get('export') == 'excel':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Vendor Report"

        # Headers
        worksheet.append([
            'Date',
            'Type',
            'ID',
            'Customer',
            'Product / Service',
            'Qty',
            'Amount',
            'Refund',
            'Net Amount',
            'Payment',
            'Payment Status',
            'Status'
        ])

        # All filtered records
        for row in report_rows:

            worksheet.append([
                row['date'].strftime('%d-%m-%Y') if row['date'] else '',
                row['type'],
                row['order_id'],
                str(row['customer']) if row['customer'] else '',
                row['item_name'],
                row['quantity'],
                float(row['total_amount'] or 0),
                float(row['refund_amount'] or 0),
                float(row['net_amount'] or 0),
                row['payment_method'],
                row['payment_status'],
                row['transaction_status']
            ])

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="vendor_report.xlsx"'
        )

        workbook.save(response)

        return response
    total_refund = sales_refund + booking_refund

    total_net_earnings = sales_net_earnings + (
        booking_vendor_earnings - booking_refund
    )

    # chart_qs = (
    #     OrderItem_db.objects.filter(
    #         vendor=vendor,
    #         order__created_at__year=today.year
    #     )
    #     .annotate(month=TruncMonth('order__created_at'))
    #     .values('month')
    #     .annotate(m_revenue=Sum('line_total'))
    #     .order_by('month')
    # ) if show_sales else []
    # Filtered Revenue Analytics

    if date_range == 'last_7':
        chart_start = today - timedelta(days=6)
        chart_end = today

    elif date_range == 'last_30':
        chart_start = today - timedelta(days=29)
        chart_end = today

    elif date_range == 'this_month':
        chart_start = today.replace(day=1)
        chart_end = today

    elif date_range == 'this_year':
        chart_start = today.replace(month=1, day=1)
        chart_end = today

    elif date_range == 'custom':
        chart_start = parse_date(from_date) if from_date else today - timedelta(days=29)
        chart_end = parse_date(to_date) if to_date else today

    else:
        chart_start = today - timedelta(days=29)
        chart_end = today


    # Custom range long aanenkil monthly chart
    monthly_chart = (
        date_range == 'this_year' or
        (chart_end - chart_start).days > 60
    )

    chart_data = {}

    # Filtered report rows use cheyyunnu
    for row in report_rows:

        row_date = row['date']

        if hasattr(row_date, 'date'):
            row_date = row_date.date()

        if not row_date:
            continue

        amount = float(row['total_amount'] or 0)

        if monthly_chart:
            key = row_date.strftime('%Y-%m')
        else:
            key = row_date.strftime('%Y-%m-%d')

        chart_data[key] = chart_data.get(key, 0) + amount


    chart_labels = []
    chart_values = []

    if monthly_chart:

        current = chart_start.replace(day=1)

        while current <= chart_end:

            key = current.strftime('%Y-%m')

            chart_labels.append(current.strftime('%b %Y'))
            chart_values.append(chart_data.get(key, 0))

            if current.month == 12:
                current = current.replace(
                    year=current.year + 1,
                    month=1
                )
            else:
                current = current.replace(
                    month=current.month + 1
                )

    else:

        current = chart_start

        while current <= chart_end:

            key = current.strftime('%Y-%m-%d')

            chart_labels.append(current.strftime('%d %b'))
            chart_values.append(chart_data.get(key, 0))

            current += timedelta(days=1)
    # monthly_revenue = [0] * 12

    # for entry in chart_qs:

    #     if entry['month']:
    #         monthly_revenue[
    #             entry['month'].month - 1
    #         ] = float(entry['m_revenue'])
    paginator = Paginator(report_rows, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {

        'vendor_type': vendor.vendor_type,
        'show_sales': show_sales,
        'show_bookings': show_bookings,

        'date_range': date_range,
        'from_date': from_date,
        'to_date': to_date,
        'report_type': report_type,
        'payment_status': payment_status,
        'order_status': order_status,
        'booking_status': booking_status,

        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'items_sold': items_sold,
        'avg_order_value': avg_order_value,

        'total_bookings': total_bookings,
        'total_booking_amount': total_booking_amount,

        'total_refund': total_refund,
        'net_earnings': total_net_earnings,

        'report_rows': page_obj,
        'page_obj': page_obj,
        'chart_revenue_json': json.dumps(chart_values),
        'chart_months_json': json.dumps(chart_labels),

        # 'chart_revenue_json': json.dumps(monthly_revenue),

        'recent_items': order_items.order_by(
            '-order__created_at'
        )[:15],


    }

    return render(
        request,
        'vendor/vendor_sales_report.html',
        context
    )
# @vendor_login_required
# def vendor_sales_report(request):
#     vendor = request.vendor
#     date_range = request.GET.get('range', 'last_30')
#     from_date = request.GET.get('from_date')
#     to_date = request.GET.get('to_date')
#     order_status = request.GET.get('order_status')
#     order_items = OrderItem_db.objects.filter(vendor=vendor)
#     today = timezone.now().date()
#     if date_range == 'last_7':
#         order_items = order_items.filter(order__created_at__date__gte=today - timedelta(days=7))
#     elif date_range == 'this_month':
#         order_items = order_items.filter(order__created_at__month=today.month, order__created_at__year=today.year)
#     elif date_range == 'this_year':
#         order_items = order_items.filter(order__created_at__year=today.year)
#     elif date_range == 'custom' and from_date and to_date:
#         order_items = order_items.filter(order__created_at__date__range=[from_date, to_date])
#     else:
#         order_items = order_items.filter(order__created_at__date__gte=today - timedelta(days=30))
#     if order_status:
#         order_items = order_items.filter(order__order_status=order_status)
#     metrics = order_items.aggregate(
#         revenue=Sum('line_total'),
#         orders_count=Count('order', distinct=True),
#         units_sold=Sum('quantity'),
#         avg_val=Avg('line_total'))
#     total_revenue = metrics['revenue'] or 0
#     platform_fee = float(total_revenue) * 0.10
#     net_earnings = float(total_revenue) - platform_fee
#     chart_qs = (
#         OrderItem_db.objects.filter(vendor=vendor, order__created_at__year=today.year)
#         .annotate(month=TruncMonth('order__created_at')) 
#         .values('month')
#         .annotate(m_revenue=Sum('line_total'))
#         .order_by('month'))
#     monthly_revenue = [0] * 12
#     for entry in chart_qs:
#         if entry['month']:
#             monthly_revenue[entry['month'].month - 1] = float(entry['m_revenue'])
#     context = {
#         'total_revenue': total_revenue,
#         'total_orders': metrics['orders_count'] or 0,
#         'items_sold': metrics['units_sold'] or 0,
#         'avg_order_value': metrics['avg_val'] or 0,
#         'net_earnings': net_earnings,
#         'chart_revenue_json': json.dumps(monthly_revenue),
#         'recent_items': order_items.select_related('order', 'product').order_by('-order__created_at')[:15],
#     }
#     return render(request, 'vendor/vendor_sales_report.html', context)


# --------------------product report------------------------

@vendor_login_required
def vendor_product_report(request):
    vendor = request.vendor
    search_query = request.GET.get('search', '').strip()
    category_filter = request.GET.get('category', '').strip()
    stock_status = request.GET.get('stock_status', '').strip()
    products = Product.objects.filter(vendor=vendor).select_related(
        'category', 'unit'
    ).prefetch_related('images', 'reviews', 'order_items')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(sku__icontains=search_query) |
            Q(brand__icontains=search_query))
    if category_filter:
        try:
            products = products.filter(category_id=int(category_filter))
        except (ValueError, TypeError):
            pass
    if stock_status == 'in_stock':
        products = products.filter(stock__gt=10)
    elif stock_status == 'low_stock':
        products = products.filter(stock__lte=10, stock__gt=0)
    elif stock_status == 'out_of_stock':
        products = products.filter(stock=0)
    products = products.annotate(
        review_count=Count('reviews', filter=Q(reviews__status='published')),
        avg_rating=Avg('reviews__rating', filter=Q(reviews__status='published')),
        units_sold=Coalesce(
            Sum('order_items__quantity', filter=Q(order_items__order__order_status='delivered')),
            0),
        revenue_generated=Coalesce(
            Sum('order_items__line_total', filter=Q(order_items__order__order_status='delivered')),
            Decimal('0.00')),).order_by('-revenue_generated')
    total_products = Product.objects.filter(vendor=vendor).count()
    active_products = Product.objects.filter(vendor=vendor, status='active').count()
    low_stock_items = Product.objects.filter(
        vendor=vendor,
        stock__lte=10,
        stock__gt=0
    ).count()
    out_of_stock_items = Product.objects.filter(vendor=vendor, stock=0).count()
    delivered_items = OrderItem_db.objects.filter(
        product__vendor=vendor,
        order__order_status='delivered'
    ).select_related('order')
    total_revenue = delivered_items.aggregate(
        total=Coalesce(Sum('line_total'), Decimal('0.00'))
    )['total']
    total_units_sold = delivered_items.aggregate(
        total=Coalesce(Sum('quantity'), 0)
    )['total']
    avg_rating = Review.objects.filter(
        product__vendor=vendor,
        status='published'
    ).aggregate(
        avg=Avg('rating')
    )['avg'] or Decimal('0.00')

    # Excel Export
    if request.GET.get('export') == 'excel':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Product Report"

        # Headers
        worksheet.append([
            'Product Name',
            'SKU',
            'Brand',
            'Category',
            'Unit',
            'Price',
            'Stock',
            'Stock Status',
            'Units Sold',
            'Revenue Generated',
            'Total Reviews',
            'Average Rating'
        ])

        # Header Styling
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(
                start_color='2563EB',
                end_color='2563EB',
                fill_type='solid'
            )
            cell.alignment = Alignment(horizontal='center')

        # All Filtered Products
        for product in products:

            if product.stock == 0:
                stock_label = 'Out of Stock'
            elif product.stock <= 10:
                stock_label = 'Low Stock'
            else:
                stock_label = 'In Stock'

            worksheet.append([
                product.name or '',
                product.sku or '',
                product.brand or '',
                product.category.name if product.category else '',
                str(product.unit) if product.unit else '',
                float(product.price or 0),
                product.stock or 0,
                stock_label,
                product.units_sold or 0,
                float(product.revenue_generated or 0),
                product.review_count or 0,
                round(float(product.avg_rating or 0), 1)
            ])

        # Auto Column Width
        for column_cells in worksheet.columns:

            max_length = 0
            column_letter = column_cells[0].column_letter

            for cell in column_cells:
                if cell.value:
                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )

            worksheet.column_dimensions[column_letter].width = max_length + 5

        # Response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="product_report.xlsx"'
        )

        workbook.save(response)

        return response

    top_products = products.filter(revenue_generated__gt=0)[:5]
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_orders = Order_db.objects.filter(
        items__product__vendor=vendor,
        order_status='delivered',
        delivered_at__gte=thirty_days_ago
    ).distinct() 
    recent_revenue = recent_orders.aggregate(
        total=Coalesce(Sum('total_amount'), Decimal('0.00'))
    )['total']
    recent_units = OrderItem_db.objects.filter(
        product__vendor=vendor,
        order__order_status='delivered',
        order__delivered_at__gte=thirty_days_ago
    ).aggregate(
        total=Coalesce(Sum('quantity'), 0)
    )['total']    
    monthly_data = OrderItem_db.objects.filter(
        product__vendor=vendor,
        order__order_status='delivered'
    ).annotate(
        month=TruncMonth('order__delivered_at')
    ).values('month').annotate(
        revenue=Coalesce(Sum('line_total'), Decimal('0.00')),
        units=Coalesce(Sum('quantity'), 0)
    ).order_by('month')
    months = []
    revenues = []
    units = []
    now = timezone.now()
    for i in range(5, -1, -1):
        month_date = now - timedelta(days=30*i)
        month_key = month_date.strftime('%Y-%m-01')
        month_label = month_date.strftime('%b')
        months.append(month_label) 
        month_data = next(
            (m for m in monthly_data if m['month'] and m['month'].strftime('%Y-%m-01') == month_key),
            None
        )
        revenues.append(float(month_data['revenue']) if month_data else 0)
        units.append(month_data['units'] if month_data else 0)
    paginator = Paginator(products, 10)
    page_number = request.GET.get('page', 1)
    products_page = paginator.get_page(page_number)
    categories = Category_db.objects.filter(is_active=True).order_by('name')
    context = {
        'vendor': vendor,
        'products': products_page,
        'categories': categories,
        'search_query': search_query,
        'category_filter': category_filter,
        'stock_status': stock_status,
        'total_products': total_products,
        'active_products': active_products,
        'low_stock_items': low_stock_items,
        'out_of_stock_items': out_of_stock_items,
        'total_revenue': total_revenue,
        'total_units_sold': total_units_sold,
        'avg_rating': round(float(avg_rating), 1) if avg_rating else 0,
        'top_products': top_products,
        'recent_revenue': recent_revenue,
        'recent_units': recent_units,
        'recent_orders_count': recent_orders.count(),
        'months_json': months,
        'revenues_json': revenues,
        'units_json': units,
    }
    return render(request, 'vendor/vendor_product_report.html', context)

# ---------------------service report-----------------------

@vendor_login_required
def vendor_service_report(request):
    vendor = request.vendor

    status_filter = request.GET.get('status', '').strip()
    category_filter = request.GET.get('category', '').strip()
    search_query = request.GET.get('search', '').strip()

    services = Service_db.objects.filter(
        vendor=vendor
    ).select_related(
        'service_category'
    ).prefetch_related('bookings')

    if search_query:
        services = services.filter(
            Q(name__icontains=search_query) |
            Q(service_id__icontains=search_query)
        )

    if status_filter:
        services = services.filter(status=status_filter)

    if category_filter:
        services = services.filter(
            service_category_id=category_filter
        )

    # Service-wise booking and revenue details
    services = services.annotate(
        total_bookings=Count(
            'bookings',
            filter=Q(bookings__booking_status='completed'),
            distinct=True
        ),
        revenue_generated=Coalesce(
            Sum(
                'bookings__total_amount',
                filter=Q(bookings__booking_status='completed')
            ),
            Decimal('0.00')
        )
    ).order_by('-revenue_generated')

    # Excel Export
    if request.GET.get('export') == 'excel':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Service Report"

        # Headers
        worksheet.append([
            'Service Name',
            'Service ID',
            'Category',
            'Price',
            'Service Type',
            'Status',
            'Total Completed Bookings',
            'Revenue Generated'
        ])

        # Header Styling
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(
                start_color='2563EB',
                end_color='2563EB',
                fill_type='solid'
            )
            cell.alignment = Alignment(horizontal='center')

        # All Filtered Services
        for service in services:

            service_type = (
                'Home Service'
                if service.is_home_service
                else 'At Service Location'
            )

            worksheet.append([
                service.name or '',
                service.service_id or '',
                service.service_category.name
                    if service.service_category else '',
                float(service.price or 0),
                service_type,
                service.status or '',
                service.total_bookings or 0,
                float(service.revenue_generated or 0)
            ])

        # Auto Column Width
        for column_cells in worksheet.columns:
            max_length = 0
            column_letter = column_cells[0].column_letter

            for cell in column_cells:
                if cell.value:
                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )

            worksheet.column_dimensions[column_letter].width = max_length + 5

        # Response
        output = BytesIO()
        workbook.save(output)
        output.seek(0)

        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="service_report.xlsx"'
        )

        return response

    # Summary
    total_count = Service_db.objects.filter(vendor=vendor).count()

    active_count = Service_db.objects.filter(
        vendor=vendor,
        status='active'
    ).count()

    home_count = Service_db.objects.filter(
        vendor=vendor,
        is_home_service=True
    ).count()

    active_ratio = round(
        (active_count / total_count) * 100, 1
    ) if total_count > 0 else 0

    # Completed bookings
    completed_bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        booking_status='completed'
    )

    total_bookings = completed_bookings.count()

    total_revenue = completed_bookings.aggregate(
        total=Coalesce(
            Sum('total_amount'),
            Decimal('0.00')
        )
    )['total']

    # Top services
    top_services = services.filter(
        revenue_generated__gt=0
    )[:5]

    # Recent 30 days performance
    thirty_days_ago = timezone.now() - timedelta(days=30)

    recent_bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        booking_status='completed',
        completed_at__gte=thirty_days_ago
    )

    recent_revenue = recent_bookings.aggregate(
        total=Coalesce(
            Sum('total_amount'),
            Decimal('0.00')
        )
    )['total']

    recent_bookings_count = recent_bookings.count()

    # Monthly revenue and bookings
    monthly_data = ServiceBooking_db.objects.filter(
        vendor=vendor,
        booking_status='completed',
        completed_at__isnull=False
    ).annotate(
        month=TruncMonth('completed_at')
    ).values('month').annotate(
        revenue=Coalesce(
            Sum('total_amount'),
            Decimal('0.00')
        ),
        bookings=Count('id')
    ).order_by('month')

    months = []
    revenues = []
    bookings = []

    now = timezone.now()

    for i in range(5, -1, -1):
        month_date = now - timedelta(days=30 * i)
        month_key = month_date.strftime('%Y-%m-01')

        months.append(month_date.strftime('%b'))

        month_data = next(
            (
                m for m in monthly_data
                if m['month'] and
                m['month'].strftime('%Y-%m-01') == month_key
            ),
            None
        )

        revenues.append(
            float(month_data['revenue']) if month_data else 0
        )

        bookings.append(
            month_data['bookings'] if month_data else 0
        )

    # Pagination
    paginator = Paginator(services, 10)
    page_number = request.GET.get('page', 1)
    services_page = paginator.get_page(page_number)

    categories = ServiceCategory_db.objects.filter(
        is_active=True
    ).order_by('name')

    context = {
        'vendor': vendor,
        'services': services_page,
        'categories': categories,

        'status_filter': status_filter,
        'category_filter': category_filter,
        'search_query': search_query,

        'total_count': total_count,
        'active_count': active_count,
        'home_count': home_count,
        'active_ratio': active_ratio,

        'total_bookings': total_bookings,
        'total_revenue': total_revenue,

        'top_services': top_services,

        'recent_revenue': recent_revenue,
        'recent_bookings_count': recent_bookings_count,

        'months_json': months,
        'revenues_json': revenues,
        'bookings_json': bookings,
    }

    return render(
        request,
        'vendor/vendor_service_report.html',
        context
    )

# @vendor_login_required
# def vendor_service_report(request):
#     vendor = request.vendor
#     status_filter = request.GET.get('status', '')
#     category_filter = request.GET.get('category', '')
#     search_query = request.GET.get('search', '')
#     services = Service_db.objects.filter(vendor=vendor)
#     if search_query:
#         services = services.filter(name__icontains=search_query)
#     if status_filter:
#         services = services.filter(status=status_filter)
#     if category_filter:
#         services = services.filter(service_category_id=category_filter)
#     total_count = services.count()
#     active_count = services.filter(status='active').count()
#     home_count = services.filter(is_home_service=True).count()
#     active_ratio = 0
#     if total_count > 0:
#         active_ratio = round((active_count / total_count) * 100, 1)
#     recent_services = services.select_related('service_category').order_by('-created_at')[:10]
#     context = {
#         'page_title': 'Service Report',
#         'active_count': active_count,
#         'active_ratio': active_ratio,
#         'total_count': total_count,
#         'home_count': home_count,
#         'recent_services': recent_services,
#         'categories': ServiceCategory_db.objects.filter(is_active=True),
#         'status_filter': status_filter,
#         'category_filter': category_filter,
#         'search_query': search_query,
#     }
#     return render(request, 'vendor/vendor_service_report.html', context)



def get_status_badge(status):
    status_map = {
        'pending': 'warning',
        'confirmed': 'info',
        'processing': 'info',
        'shipped': 'primary',
        'delivered': 'success',
        'cancelled': 'danger',
        'returned': 'danger',
        'refunded': 'danger',
    }
    return status_map.get(status, 'secondary')

# ----------------------customer report------------------------

@vendor_login_required
def vendor_customer_report(request):
    all_customers = Customer_db.objects.all()
    customers = all_customers
    search_query = request.GET.get('customer', '').strip()
    if search_query:
        customers = customers.filter(
            Q(full_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    segment = request.GET.get('segment', '').strip()
    if segment == 'new':
        thirty_days_ago = timezone.now() - timedelta(days=30)
        customers = customers.filter(created_at__gte=thirty_days_ago)
    elif segment == 'loyal':
        customers = customers.filter(is_active=True)
    elif segment == 'at_risk':
        ninety_days_ago = timezone.now() - timedelta(days=90)
        customers = customers.filter(Q(updated_at__lt=ninety_days_ago) | Q(is_active=False)) 
    all_states = Customer_db.objects.exclude(
            state__isnull=True
        ).exclude(
            state=''
        ).values_list('state', flat=True).distinct().order_by('state')
    location = request.GET.get('location', '').strip()
    if location:
        customers = customers.filter(state__iexact=location)
    total_customers = all_customers.count()
    now = timezone.now()
    last_30 = now - timedelta(days=30)
    prev_30_start = now - timedelta(days=60)
    new_last_30 = all_customers.filter(created_at__gte=last_30).count()
    new_prev_30 = all_customers.filter(created_at__gte=prev_30_start, created_at__lt=last_30).count()   
    growth_percent = 0
    if new_prev_30 > 0:
        growth_percent = round(((new_last_30 - new_prev_30) / new_prev_30) * 100, 1)
    elif new_last_30 > 0:
        growth_percent = 100
    total_revenue = Order_db.objects.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    avg_clv = round(total_revenue / total_customers, 2) if total_customers > 0 else 0
    active_customers_count = all_customers.filter(is_active=True).count()
    repeat_rate = round((active_customers_count / total_customers * 100), 1) if total_customers > 0 else 0
    customers = customers.order_by('-updated_at')
    paginator = Paginator(customers, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    customer_list = []
    for customer in page_obj:
        customer_orders = Order_db.objects.filter(customer=customer)
        order_count = customer_orders.count()
        total_spent = customer_orders.filter(payment_status='paid').aggregate(total=Sum('total_amount'))['total'] or 0
        last_order_obj = customer_orders.order_by('-created_at').first()
        last_order_date = last_order_obj.created_at if last_order_obj else None
        days_since_created = (now - customer.created_at).days
        if days_since_created <= 30:
            segment_label = 'New Customer'
            status = 'New'
            status_badge = 'info'
        elif customer.is_active:
            segment_label = 'Active Customer'
            status = 'Active'
            status_badge = 'success'
        else:
            segment_label = 'Inactive'
            status = 'Inactive'
            status_badge = 'danger'
        customer_list.append({
            'customer': customer,
            'segment_label': segment_label,
            'last_order': last_order_date,
            'order_count': order_count,
            'total_spent': total_spent, 
            'status': status,
            'status_badge': status_badge,})

    # Excel Export
    if request.GET.get('export') == 'excel':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Customer Report"

        # Headers
        worksheet.append([
            'Customer Name',
            'Email',
            'Phone',
            'Location',
            'Customer Segment',
            'Status',
            'Total Orders',
            'Total Spent',
            'Last Order Date'
        ])

        # Header Styling
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(
                start_color='2563EB',
                end_color='2563EB',
                fill_type='solid'
            )
            cell.alignment = Alignment(horizontal='center')

        # Customer Records
        for row in customer_list:

            customer = row['customer']

            worksheet.append([
                customer.full_name or '',
                customer.email or '',
                customer.phone or '',
                customer.state or '',
                row['segment_label'],
                row['status'],
                row['order_count'],
                float(row['total_spent'] or 0),
                row['last_order'].strftime('%d-%m-%Y')
                if row['last_order'] else ''
            ])

        # Auto Column Width
        for column_cells in worksheet.columns:

            max_length = 0
            column_letter = column_cells[0].column_letter

            for cell in column_cells:
                if cell.value:
                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )

            worksheet.column_dimensions[column_letter].width = max_length + 5

        # Response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="customer_report.xlsx"'
        )

        workbook.save(response)

        return response

    context = {
        'customers': customer_list,
        'page_obj': page_obj,
        'total_customers': total_customers,
        'growth_percent': growth_percent,
        'avg_clv': avg_clv,
        'repeat_rate': repeat_rate,
        'repeat_customers': active_customers_count,
        'cart_abandonment': 0,
        'search_query': search_query,
        'selected_segment': segment,
        'all_states': all_states,
        'selected_location': location,
    }  
    return render(request, 'vendor/vendor_customer_report.html', context)

# ------quotations-------

@vendor_login_required
def vendor_quotations(request):

    vendor = request.vendor

    # BASE QUERYSET
    all_quotations = Quotation_db.objects.filter(
        vendor=vendor
    )

    quotations = all_quotations.exclude(
        status='complete'
    ).select_related(
        'customer', 'product'
    )

    # SEARCH
    search = request.GET.get('search', '').strip()

    if search:
        quotations = quotations.filter(
            Q(quotation_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(product__name__icontains=search)
        )

    # PRODUCT FILTER
    product_filter = request.GET.get('product', '')

    if product_filter:
        quotations = quotations.filter(
            product_id=product_filter
        )

    # CUSTOMER FILTER
    customer_filter = request.GET.get('customer', '')

    if customer_filter:
        quotations = quotations.filter(
            customer_id=customer_filter
        )

    # STATUS FILTER
    status_filter = request.GET.get('status', '')

    if status_filter:
        quotations = quotations.filter(
            status=status_filter
        )

    # DATE FILTER
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    if start_date:
        quotations = quotations.filter(
            created_at__date__gte=start_date
        )

    if end_date:
        quotations = quotations.filter(
            created_at__date__lte=end_date
        )

    # SORT
    sort = request.GET.get('sort', 'latest')

    if sort == 'oldest':
        quotations = quotations.order_by('created_at')

    elif sort == 'amount_low':
        quotations = quotations.order_by('total_amount')

    elif sort == 'amount_high':
        quotations = quotations.order_by('-total_amount')

    else:
        quotations = quotations.order_by('-created_at')

    # PRODUCT DROPDOWN
    products = Product.objects.filter(
        id__in=all_quotations.values_list(
            'product_id', flat=True
        ).distinct()
    )

    # CUSTOMER DROPDOWN
    customers = Customer_db.objects.filter(
        id__in=all_quotations.values_list(
            'customer_id', flat=True
        ).distinct()
    )

    # SUMMARY COUNTS - ALL VENDOR QUOTATIONS
    total_count = all_quotations.count()

    pending_count = all_quotations.filter(
        status='pending'
    ).count()

    processing_count = all_quotations.filter(
        status='processing'
    ).count()

    completed_count = all_quotations.filter(
        status='complete'
    ).count()

    return render(
        request,
        'vendor/vendor_quotations.html',
        {
            'quotations': quotations,
            'search': search,
            'sort': sort,

            'product_filter': product_filter,
            'customer_filter': customer_filter,
            'status_filter': status_filter,

            'products': products,
            'customers': customers,

            'start_date': start_date,
            'end_date': end_date,

            'total_count': total_count,
            'pending_count': pending_count,
            'processing_count': processing_count,
            'completed_count': completed_count,
        }
    )

@vendor_login_required
def vendor_quotation_detail(request, quotation_id):
    vendor = request.vendor
    quotation = get_object_or_404(
        Quotation_db.objects.select_related(
            'customer',
            'product',
            'vendor'
        ),
        id=quotation_id,
        vendor=vendor
    )
    return render(
        request,
        'vendor/vendor_quotation_detail.html',
        {
            'quotation': quotation,
        }
    )


@vendor_login_required
@require_POST
def vendor_quotation_status_update(request, quotation_id):
    vendor = request.vendor
    quotation = get_object_or_404(
        Quotation_db,
        id=quotation_id,
        vendor=vendor
    )
    new_status = request.POST.get('status')
    # Allowed status transitions
    allowed_transitions = {
        'pending': ['processing'],
        'processing': ['payment'],
        'payment': ['failed', 'proceed'],
    }
    current_status = quotation.status
    if new_status not in allowed_transitions.get(current_status, []):
        messages.error(request, "Invalid quotation status update.")
        return redirect(
            'vendor_quotation_detail',
            quotation_id=quotation.id
        )
    # Update quotation status
    quotation.status = new_status
    # Update payment status
    if new_status == 'failed':
        quotation.payment_status = 'failed'
    elif new_status == 'proceed':
        quotation.payment_status = 'paid'
    quotation.save()
    messages.success(
        request,
        f"Quotation status updated to {quotation.get_status_display()}."
    )

    return redirect(
        'vendor_quotation_detail',
        quotation_id=quotation.id
    )

@vendor_login_required
@require_POST
def vendor_quotation_convert_to_order(request, quotation_id):
    vendor = request.vendor
    with transaction.atomic():
        quotation = get_object_or_404(
            Quotation_db.objects.select_for_update(),
            id=quotation_id,
            vendor=vendor
        )
        # Already converted check
        if quotation.order:
            messages.info(request, "This quotation is already converted to an order.")
            return redirect(
                'vendor_order_detailss',
                order_id=quotation.order.order_id
            )
        # Validation
        if quotation.status != 'proceed':
            messages.error(request, "Only Proceed quotations can be converted.")
            return redirect('vendor_quotation_detail', quotation_id=quotation.id)
        if quotation.payment_status != 'paid':
            messages.error(request, "Payment must be completed before conversion.")
            return redirect('vendor_quotation_detail', quotation_id=quotation.id)
        if not quotation.customer or not quotation.product:
            messages.error(request, "Customer or product details are missing.")
            return redirect('vendor_quotation_detail', quotation_id=quotation.id)
        customer = quotation.customer
        product = quotation.product
        # Create Order
        order = Order_db.objects.create(
            order_type='vendor',
            vendor=vendor,
            customer=customer,
            subtotal=quotation.total_amount,
            discount_amount=0,
            coupon_discount=0,
            gift_card_amount=0,
            tax_amount=0,
            shipping_charge=0,
            total_amount=quotation.total_amount,
            payment_status='paid',
            payment_method={
                'upi': 'upi',
                'card': 'card',
                'net_banking': 'net_banking',
                'bank_transfer': 'other',
                'other': 'other',
            }.get(quotation.payment_method, 'other'),

            transaction_id=quotation.transaction_id,
            is_paid=True,

            order_status='pending',
            shipping_status='not_shipped',

            shipping_name=customer.full_name,
            shipping_phone=customer.phone,
            shipping_email=customer.email,
            shipping_address=customer.address,
            shipping_city=customer.city,
            shipping_state=customer.state,
            shipping_pincode=customer.pincode,
            shipping_landmark=customer.landmark,
        )

        # Create Order Item
        OrderItem_db.objects.create(
            order=order,
            product=product,
            vendor=vendor,

            product_name=product.name,
            product_sku=product.sku,
            product_image=product.cover_image.url if product.cover_image else '',

            unit_price=quotation.unit_price,
            quantity=quotation.quantity,
            discount_amount=0,
            tax_amount=0,
            line_total=quotation.total_amount,
        )

        # Update Quotation
        quotation.order = order
        quotation.status = 'complete'
        quotation.save(update_fields=['order', 'status', 'updated_at'])

    messages.success(request, "Quotation successfully converted to order.")

    return redirect(
        'vendor_order_detailss',
        order_id=order.order_id
    )


# ---------vendor banner ------
@vendor_login_required
def vendor_banner(request):

    vendor = request.vendor

    banners = Banner_db.objects.filter(
        vendor=vendor
    ).prefetch_related(
        'products',
        'services'
    ).order_by('-created_at')

    context = {
        'banners': banners[:5],

        'total_banners': banners.count(),

        'pending_banners': banners.filter(
            status='pending'
        ).count(),

        'approved_banners': banners.filter(
            status='approved'
        ).count(),

        'rejected_banners': banners.filter(
            status='rejected'
        ).count(),
    }

    return render(
        request,
        'vendor/vendor_banner.html',
        context
    )

@vendor_login_required
def vendor_banner_add(request):

    vendor = request.vendor

    products = Product.objects.filter(
        vendor=vendor
    ).order_by('-created_at')

    services = Service_db.objects.filter(
        vendor=vendor
    ).order_by('-created_at')
    today = timezone.localdate()
    error = None
    if request.method == 'POST':

        try:
            # 1. Get form values
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()

            offer_type = request.POST.get('offer_type')
            offer_amount = Decimal(request.POST.get('offer_amount') or '0')

            banner_type = request.POST.get('banner_type')
            priority = request.POST.get('priority') if banner_type == 'priority' else 'medium'

            order_id = request.POST.get('order_id') if banner_type == 'priority' else None

            start_date = parse_date(request.POST.get('start_date', ''))
            end_date = parse_date(request.POST.get('end_date', ''))

            selection_type = request.POST.get('selection_type')

            image = request.FILES.get('image')

            # 2. Basic validation
            if not title or not description:
                raise ValueError("Please enter banner title and description.")

            if offer_type not in ['percentage', 'flat']:
                raise ValueError("Please select a valid offer type.")

            if offer_amount <= 0:
                raise ValueError("Offer amount must be greater than zero.")

            if offer_type == 'percentage' and offer_amount > 100:
                raise ValueError("Percentage offer cannot exceed 100%.")

            if not start_date or not end_date:
                raise ValueError("Please select valid banner dates.")

            if end_date <= start_date:
                raise ValueError("End date must be after start date.")

            if banner_type not in ['normal', 'priority']:
                raise ValueError("Please select a valid banner type.")

            # 3. Image validation
            if not image:
                raise ValueError("Please upload a banner image.")

            if image.size > 5 * 1024 * 1024:
                raise ValueError("Banner image must not exceed 5 MB.")

            try:
                img = Image.open(image)
                img.verify()

                image.seek(0)
                img = Image.open(image)

                if img.format not in ['JPEG', 'PNG', 'WEBP']:
                    raise ValueError("Only JPG, PNG and WEBP images are allowed.")

                if img.size != (1950, 750):
                    raise ValueError("Banner image must be exactly 1950 × 750 pixels.")

                image.seek(0)

            except (OSError, SyntaxError):
                raise ValueError("Please upload a valid image.")

            # 4. Banner type validation
            if banner_type == 'priority':

                if not order_id or not order_id.isdigit() or int(order_id) < 1:
                    raise ValueError("Please enter a valid requested Order ID.")

                if priority not in ['high', 'medium', 'low']:
                    raise ValueError("Please select a priority level.")

            # 5. Product / Service selection
            selected_products = []
            selected_service = None

            if selection_type == 'products':

                product_ids = request.POST.getlist('products')

                if not product_ids:
                    raise ValueError("Please select at least one product.")

                selected_products = list(
                    products.filter(id__in=product_ids)
                )

                if len(selected_products) != len(set(product_ids)):
                    raise ValueError("Invalid product selection.")

            elif selection_type == 'services':

                service_id = request.POST.get('services')

                if not service_id:
                    raise ValueError("Please select one service.")

                selected_service = services.filter(
                    id=service_id
                ).first()

                if not selected_service:
                    raise ValueError("Invalid service selection.")

            else:
                raise ValueError("Please select Products or Services.")

            if end_date < today:
                messages.error(request, "Expiry date cannot be in the past.")
                return redirect('vendor_banner_add')
            # 6. Create banner
            banner = Banner_db(
                vendor=vendor,
                image=image,
                title=title,
                description=description,
                offer_type=offer_type,
                offer_amount=offer_amount,
                banner_type=banner_type,
                priority=priority,
                order_id=int(order_id) if order_id else None,
                start_date=start_date,
                end_date=end_date,
                status='pending',
                payment_status='pending' if banner_type == 'priority' else 'not_required',
            )

            # Model validation
            banner.full_clean()
            banner.save()

            # 7. Save selected products / service
            if selection_type == 'products':
                banner.products.set(selected_products)

            else:
                banner.services.add(selected_service)

            messages.success(
                request,
                "Banner request submitted successfully. Waiting for admin approval.",
                extra_tags="banner"
            )

            return redirect('vendor_banner_list')

        except (ValueError, InvalidOperation, ValidationError) as e:

            messages.error(request, str(e),extra_tags="banner")

    return render(request, 'vendor/vendor_banner_add.html', {
        'products': products,
        'services': services,
        'today': today,

    })


@vendor_login_required
def vendor_banner_list(request):

    vendor = request.vendor
    today = timezone.localdate()

    banners = Banner_db.objects.filter(
        vendor=vendor
    ).prefetch_related(
        'products',
        'services'
    )

    # SEARCH
    search = request.GET.get('search', '').strip()

    if search:
        banners = banners.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(products__name__icontains=search) |
            Q(services__name__icontains=search)
        ).distinct()

    # STATUS FILTER
    status = request.GET.get('status', '')

    if status == 'expired':
        banners = banners.filter(
            end_date__lt=today
        )

    elif status == 'pending':
        banners = banners.filter(
            status='pending',
            end_date__gte=today
        )

    elif status == 'approved':
        banners = banners.filter(
            status='approved',
            end_date__gte=today
        )

    elif status == 'rejected':
        banners = banners.filter(status='rejected')

    # BANNER TYPE FILTER
    banner_type = request.GET.get('banner_type', '')

    if banner_type in ['normal', 'priority']:
        banners = banners.filter(banner_type=banner_type)

    # PAYMENT STATUS FILTER
    payment_status = request.GET.get('payment_status', '')

    if payment_status in ['not_required', 'pending', 'paid', 'failed']:
        banners = banners.filter(payment_status=payment_status)

    # DATE RANGE FILTER
    from_date = request.GET.get('from_date', '')
    to_date = request.GET.get('to_date', '')

    parsed_from_date = parse_date(from_date) if from_date else None
    parsed_to_date = parse_date(to_date) if to_date else None

    if parsed_from_date:
        banners = banners.filter(start_date__gte=parsed_from_date)

    if parsed_to_date:
        banners = banners.filter(start_date__lte=parsed_to_date)

    # SORTING
    sort = request.GET.get('sort', 'newest')

    sort_options = {
        'newest': '-created_at',
        'oldest': 'created_at',
        'start_date': 'start_date',
        'end_date': 'end_date',
        'title': 'title',
    }

    banners = banners.order_by(
        sort_options.get(sort, '-created_at')
    )

    # TOTAL FILTERED COUNT
    total_count = banners.count()

    # PAGINATION
    paginator = Paginator(banners, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        'vendor/vendor_banner_list.html',
        {
            'banners': page_obj,
            'page_obj': page_obj,
            'total_count': total_count,
            'today': today,

            'search': search,
            'selected_status': status,
            'selected_banner_type': banner_type,
            'selected_payment_status': payment_status,
            'from_date': from_date,
            'to_date': to_date,
            'selected_sort': sort,
        }
    )

@vendor_login_required
def vendor_banner_detail(request, banner_id):

    vendor = request.vendor

    banner = get_object_or_404(
        Banner_db.objects.prefetch_related(
            'products',
            'services'
        ),
        id=banner_id,
        vendor=vendor
    )

    today = timezone.localdate()

    return render(
        request,
        'vendor/vendor_banner_detail.html',
        {
            'banner': banner,
            'today': today,
        }
    )

@vendor_login_required
@require_POST
def vendor_banner_delete(request, banner_id):

    vendor = request.vendor

    banner = get_object_or_404(
        Banner_db,
        id=banner_id,
        vendor=vendor
    )

    # Delete banner image from media folder
    if banner.image:
        banner.image.delete(save=False)

    banner.delete()

    messages.success(request, "Banner deleted successfully.",extra_tags="banner")

    return redirect('vendor_banner_list')


@vendor_login_required
def vendor_banner_resubmit(request, banner_id):

    vendor = request.vendor
    today = timezone.localdate()

    banner = get_object_or_404(
        Banner_db,
        id=banner_id,
        vendor=vendor
    )

    # Only expired banners can be resubmitted
    if banner.display_status != 'Expired':
        messages.error(request, "Only expired banners can be resubmitted.",extra_tags="banner")
        return redirect('vendor_banner_list')

    products = Product.objects.filter(
        vendor=vendor
    ).order_by('-created_at')

    services = Service_db.objects.filter(
        vendor=vendor
    ).order_by('-created_at')

    if request.method == 'POST':

        try:
            # 1. Get form values
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()

            offer_type = request.POST.get('offer_type')
            offer_amount = Decimal(request.POST.get('offer_amount') or '0')

            banner_type = request.POST.get('banner_type')
            priority = request.POST.get('priority') if banner_type == 'priority' else 'medium'

            order_id = request.POST.get('order_id') if banner_type == 'priority' else None

            start_date = parse_date(request.POST.get('start_date', ''))
            end_date = parse_date(request.POST.get('end_date', ''))

            selection_type = request.POST.get('selection_type')
            image = request.FILES.get('image')

            # 2. Basic validation
            if not title or not description:
                raise ValueError("Please enter banner title and description.")

            if offer_type not in ['percentage', 'flat']:
                raise ValueError("Please select a valid offer type.")

            if offer_amount <= 0:
                raise ValueError("Offer amount must be greater than zero.")

            if offer_type == 'percentage' and offer_amount > 100:
                raise ValueError("Percentage offer cannot exceed 100%.")

            if not start_date or not end_date:
                raise ValueError("Please select valid banner dates.")

            if end_date < today:
                raise ValueError("Expiry date cannot be in the past.")

            if end_date <= start_date:
                raise ValueError("End date must be after start date.")

            if banner_type not in ['normal', 'priority']:
                raise ValueError("Please select a valid banner type.")

            # 3. Image validation
            # New image is optional during resubmission
            if image:

                if image.size > 5 * 1024 * 1024:
                    raise ValueError("Banner image must not exceed 5 MB.")

                try:
                    img = Image.open(image)
                    img.verify()

                    image.seek(0)
                    img = Image.open(image)

                    if img.format not in ['JPEG', 'PNG', 'WEBP']:
                        raise ValueError("Only JPG, PNG and WEBP images are allowed.")

                    if img.size != (1950, 750):
                        raise ValueError("Banner image must be exactly 1950 × 750 pixels.")

                    image.seek(0)

                except (OSError, SyntaxError):
                    raise ValueError("Please upload a valid image.")

            # 4. Banner type validation
            if banner_type == 'priority':

                if not order_id or not order_id.isdigit() or int(order_id) < 1:
                    raise ValueError("Please enter a valid requested Order ID.")

                if priority not in ['high', 'medium', 'low']:
                    raise ValueError("Please select a priority level.")

            # 5. Product / Service selection
            selected_products = []
            selected_service = None

            if selection_type == 'products':

                product_ids = request.POST.getlist('products')

                if not product_ids:
                    raise ValueError("Please select at least one product.")

                selected_products = list(
                    products.filter(id__in=product_ids)
                )

                if len(selected_products) != len(set(product_ids)):
                    raise ValueError("Invalid product selection.")

            elif selection_type == 'services':

                service_id = request.POST.get('services')

                if not service_id:
                    raise ValueError("Please select one service.")

                selected_service = services.filter(
                    id=service_id
                ).first()

                if not selected_service:
                    raise ValueError("Invalid service selection.")

            else:
                raise ValueError("Please select Products or Services.")

            # 6. Update the same banner
            banner.title = title
            banner.description = description
            banner.offer_type = offer_type
            banner.offer_amount = offer_amount
            banner.banner_type = banner_type
            banner.priority = priority
            banner.order_id = int(order_id) if order_id else None
            banner.start_date = start_date
            banner.end_date = end_date

            if image:
                banner.image = image

            # Send again for admin approval
            banner.status = 'pending'

            # Reset priority payment for new approval cycle
            banner.payment_status = (
                'pending' if banner_type == 'priority'
                else 'not_required'
            )
            banner.admin_payment_amount = None

            banner.full_clean()
            banner.save()

            # 7. Update selected products / services
            if selection_type == 'products':
                banner.products.set(selected_products)
                banner.services.clear()

            else:
                banner.products.clear()
                banner.services.set([selected_service])

            messages.success(
                request,
                "Banner resubmitted successfully. Waiting for admin approval.",
                extra_tags="banner"
            )

            return redirect('vendor_banner_list')

        except (ValueError, InvalidOperation, ValidationError) as e:

            messages.error(request, str(e),extra_tags="banner")

    return render(request, 'vendor/vendor_banner_resubmit.html', {
        'banner': banner,
        'products': products,
        'services': services,
        'today': today,
    })


@vendor_login_required
def vendor_banner_edit(request, banner_id):

    vendor = request.vendor

    banner = get_object_or_404(
        Banner_db,
        id=banner_id,
        vendor=vendor
    )
    if banner.display_status == 'Expired':
        messages.error(
            request,
            "Expired banners can only be updated through Resubmit.",
            extra_tags="banner"
        )
        return redirect('vendor_banner_list')
    if request.method == 'POST':

        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')

        # BASIC VALIDATION
        if not title:
            messages.error(request, "Please enter banner title.",extra_tags="banner")

        elif not description:
            messages.error(request, "Please enter banner description.",extra_tags="banner")

        else:

            # IMAGE VALIDATION
            if image:

                if image.size > 5 * 1024 * 1024:
                    messages.error(request, "Image size must not exceed 5 MB.",extra_tags="banner")

                elif image.content_type not in [
                    'image/jpeg',
                    'image/png',
                    'image/webp'
                ]:
                    messages.error(
                        request,
                        "Only JPG, PNG and WEBP images are allowed.",
                        extra_tags="banner"
                    )

                else:
                    try:
                        img = Image.open(image)

                        if img.size != (1950, 750):
                            messages.error(
                                request,
                                "Image dimensions must be exactly 1950 × 750 pixels.",
                                extra_tags="banner"
                            )
                        else:
                            banner.image = image

                    except Exception:
                        messages.error(request, "Invalid image file.",
                                       extra_tags="banner")

                    finally:
                        image.seek(0)

            # SAVE ONLY IF THERE ARE NO VALIDATION ERRORS
            if not any(
                message.level == messages.ERROR
                for message in messages.get_messages(request)
            ):

                banner.title = title
                banner.description = description

                # Admin approval required again
                banner.status = 'pending'

                banner.save(update_fields=[
                    'title',
                    'description',
                    'image',
                    'status',
                    'updated_at'
                ])

                messages.success(
                    request,
                    "Banner content updated successfully. "
                    "Your banner is waiting for admin approval.",
                    extra_tags="banner"
                )

                return redirect('vendor_banner_list')

    return render(
        request,
        'vendor/vendor_banner_edit.html',
        {
            'banner': banner
        }
    )


# ----vendor wallet-------

@vendor_login_required
def vendor_wallet(request):
    vendor_id = request.session.get('vendor_id')

    if not vendor_id:
        return redirect('vendor_login')

    vendor = get_object_or_404(
        Vendor_db.objects.select_related('plan'),
        id=vendor_id
    )

    # EXISTING WALLET ONLY - NO NEW WALLET CREATION
    wallet = get_object_or_404(
        VendorWallet,
        vendor=vendor
    )

    zero = Decimal('0.00')

    commission_rate = (
        vendor.plan.commission_rate
        if vendor.plan else zero
    )

    # MONTH FILTER
    selected_month = request.GET.get(
        'month',
        timezone.localdate().strftime('%Y-%m')
    )

    try:
        month_date = datetime.strptime(
            selected_month, '%Y-%m'
        ).date()
    except (ValueError, TypeError):
        month_date = timezone.localdate()
        selected_month = month_date.strftime('%Y-%m')

    month_start = month_date.replace(day=1)

    if month_start.month == 12:
        next_month = month_start.replace(
            year=month_start.year + 1,
            month=1
        )
    else:
        next_month = month_start.replace(
            month=month_start.month + 1
        )

        # BANNER CHARGES - PAYMENT STATUS NOT REQUIRED
    all_banner_charges = Banner_db.objects.filter(
        vendor=vendor,
        status='approved',
        admin_payment_amount__gt=0
    )

    total_banner_charges = all_banner_charges.aggregate(
        total=Sum('admin_payment_amount')
    )['total'] or zero

    monthly_banner_charges = all_banner_charges.filter(
        created_at__date__gte=month_start,
        created_at__date__lt=next_month
    ).aggregate(
        total=Sum('admin_payment_amount')
    )['total'] or zero
    # PAID AND DELIVERED PRODUCT ORDERS
    all_orders = Order_db.objects.filter(
        vendor=vendor,
        order_type='vendor',
        payment_status='paid',
        order_status='delivered'
    ).select_related(
        'customer'
    ).order_by('-created_at')

    # PAID AND COMPLETED SERVICE BOOKINGS
    all_bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        booking_source='vendor',
        booking_status='completed',
        payment_status='paid',
        completed_at__isnull=False
    ).select_related(
        'customer', 'service'
    ).order_by('-completed_at')

    # MONTHLY FILTER - SAME AS ADMIN PAYOUT LOGIC
    monthly_orders = all_orders.filter(
        created_at__date__gte=month_start,
        created_at__date__lt=next_month
    )

    monthly_bookings = all_bookings.filter(
        completed_at__date__gte=month_start,
        completed_at__date__lt=next_month
    )

    # EARNINGS CALCULATION
    def calculate_earnings(orders, bookings):

        product_rows = []
        service_rows = []

        product_gross = zero
        product_commission = zero
        product_net = zero

        service_gross = zero
        service_commission = zero
        service_net = zero

        for order in orders:

            gross = order.total_amount or zero
            fee = order.admin_commission or zero
            net = order.vendor_amount or zero

            product_gross += gross
            product_commission += fee
            product_net += net

            product_rows.append({
                'order': order,
                'gross': gross,
                'platform_fee': fee,
                'net': net,
                'date': order.created_at,
            })

        for booking in bookings:

            gross = booking.total_amount or zero
            fee = booking.admin_commission or zero
            net = booking.vendor_amount or zero

            service_gross += gross
            service_commission += fee
            service_net += net

            service_rows.append({
                'booking': booking,
                'gross': gross,
                'platform_fee': fee,
                'net': net,
                'date': booking.completed_at,
            })

        return {
            'product_rows': product_rows,
            'service_rows': service_rows,
            'product_gross': product_gross,
            'product_commission': product_commission,
            'product_net': product_net,
            'service_gross': service_gross,
            'service_commission': service_commission,
            'service_net': service_net,
        }

    # ALL-TIME DATA
    all_data = calculate_earnings(
        all_orders,
        all_bookings
    )

    total_product_gross = all_data['product_gross']
    total_product_commission = all_data['product_commission']
    total_product_net = all_data['product_net']

    total_service_gross = all_data['service_gross']
    total_service_commission = all_data['service_commission']
    total_service_net = all_data['service_net']

    total_gross_income = (
        total_product_gross + total_service_gross
    )

    total_commission = (
        total_product_commission + total_service_commission
    )

    total_net_income = (
        total_product_net + total_service_net
    )

    total_payable_after_charges = (
        total_net_income - total_banner_charges
    )

    total_orders = len(all_data['product_rows'])
    total_bookings = len(all_data['service_rows'])

    total_transactions = total_orders + total_bookings

    # MONTHLY DATA
    monthly_data = calculate_earnings(
        monthly_orders,
        monthly_bookings
    )

    monthly_total_orders = len(
        monthly_data['product_rows']
    )

    monthly_total_bookings = len(
        monthly_data['service_rows']
    )

    monthly_total_transactions = (
        monthly_total_orders + monthly_total_bookings
    )

    monthly_gross_income = (
        monthly_data['product_gross']
        + monthly_data['service_gross']
    )

    monthly_total_commission = (
        monthly_data['product_commission']
        + monthly_data['service_commission']
    )

    monthly_total_net = (
        monthly_data['product_net']
        + monthly_data['service_net']
    )

    monthly_payable_after_charges = (
        monthly_total_net - monthly_banner_charges
    )
    # PAYOUT HISTORY
    payouts = wallet.payouts.select_related(
        'paid_by'
    ).order_by('-paid_at')
    # MONTHLY PAYOUT - FULL MONTH SETTLEMENT
    monthly_payouts = payouts.filter(
        settlement_year=month_date.year,
        settlement_month=month_date.month
    )

    # Old payout records without settlement month
    old_monthly_payouts = payouts.filter(
        settlement_year__isnull=True,
        settlement_month__isnull=True,
        paid_at__date__gte=month_start,
        paid_at__date__lt=next_month
    )

    monthly_total_withdrawn = (
        monthly_payouts.aggregate(
            total=Sum('amount')
        )['total'] or zero
    ) + (
        old_monthly_payouts.aggregate(
            total=Sum('amount')
        )['total'] or zero
    )

    monthly_available_balance = max(
        monthly_payable_after_charges - monthly_total_withdrawn,
        zero
    )

    # MONTH-WISE PAYOUT CARDS
    monthly = {}

    def get_month_card(year, month):

        key = (year, month)

        if key not in monthly:

            month_start_date = date(year, month, 1)

            if month == 12:
                next_month_date = date(year + 1, 1, 1)
            else:
                next_month_date = date(year, month + 1, 1)

            monthly[key] = {
                'year': year,
                'month': month,
                'month_key': f'{year}-{month:02d}',
                'month_label': month_start_date.strftime('%B %Y'),

                'total_sales': zero,
                'total_commission': zero,
                'total_net': zero,
                'banner_charges': zero,
                'total_paid': zero,
                'final_payable': zero,

                'total_transactions': 0,
                'payout_count': 0,

                'start_date': month_start_date,
                'end_date': next_month_date - timedelta(days=1),

                'status': 'NOT RELEASED',
            }

        return monthly[key]

    # PRODUCT ORDERS - CREATED DATE
    for order in all_orders:

        if not order.created_at:
            continue

        order_date = timezone.localtime(
            order.created_at
        ).date()

        card = get_month_card(
            order_date.year,
            order_date.month
        )

        card['total_sales'] += order.total_amount or zero
        card['total_commission'] += order.admin_commission or zero
        card['total_net'] += order.vendor_amount or zero
        card['total_transactions'] += 1

    # SERVICE BOOKINGS - COMPLETED DATE
    for booking in all_bookings:

        if not booking.completed_at:
            continue

        booking_date = timezone.localtime(
            booking.completed_at
        ).date()

        card = get_month_card(
            booking_date.year,
            booking_date.month
        )

        card['total_sales'] += booking.total_amount or zero
        card['total_commission'] += booking.admin_commission or zero
        card['total_net'] += booking.vendor_amount or zero
        card['total_transactions'] += 1

    # BANNER CHARGES - CREATED DATE
    for banner in all_banner_charges.filter(
        created_at__isnull=False
    ).values(
        'created_at',
        'admin_payment_amount'
    ):

        banner_date = timezone.localtime(
            banner['created_at']
        ).date()

        card = get_month_card(
            banner_date.year,
            banner_date.month
        )

        card['banner_charges'] += (
            banner['admin_payment_amount'] or zero
        )

    # PAYOUT HISTORY - PAID DATE
    for payout in payouts:

        if not payout.paid_at:
            continue

        paid_date = timezone.localtime(
            payout.paid_at
        ).date()

        card = get_month_card(
            paid_date.year,
            paid_date.month
        )

        card['total_paid'] += payout.amount or zero
        card['payout_count'] += 1

    # FINAL PAYABLE & STATUS
    for card in monthly.values():

        card['final_payable'] = (
            card['total_net']
            - card['banner_charges']
            - card['total_paid']
        )

        card['status'] = (
            'RELEASED'
            if card['payout_count'] > 0
            else 'NOT RELEASED'
        )

    # YEAR FILTER
    available_years = sorted(
        {year for year, month in monthly.keys()},
        reverse=True
    )

    current_year = timezone.localdate().year

    try:
        selected_year = int(
            request.GET.get('year', current_year)
        )

        if selected_year < 2000 or selected_year > 2100:
            raise ValueError

    except (ValueError, TypeError):
        selected_year = current_year

    # SELECTED YEAR MONTH CARDS
    payout_month_cards = [
        card
        for (year, month), card in sorted(
            monthly.items(),
            reverse=True
        )
        if year == selected_year
    ]

    # MONTHLY SECTION VISIBILITY
    show_monthly_details = 'month' in request.GET

    # PAYOUT TOTALS
    total_withdrawn = payouts.aggregate(
        total=Sum('amount')
    )['total'] or zero

    total_payout_count = payouts.count()

    # CONTEXT
    context = {
        'vendor': vendor,
        'wallet': wallet,
        'commission_rate': commission_rate,

        # ALL-TIME PRODUCT
        'total_product_gross': total_product_gross,
        'total_product_commission': total_product_commission,
        'total_product_net': total_product_net,
        'total_orders': total_orders,

        # ALL-TIME SERVICE
        'total_service_gross': total_service_gross,
        'total_service_commission': total_service_commission,
        'total_service_net': total_service_net,
        'total_bookings': total_bookings,

        # ALL-TIME OVERALL
        'total_gross_income': total_gross_income,
        'total_commission': total_commission,
        'total_net_income': total_net_income,
        'total_transactions': total_transactions,
        'total_withdrawn': total_withdrawn,

        # MONTHLY TRANSACTIONS
        'product_rows': monthly_data['product_rows'],
        'service_rows': monthly_data['service_rows'],

        # MONTHLY SUMMARY
        'monthly_total_orders': monthly_total_orders,
        'monthly_total_bookings': monthly_total_bookings,
        'monthly_total_transactions': monthly_total_transactions,
        'monthly_gross_income': monthly_gross_income,
        'monthly_total_commission': monthly_total_commission,
        'monthly_total_net': monthly_total_net,

        # MONTH FILTER & YEAR FILTER
        'selected_month': selected_month,
        'selected_year': selected_year,
        'available_years': available_years,

        # PAYOUTS
        'payouts': payouts,
        'total_payout_count': total_payout_count,
        'payout_month_cards': payout_month_cards,
        'show_monthly_details': show_monthly_details,

        # BANNER CHARGES
        'total_banner_charges': total_banner_charges,
        'total_payable_after_charges': total_payable_after_charges,
        'monthly_banner_charges': monthly_banner_charges,
        'monthly_payable_after_charges': monthly_payable_after_charges,
        'monthly_total_withdrawn': monthly_total_withdrawn,
        'monthly_available_balance': monthly_available_balance,
        'monthly_product_net': monthly_data['product_net'],
        'monthly_service_net': monthly_data['service_net'],
    }

    return render(
        request,
        'vendor/vendor_wallet.html',
        context
    )
