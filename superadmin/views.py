from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
import random
from django.utils.dateparse import parse_date
from PIL import Image
from app.models import *
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from app.models import INDIA_STATES
from django.contrib.auth import update_session_auth_hash
from django.utils import timezone
from datetime import datetime, timedelta,date
from django.db.models import Q, Sum, Count  
from django.db.models import Prefetch 
from django.db import transaction
from django.db.models import Sum, Q, Count
import re
from decimal import Decimal, InvalidOperation   
from django.db.models import Sum, Count, Q, F
from django.db.models import Q, Sum, Count, Avg, Value
from django.db.models.functions import Coalesce, TruncMonth
from django.shortcuts import render, redirect, get_object_or_404

from django.db.models import Sum, Count, Value, Q, F, Avg
from django.db.models.functions import TruncMonth, Coalesce
from django.utils import timezone
from datetime import date, timedelta, datetime
from decimal import Decimal
import json
from app.models import *
import json
from decimal import Decimal
from django.db.models.functions import Coalesce, TruncMonth
from django.shortcuts import redirect, render
from django.utils import timezone
from django.urls import reverse
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from django.core.paginator import Paginator

def generate_username(name):
    base = name.replace(" ", "").lower()
    count = User.objects.filter(username__startswith=base).count()
    if count:
        return f"{base}{count + 1}"
    return base


def generate_password(name):
    return "adm@" + name[:3].lower() + str(random.randint(100, 999))

# ------------------login-----------------------
def superadmin_login(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        return render(request, 'superadmin/superadmin_login.html', {
            'error': 'Invalid username or password'
        })
    return render(request, 'superadmin/superadmin_login.html')

# ------------logout-------------------

def superadmin_logout(request):
    logout(request)
    return redirect('superadmin_login')

# ----------------home page---------------------

# @login_required(login_url='superadmin_login')
# def superadmin_home(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     total_admins = User.objects.filter(is_staff=True, is_superuser=False).count()
#     active_admins = User.objects.filter(is_staff=True, is_superuser=False, is_active=True).count()
#     return render(request, 'superadmin/superadmin_home.html', {
#         'total_admins': total_admins,
#         'active_admins': active_admins,
#     })


"""
superadmin/views.py  –  superadmin_home (drop-in replacement)

Provides every context variable that superadmin_home.html needs:
  - Summary cards (sales, returns, purchases, etc.)
  - Revenue / profit widgets
  - Sales & Purchase chart data (12 months)
  - Top-selling products
  - Low-stock products
  - Recent sales
  - Sales statistics chart (monthly revenue + expenses)
  - Recent transactions (sale tab)
  - Top customers
  - Top categories
  - Order statistics
  - Overall information (vendors/suppliers, customers, orders)
"""


"""
superadmin/views.py - FIXED Dashboard View
With proper real data handling and debugging capabilities
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Value, Q, F, Avg
from django.db.models.functions import TruncMonth, Coalesce
from django.utils import timezone
from datetime import date, timedelta, datetime
from decimal import Decimal
import json
from app.models import *


# ═════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═════════════════════════════════════════════════════════════════════════════

def _money(qs, field='total_amount') -> Decimal:
    """
    Calculate sum of money field safely
    Returns Decimal('0.00') if no results
    """
    return qs.aggregate(t=Coalesce(Sum(field), Value(Decimal('0.00'))))['t']



def _pct_change(current: float, previous: float) -> float:
    """
    Calculate percentage change
    Handles division by zero safely
    """
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round((current - previous) / previous * 100, 1)


def _ensure_float(value) -> float:
    """
    Safely convert Decimal or any number to float
    """
    if value is None:
        return 0.0
    try:
        if isinstance(value, Decimal):
            return float(value)
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def _ensure_int(value) -> int:
    """
    Safely convert to int
    """
    if value is None:
        return 0
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0





# ═════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS (SAME AS BEFORE)
# ═════════════════════════════════════════════════════════════════════════════

def _money(qs, field='total_amount') -> Decimal:
    """Calculate sum of money field safely"""
    return qs.aggregate(t=Coalesce(Sum(field), Value(Decimal('0.00'))))['t']


def _pct_change(current: float, previous: float) -> float:
    """Calculate percentage change"""
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round((current - previous) / previous * 100, 1)


def _ensure_float(value) -> float:
    """Safely convert Decimal or any number to float"""
    if value is None:
        return 0.0
    try:
        if isinstance(value, Decimal):
            return float(value)
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def _ensure_int(value) -> int:
    """Safely convert to int"""
    if value is None:
        return 0
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0


# ═════════════════════════════════════════════════════════════════════════════
# MAIN UNIFIED DASHBOARD VIEW
# ═════════════════════════════════════════════════════════════════════════════

@login_required(login_url='superadmin_login')
def superadmin_home(request):
 
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')


    today = timezone.now().date()
    now = timezone.now()
    this_month = today.replace(day=1)
    last_month = (this_month - timedelta(days=1)).replace(day=1)
    last_month_end = this_month - timedelta(days=1)
    this_year = today.year

    is_superadmin = request.user.is_superuser
    

    if is_superadmin:

        all_orders = Order_db.objects.all()
        paid_orders = all_orders.filter(payment_status='paid')
        returns_qs = SalesReturn.objects.all()
    else:
       
        admin_products = Product.objects.filter(added_by_admin=True)
        all_orders = Order_db.objects.filter(
            Q(items__product__in=admin_products)
        ).distinct()
        paid_orders = all_orders.filter(payment_status='paid')
        returns_qs = SalesReturn.objects.filter(
            Q(items__product__in=admin_products)
        ).distinct()

    # ═════════════════════════════════════════════════════════════════════════
    # KEY METRICS
    # ═════════════════════════════════════════════════════════════════════════
    
    total_sales = _money(paid_orders)
    total_sales_return = _money(returns_qs, 'grand_total')
    
    prev_sales = _money(paid_orders.filter(
        created_at__date__gte=last_month,
        created_at__date__lte=last_month_end,
    ))
    curr_sales = _money(paid_orders.filter(created_at__date__gte=this_month))
    sales_growth = _pct_change(_ensure_float(curr_sales), _ensure_float(prev_sales))

    # Profit (assume 30% margin)
    profit = _ensure_float(total_sales) * 0.30
    prev_month_profit = _ensure_float(prev_sales) * 0.30
    profit_growth = _pct_change(profit, prev_month_profit) if prev_month_profit > 0 else 0.0

    # Invoice Due & Expenses
    invoice_due = _money(all_orders.filter(payment_status__in=['unpaid', 'partial', 'failed']))
    total_expenses = _ensure_float(total_sales_return) + (_ensure_float(total_sales) * 0.10)

    # ═════════════════════════════════════════════════════════════════════════
    # MONTHLY SALES CHART DATA - REAL DATA (12 MONTHS)
    # ═════════════════════════════════════════════════════════════════════════
    
    MONTH_LABELS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

    monthly_sales = [0.0] * 12

    # Fetch actual sales data from database
    for month_num in range(1, 13):
        month_start = date(this_year, month_num, 1)
        if month_num == 12:
            month_end = date(this_year, 12, 31)
        else:
            month_end = date(this_year, month_num + 1, 1) - timedelta(days=1)
        
        month_sales = paid_orders.filter(
            created_at__date__range=[month_start, month_end]
        ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        
        monthly_sales[month_num - 1] = _ensure_float(month_sales)

    chart_sales_json = json.dumps(monthly_sales)
    chart_labels_json = json.dumps(MONTH_LABELS)

    # ═════════════════════════════════════════════════════════════════════════
    # STATISTICS CHARTS (Revenue & Returns)
    # ═════════════════════════════════════════════════════════════════════════
    
    stat_revenue = [0.0] * 12
    stat_expenses = [0.0] * 12

    # Monthly revenue
    for month_num in range(1, 13):
        month_start = date(this_year, month_num, 1)
        if month_num == 12:
            month_end = date(this_year, 12, 31)
        else:
            month_end = date(this_year, month_num + 1, 1) - timedelta(days=1)
        
        month_revenue = paid_orders.filter(
            created_at__date__range=[month_start, month_end]
        ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        stat_revenue[month_num - 1] = _ensure_float(month_revenue)

    # Monthly returns
    for month_num in range(1, 13):
        month_start = date(this_year, month_num, 1)
        if month_num == 12:
            month_end = date(this_year, 12, 31)
        else:
            month_end = date(this_year, month_num + 1, 1) - timedelta(days=1)
        
        month_returns = returns_qs.filter(
            date__range=[month_start, month_end]
        ).aggregate(Sum('grand_total'))['grand_total__sum'] or 0
        stat_expenses[month_num - 1] = _ensure_float(month_returns)

    stat_revenue_json = json.dumps(stat_revenue)
    stat_expenses_json = json.dumps(stat_expenses)
    ytd_revenue = sum(stat_revenue)
    ytd_expenses = sum(stat_expenses)

    # ═════════════════════════════════════════════════════════════════════════
    # DASHBOARD COUNTS
    # ═════════════════════════════════════════════════════════════════════════
    
    if is_superadmin:
        total_customers = Customer_db.objects.filter(is_active=True).count()
        total_products_count = Product.objects.filter(status='active').count()
    else:
        # Regular admin: only customers who bought from them
        admin_products = Product.objects.filter(added_by_admin=True)
        total_customers = Customer_db.objects.filter(
            orders__items__product__in=admin_products
        ).distinct().count()
        total_products_count = admin_products.filter(status='active').count()
    
    total_orders = all_orders.count()

    # Customer overview
    if is_superadmin:
        first_time_customers = Customer_db.objects.filter(
            is_active=True,
            created_at__date__gte=this_month,
        ).count()
        
        returning_customers = Customer_db.objects.filter(
            is_active=True,
        ).annotate(
            order_count=Count('orders')
        ).filter(order_count__gt=1).count()
    else:
        admin_products = Product.objects.filter(added_by_admin=True)
        first_time_customers = Customer_db.objects.filter(
            is_active=True,
            created_at__date__gte=this_month,
            orders__items__product__in=admin_products
        ).distinct().count()
        
        returning_customers = Customer_db.objects.filter(
            is_active=True,
            orders__items__product__in=admin_products
        ).annotate(
            order_count=Count('orders', distinct=True)
        ).filter(order_count__gt=1).distinct().count()

    # ═════════════════════════════════════════════════════════════════════════
    # TOP PRODUCTS (Real Data)
    # ═════════════════════════════════════════════════════════════════════════
    
    if is_superadmin:
        top_products = (
            Product.objects
            .filter(status='active')
            .annotate(
                sold_qty=Coalesce(Sum('order_items__quantity',
                                      filter=Q(order_items__order__payment_status='paid')),
                                  Value(0)),
                sold_amount=Coalesce(Sum('order_items__line_total',
                                         filter=Q(order_items__order__payment_status='paid')),
                                     Value(Decimal('0.00'))),
            )
            .order_by('-sold_qty')
            .select_related('category')
            .prefetch_related('images')
        )[:5]
    else:
        top_products = (
            Product.objects
            .filter(status='active', added_by_admin=True)
            .annotate(
                sold_qty=Coalesce(Sum('order_items__quantity',
                                      filter=Q(order_items__order__payment_status='paid')),
                                  Value(0)),
                sold_amount=Coalesce(Sum('order_items__line_total',
                                         filter=Q(order_items__order__payment_status='paid')),
                                     Value(Decimal('0.00'))),
            )
            .order_by('-sold_qty')
            .select_related('category')
            .prefetch_related('images')
        )[:5]

    top_products_data = []
    for p in top_products:
        # Calculate growth for this month vs last month
        this_m_qty = OrderItem_db.objects.filter(
            product=p, 
            order__payment_status='paid',
            order__created_at__date__gte=this_month,
        ).aggregate(q=Coalesce(Sum('quantity'), Value(0)))['q']

        prev_m_qty = OrderItem_db.objects.filter(
            product=p, 
            order__payment_status='paid',
            order__created_at__date__gte=last_month,
            order__created_at__date__lt=this_month,
        ).aggregate(q=Coalesce(Sum('quantity'), Value(0)))['q']

        growth = _pct_change(_ensure_float(this_m_qty), _ensure_float(prev_m_qty))
        
        top_products_data.append({
            'product': p,
            'sold_qty': _ensure_int(p.sold_qty),
            'sold_amount': _ensure_float(p.sold_amount),
            'growth': growth,
            'up': growth >= 0,
        })

    # ═════════════════════════════════════════════════════════════════════════
    # LOW STOCK PRODUCTS
    # ═════════════════════════════════════════════════════════════════════════
    
    # FIXED: LOW STOCK PRODUCTS SECTION
# Location: superadmin_home() view, around line 490-510

# ═════════════════════════════════════════════════════════════════════
# LOW STOCK PRODUCTS (FIXED)
# ═════════════════════════════════════════════════════════════════════

    if is_superadmin:
    # Get top 5 low stock products
        low_stock_products = (
        Product.objects
        .filter(status__in=['active', 'out_of_stock'], stock__lte=25)
        .select_related('category')
        .prefetch_related('images')
        .order_by('stock')[:5]  # SLICE AT THE END
    )
    
    # Get alert product (separate queryset - filter before first() call)
        low_stock_alert = (
        Product.objects
        .filter(status='active', stock__gt=0, stock__lte=5)
        .order_by('stock')
        .first()
    )
    else:
    # Regular admin: only their products
        low_stock_products = (
            Product.objects
        .filter(status__in=['active', 'out_of_stock'], stock__lte=25, added_by_admin=True)
        .select_related('category')
        .prefetch_related('images')
        .order_by('stock')[:5]  # SLICE AT THE END
    )
    
    # Get alert product (separate queryset)
    low_stock_alert = (
        Product.objects
        .filter(status='active', stock__gt=0, stock__lte=5, added_by_admin=True)
        .order_by('stock')
        .first()
    )

    # ═════════════════════════════════════════════════════════════════════════
    # RECENT SALES
    # ═════════════════════════════════════════════════════════════════════════
    
    if is_superadmin:
        recent_sales = (
            Order_db.objects
            .select_related('customer')
            .prefetch_related('items__product__images')
            .order_by('-created_at')
        )[:5]
    else:
        admin_products = Product.objects.filter(added_by_admin=True)
        recent_sales = (
            Order_db.objects
            .filter(items__product__in=admin_products)
            .distinct()
            .select_related('customer')
            .prefetch_related('items__product__images')
            .order_by('-created_at')
        )[:5]

    def _order_badge(status):
        """Helper to get badge styling for order status"""
        return {
            'pending': ('bg-warning', 'Pending'),
            'confirmed': ('bg-info', 'Confirmed'),
            'processing': ('bg-purple', 'Processing'),
            'shipped': ('bg-primary', 'Shipped'),
            'delivered': ('badge-success', 'Completed'),
            'cancelled': ('badge-danger', 'Cancelled'),
            'returned': ('badge-danger', 'Returned'),
            'refunded': ('badge-danger', 'Refunded'),
        }.get(status, ('bg-secondary', status.title()))

    recent_sales_data = []
    for order in recent_sales:
        first_item = order.items.first()
        badge_class, badge_label = _order_badge(order.order_status)
        image_url = ''
        
        if first_item and first_item.product:
            img = first_item.product.images.first()
            if img:
                image_url = img.image.url
            elif first_item.product.cover_image:
                image_url = first_item.product.cover_image.url
        
        recent_sales_data.append({
            'order': order,
            'product_name': first_item.product_name if first_item else 'Order',
            'category': (first_item.product.category.name 
                        if first_item and first_item.product and first_item.product.category 
                        else '—'),
            'image_url': image_url,
            'badge_class': badge_class,
            'badge_label': badge_label,
            'date_display': 'Today' if order.created_at.date() == today else order.created_at.strftime('%d %b %Y'),
        })

    # ═════════════════════════════════════════════════════════════════════════
    # RECENT TRANSACTIONS
    # ═════════════════════════════════════════════════════════════════════════
    
    if is_superadmin:
        recent_transactions = (
            paid_orders
            .select_related('customer')
            .order_by('-created_at')
        )[:5]
    else:
        admin_products = Product.objects.filter(added_by_admin=True)
        recent_transactions = (
            paid_orders
            .filter(items__product__in=admin_products)
            .distinct()
            .select_related('customer')
            .order_by('-created_at')
        )[:5]

    # ═════════════════════════════════════════════════════════════════════════
    # TOP CUSTOMERS
    # ═════════════════════════════════════════════════════════════════════════
    
    if is_superadmin:
        top_customers = (
            Customer_db.objects
            .annotate(
                order_count=Count('orders', distinct=True),
                total_spent=Coalesce(
                    Sum('orders__total_amount', filter=Q(orders__payment_status='paid')),
                    Value(Decimal('0.00')),
                ),
            )
            .filter(order_count__gt=0)
            .order_by('-total_spent')
        )[:5]
    else:
        admin_products = Product.objects.filter(added_by_admin=True)
        top_customers = (
            Customer_db.objects
            .filter(orders__items__product__in=admin_products)
            .annotate(
                order_count=Count('orders', distinct=True, filter=Q(orders__items__product__in=admin_products)),
                total_spent=Coalesce(
                    Sum('orders__total_amount', filter=Q(orders__payment_status='paid', orders__items__product__in=admin_products)),
                    Value(Decimal('0.00')),
                ),
            )
            .filter(order_count__gt=0)
            .order_by('-total_spent')
            .distinct()
        )[:5]

    # ═════════════════════════════════════════════════════════════════════════
    # TOP CATEGORIES
    # ═════════════════════════════════════════════════════════════════════════
    
    if is_superadmin:
        top_categories = (
            Category_db.objects
            .filter(is_active=True)
            .annotate(
                sales_count=Coalesce(
                    Sum('products__order_items__quantity',
                        filter=Q(products__order_items__order__payment_status='paid')),
                    Value(0),
                ),
                product_count=Count('products', filter=Q(products__status='active')),
            )
            .order_by('-sales_count')
        )[:5]
        total_categories_count = Category_db.objects.filter(is_active=True).count()
    else:
        admin_products = Product.objects.filter(added_by_admin=True)
        top_categories = (
            Category_db.objects
            .filter(is_active=True, products__in=admin_products)
            .annotate(
                sales_count=Coalesce(
                    Sum('products__order_items__quantity',
                        filter=Q(products__order_items__order__payment_status='paid', products__in=admin_products)),
                    Value(0),
                ),
                product_count=Count('products', filter=Q(products__status='active', products__in=admin_products)),
            )
            .order_by('-sales_count')
        )[:5]
        total_categories_count = Category_db.objects.filter(
            is_active=True, products__in=admin_products
        ).distinct().count()

    # ═════════════════════════════════════════════════════════════════════════
    # ORDER STATISTICS (Last 30 days)
    # ═════════════════════════════════════════════════════════════════════════
    
    order_stats_labels, order_stats_data = [], []
    for i in range(29, -1, -1):
        day = today - timedelta(days=i)
        cnt = all_orders.filter(created_at__date=day).count()
        order_stats_labels.append(day.strftime('%d %b'))
        order_stats_data.append(cnt)

    order_stats_labels_json = json.dumps(order_stats_labels)
    order_stats_data_json = json.dumps(order_stats_data)

    # ═════════════════════════════════════════════════════════════════════════
    # ORDER STATUS BREAKDOWN
    # ═════════════════════════════════════════════════════════════════════════
    
    order_status_counts = {
        'pending': all_orders.filter(order_status='pending').count(),
        'processing': all_orders.filter(order_status='processing').count(),
        'shipped': all_orders.filter(order_status='shipped').count(),
        'delivered': all_orders.filter(order_status='delivered').count(),
        'cancelled': all_orders.filter(order_status='cancelled').count(),
    }

    # ═════════════════════════════════════════════════════════════════════════
    # BUILD CONTEXT
    # ═════════════════════════════════════════════════════════════════════════
    
    context = {
        # Key Metrics
        'total_sales': _ensure_float(total_sales),
        'total_sales_return': _ensure_float(total_sales_return),
        'sales_growth': sales_growth,
        'profit': round(profit, 2),
        'profit_growth': profit_growth,
        'invoice_due': _ensure_float(invoice_due),
        'total_expenses': round(total_expenses, 2),
        
        # Chart data
        'chart_sales_json': chart_sales_json,
        'chart_labels_json': chart_labels_json,
        'total_sales_k': f"{_ensure_int(sum(monthly_sales)) // 1000}K" if _ensure_int(sum(monthly_sales)) >= 1000 else str(_ensure_int(sum(monthly_sales))),
        
        # Counts
        'total_customers': total_customers,
        'total_orders': total_orders,
        'first_time_customers': first_time_customers,
        'returning_customers': returning_customers,
        
        # Products
        'top_products_data': top_products_data,
        'low_stock_products': low_stock_products,
        'low_stock_alert': low_stock_alert,
        'total_products_count': total_products_count,
        
        # Sales data
        'recent_sales_data': recent_sales_data,
        'stat_revenue_json': stat_revenue_json,
        'stat_expenses_json': stat_expenses_json,
        'ytd_revenue': round(ytd_revenue, 2),
        'ytd_expenses': round(ytd_expenses, 2),
        
        # Customers & Categories
        'recent_transactions': recent_transactions,
        'top_customers': top_customers,
        'top_categories': top_categories,
        'total_categories_count': total_categories_count,
        
        # Order statistics
        'order_stats_labels_json': order_stats_labels_json,
        'order_stats_data_json': order_stats_data_json,
        'order_status_counts': order_status_counts,
        
        # Metadata
        'today': today,
        'selected_year': this_year,
        'is_superadmin': is_superadmin,  # Pass to template if needed
    }
    
    return render(request, 'superadmin/superadmin_home.html', context)
# --------------------admins---------------------

@login_required(login_url='superadmin_login')
def admin_list(request):
    if not request.user.is_superuser:
        return redirect('home')
    if request.method == "POST":
        name     = request.POST.get("name", "").strip()
        email    = request.POST.get("email", "").strip()
        phone    = request.POST.get("phone", "").strip()
        if AdminUser_db.objects.filter(email=email).exists():
            messages.error(request, "An admin with this email already exists.")
            return redirect('admin_list')
        username = generate_username(name)
        password = generate_password(name)
        user = User.objects.create_user(username=username, email=email, password=password)
        user.is_staff = True
        user.save()
        AdminUser_db.objects.create(name=name, email=email, phone=phone, username=username, password=password)
        messages.success(request, "Admin added successfully!")
        return redirect('admin_list')
    admins = AdminUser_db.objects.all().order_by('-id')
    return render(request, 'superadmin/admin_list.html', {'admins': admins})



@login_required(login_url='superadmin_login')
def edit_admin(request, id):
    if not request.user.is_superuser:
        return redirect('home')
    admin = get_object_or_404(AdminUser_db, id=id)
    user  = get_object_or_404(User, username=admin.username)
    if request.method == "POST":
        name  = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        if AdminUser_db.objects.filter(email=email).exclude(id=id).exists():
            messages.error(request, "This email is already used by another admin.")
            return redirect('admin_list')
        admin.name  = name
        admin.email = email
        admin.phone = phone
        admin.save()
        user.email      = email
        user.first_name = name
        user.save()
        messages.success(request, "Admin updated successfully!")
        return redirect('admin_list')
    return redirect('admin_list')


@login_required(login_url='superadmin_login')
def delete_admin(request, id):
    if not request.user.is_superuser:
        return redirect('home')
    admin = get_object_or_404(AdminUser_db, id=id)
    User.objects.filter(username=admin.username).delete()
    admin.delete()
    messages.success(request, "Admin deleted successfully!")
    return redirect('admin_list')


# -------------categories---------------------


# @login_required(login_url='superadmin_login')
# def category_list(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     if request.method == "POST":
#         name   = request.POST.get('name', '').strip()
#         status = request.POST.get('status')
#         if Category_db.objects.filter(name__iexact=name).exists():
#             messages.error(request, "A category with this name already exists.")
#             return redirect('category_list')
#         Category_db.objects.create(name=name, is_active=True if status == "on" else False)
#         messages.success(request, "Category added successfully!")
#         return redirect('category_list')
#     categories = Category_db.objects.all().order_by('-id')
#     return render(request, 'superadmin/category.html', {'categories': categories})

@login_required(login_url='superadmin_login')
def category_list(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # Add Category
    if request.method == "POST":

        name = request.POST.get('name', '').strip()
        status = request.POST.get('status')
        image = request.FILES.get('image')

        if not name:
            messages.error(request, "Category name is required.")
            return redirect('category_list')

        if Category_db.objects.filter(name__iexact=name).exists():
            messages.error(request, "A category with this name already exists.")
            return redirect('category_list')

        Category_db.objects.create(
            name=name,
            image=image,
            is_active=True if status == "on" else False
        )

        messages.success(request, "Category added successfully!")
        return redirect('category_list')
    # Get all categories
    categories = Category_db.objects.all()

    # Search
    search = request.GET.get('search', '').strip()

    if search:
        categories = categories.filter(
            Q(name__icontains=search) |
            Q(slug__icontains=search)
        )

    # Status Filter
    status = request.GET.get('status', 'all')

    if status == 'active':
        categories = categories.filter(is_active=True)

    elif status == 'inactive':
        categories = categories.filter(is_active=False)

    # Sorting
    sort = request.GET.get('sort', 'recent')

    if sort == 'ascending':
        categories = categories.order_by('name')

    elif sort == 'descending':
        categories = categories.order_by('-name')

    elif sort == 'last_month':
        last_month = timezone.now() - timedelta(days=30)
        categories = categories.filter(
            created_at__gte=last_month
        ).order_by('-created_at')

    elif sort == 'last_7_days':
        last_7_days = timezone.now() - timedelta(days=7)
        categories = categories.filter(
            created_at__gte=last_7_days
        ).order_by('-created_at')

    else:
        categories = categories.order_by('-created_at')

    context = {
        'categories': categories,
        'search': search,
        'selected_status': status,
        'selected_sort': sort,
    }

    return render(request, 'superadmin/category.html', context)
@login_required(login_url='superadmin_login')
def edit_category(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    category = get_object_or_404(Category_db, id=id)

    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        image = request.FILES.get('image')

        if not name:
            messages.error(request, "Category name is required.")
            return redirect('category_list')

        if Category_db.objects.filter(name__iexact=name).exclude(id=id).exists():
            messages.error(request, "Another category with this name already exists.")
            return redirect('category_list')

        category.name = name

        if image:
            category.image = image

        category.is_active = True if request.POST.get('status') == "on" else False

        category.save()

        messages.success(request, "Category updated successfully!")
        return redirect('category_list')

    return redirect('category_list')

@login_required(login_url='superadmin_login')
def delete_category(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    category = get_object_or_404(Category_db, id=id)
    category.delete()
    messages.success(request, "Category has been deleted.")
    return redirect('category_list')


# ---------------vendor credentials-------------------

def generate_vendor_credentials():
    import uuid
    username = f"vd@{uuid.uuid4().hex[:6]}"
    while Vendor_db.objects.filter(username=username).exists():
        username = f"vd@{uuid.uuid4().hex[:6]}"
    password = "vendor@" + str(random.randint(100, 999))
    return username, password

# -----------------create vendor----------------------

@login_required(login_url='superadmin_login')
def create_vendor(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    plans               = Plan_db.objects.filter(status='active')
    business_categories = BusinessCategory.objects.filter(is_active=True).order_by('name') 
    if request.method == "POST":
        legal_name           = request.POST.get("legal_name", "").strip()
        display_name         = request.POST.get("display_name", "").strip()
        store_slug           = request.POST.get("store_slug", "").strip().lower().replace(" ", "-")
        business_category_id = request.POST.get("business_category_id") or None
        logo                 = request.FILES.get('logo', None)
        tagline              = request.POST.get('tagline', '').strip()
        address  = request.POST.get("address", "").strip()
        city     = request.POST.get("city", "").strip()
        state    = request.POST.get("state", "").strip()
        pincode  = request.POST.get("pincode", "").strip()
        contact_person = request.POST.get("contact_person", "").strip()
        email          = request.POST.get("email", "").strip()
        whatsapp       = request.POST.get("whatsapp", "").strip()
        phone          = request.POST.get("phone", "").strip()
        support_email  = request.POST.get("support_email", "").strip()
        vendor_address = request.POST.get("vendor_address", "").strip()
        vendor_city    = request.POST.get("vendor_city", "").strip()
        vendor_state   = request.POST.get("vendor_state", "").strip()
        vendor_pincode = request.POST.get("vendor_pincode", "").strip()
        gstin        = request.POST.get("gstin", "").strip().upper()
        pan          = request.POST.get("pan", "").strip().upper()
        bank_holder  = request.POST.get("bank_holder", "").strip()
        bank_account = request.POST.get("bank_account", "").strip()
        ifsc         = request.POST.get("ifsc", "").strip().upper()
        bank_name    = request.POST.get("bank_name", "").strip()
        bank_branch  = request.POST.get("bank_branch", "").strip()
        plan_id            = request.POST.get("plan_id") or None
        max_products       = request.POST.get("max_products", 10)
        shipping_scope     = request.POST.get("shipping_scope", "national")
        tos_agreed         = request.POST.get("tos_agreed") == "on"
        preferred_currency = request.POST.get("preferred_currency", "INR")
        cancelled_cheque   = request.FILES.get('cancelled_cheque', None)
        if Vendor_db.objects.filter(email=email).exists():
            messages.error(request, "A vendor with this email already exists.")
            return render(request, 'superadmin/create_vendor.html', {
                'vendor': None,
                'plans': plans,
                'business_categories': business_categories,
                'india_states': INDIA_STATES,
            }) 
        if store_slug and Vendor_db.objects.filter(store_slug=store_slug).exists():
            messages.error(request, "This store URL/slug is already taken.")
            return render(request, 'superadmin/create_vendor.html', {
                'plans': plans,
                'business_categories': business_categories,
                'india_states': INDIA_STATES,
            })
        if not tos_agreed:
            messages.error(request, "Vendor must agree to Terms of Service.")
            return render(request, 'superadmin/create_vendor.html', {
                'plans': plans,
                'business_categories': business_categories,
                'india_states': INDIA_STATES,
            })
        username, password = generate_vendor_credentials()
        plan              = Plan_db.objects.filter(id=plan_id).first() if plan_id else None
        business_category = BusinessCategory.objects.filter(id=business_category_id).first() if business_category_id else None
        vendor_type       = request.POST.get("vendor_type", "product")
        vendor = Vendor_db.objects.create(
            legal_name=legal_name,
            name=display_name,
            store_slug=store_slug,
            business_category=business_category,
            logo=logo,
            tagline=tagline,
            address=address,
            city=city,
            state=state,
            pincode=pincode,
            contact_person=contact_person,
            email=email,
            whatsapp=whatsapp,
            phone=phone,
            support_email=support_email,
            vendor_address=vendor_address,
            vendor_city=vendor_city,
            vendor_state=vendor_state,
            vendor_pincode=vendor_pincode,
            gstin=gstin,
            pan=pan,
            bank_holder=bank_holder,
            bank_account=bank_account,
            ifsc=ifsc,
            bank_name=bank_name,
            bank_branch=bank_branch,
            plan=plan,
            max_products=int(max_products),
            shipping_scope=shipping_scope,
            tos_agreed=tos_agreed,
            preferred_currency=preferred_currency,
            cancelled_cheque=cancelled_cheque,
            username=username,
            password=password,
            is_active=True,
            vendor_type=vendor_type,
        )
        if plan:
            PlanHistory_db.objects.create(
                vendor=vendor,
                plan=plan,
                plan_name=plan.name,
                plan_price=plan.price,
                status='active',
                changed_by=request.user,
            )
        messages.success(request, f"Vendor '{display_name}' registered successfully! Username: {username}")
        return redirect('vendor_list')
    return render(request, 'superadmin/create_vendor.html', {
        'vendor': None,
        'plans': plans,
        'business_categories': business_categories,
        'india_states': INDIA_STATES,
    })

 
@login_required(login_url='superadmin_login')
def vendor_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
 
    vendors             = Vendor_db.objects.select_related('business_category', 'plan').order_by('-id')
    plans               = Plan_db.objects.filter(status='active')
    business_categories = BusinessCategory.objects.filter(is_active=True).order_by('name')
 
    return render(request, 'superadmin/vendor.html', {
        'vendors': vendors,
        'plans': plans,
        'business_categories': business_categories,
        'india_states': INDIA_STATES,
    })


@login_required(login_url='superadmin_login')
def edit_vendor(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    vendor = get_object_or_404(Vendor_db, id=id)
    plans  = Plan_db.objects.filter(status='active')
    business_categories = BusinessCategory.objects.filter(is_active=True).order_by('name')

    if request.method == "POST":
        email      = request.POST.get("email", "").strip()
        store_slug = request.POST.get("store_slug", "").strip().lower().replace(" ", "-")
        if Vendor_db.objects.filter(email=email).exclude(id=id).exists():
            messages.error(request, "This email is already used by another vendor.")
            return redirect('vendor_list')
        if store_slug and Vendor_db.objects.filter(store_slug=store_slug).exclude(id=id).exists():
            messages.error(request, "This store slug is already taken by another vendor.")
            return redirect('vendor_list')
        plan_id  = request.POST.get("plan_id") or None
        new_plan = Plan_db.objects.filter(id=plan_id).first() if plan_id else None
        old_plan = vendor.plan
        if new_plan != old_plan:
            PlanHistory_db.objects.filter(vendor=vendor, status='active').update(
                status='inactive',
                ended_at=timezone.now(),
            )
            if new_plan:
                PlanHistory_db.objects.create(
                    vendor=vendor,
                    plan=new_plan,
                    plan_name=new_plan.name,
                    plan_price=new_plan.price,
                    status='active',
                    changed_by=request.user,
                )
        plan = new_plan if plan_id else vendor.plan
        business_category_id = request.POST.get("business_category_id") or None
        business_category = (
            BusinessCategory.objects.filter(id=business_category_id).first()
            if business_category_id else vendor.business_category
        )
        vendor.preferred_currency = request.POST.get("preferred_currency", "INR")
        if 'cancelled_cheque' in request.FILES:
            vendor.cancelled_cheque = request.FILES['cancelled_cheque']
        vendor.legal_name        = request.POST.get("legal_name",    vendor.legal_name).strip()
        vendor.name              = request.POST.get("display_name",  vendor.name).strip()
        vendor.store_slug        = store_slug or vendor.store_slug
        vendor.business_category = business_category
        vendor.tagline           = request.POST.get("tagline", vendor.tagline).strip()
        vendor.address  = request.POST.get("address",  vendor.address).strip()
        vendor.city     = request.POST.get("city",     vendor.city).strip()
        vendor.state    = request.POST.get("state",    vendor.state).strip()
        vendor.pincode  = request.POST.get("pincode",  vendor.pincode).strip()
        if 'logo' in request.FILES:
            vendor.logo = request.FILES['logo']
        vendor.contact_person = request.POST.get("contact_person", vendor.contact_person).strip()
        vendor.email          = email
        vendor.whatsapp       = request.POST.get("whatsapp",       vendor.whatsapp).strip()
        vendor.phone          = request.POST.get("phone",          vendor.phone).strip()
        vendor.support_email  = request.POST.get("support_email",  vendor.support_email).strip()
        vendor.vendor_address = request.POST.get("vendor_address", vendor.vendor_address).strip()
        vendor.vendor_city    = request.POST.get("vendor_city",    vendor.vendor_city).strip()
        vendor.vendor_state   = request.POST.get("vendor_state",   vendor.vendor_state).strip()
        vendor.vendor_pincode = request.POST.get("vendor_pincode", vendor.vendor_pincode).strip()
        vendor.gstin        = request.POST.get("gstin",        vendor.gstin).strip().upper()
        vendor.pan          = request.POST.get("pan",          vendor.pan).strip().upper()
        vendor.bank_holder  = request.POST.get("bank_holder",  vendor.bank_holder).strip()
        vendor.bank_account = request.POST.get("bank_account", vendor.bank_account).strip()
        vendor.ifsc         = request.POST.get("ifsc",         vendor.ifsc).strip().upper()
        vendor.bank_name    = request.POST.get("bank_name",    vendor.bank_name).strip()
        vendor.bank_branch  = request.POST.get("bank_branch",  vendor.bank_branch).strip()
        vendor.plan           = plan 
        vendor.max_products   = request.POST.get("max_products", vendor.max_products)
        vendor.shipping_scope = request.POST.get("shipping_scope", vendor.shipping_scope)
        vendor.is_active      = request.POST.get("status") == "on"
        vendor.tos_agreed     = request.POST.get("tos_agreed") == "on"
        vendor.vendor_type    = request.POST.get("vendor_type", vendor.vendor_type)  
        vendor.save()
        messages.success(request, "Vendor updated successfully!")
        return redirect('vendor_list')
    return render(request, 'superadmin/create_vendor.html', {
        'vendor': vendor,
        'plans': plans,
        'business_categories': business_categories,
        'india_states': INDIA_STATES,
    })


@login_required(login_url='superadmin_login')
def delete_vendor(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    vendor = get_object_or_404(Vendor_db, id=id)
    vendor.delete()
    messages.success(request, "Vendor deleted successfully!")
    return redirect('vendor_list')


# ------------------plans---------------------

@login_required(login_url='superadmin_login')
def plans_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    status_filter = request.GET.get('status')
    plans = Plan_db.objects.all()
    if status_filter in ['active', 'inactive', 'draft']:
        plans = plans.filter(status=status_filter)
    for plan in plans:
        plan.features_list = [f.strip() for f in plan.features.split(',') if f.strip()] if plan.features else []
    return render(request, 'superadmin/plans.html', {'plans': plans})


@login_required(login_url='superadmin_login')
@require_POST
def add_plan(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    try:
        Plan_db.objects.create(
            name=request.POST.get('name', '').strip(),
            description=request.POST.get('description', '').strip(),
            price=Decimal(request.POST.get('price') or 0),
            duration_days=int(request.POST.get('duration_days') or 30),
            commission_rate=Decimal(request.POST.get('commission_rate') or 0),
            product_limit=int(request.POST.get('product_limit') or 0),
            free_trial_days=int(request.POST.get('free_trial_days') or 0),
            branding=request.POST.get('branding') or 'standard',
            logo_upload=bool(request.POST.get('logo_upload')),
            support=request.POST.get('support') or 'email',
            status=request.POST.get('status') or 'active',
            is_featured=bool(request.POST.get('is_featured')),
            features=request.POST.get('features', '').strip(),
        )
        messages.success(request, 'Plan created successfully.')
    except Exception as e:
        messages.error(request, 'Error creating plan: {}'.format(e))
    return redirect('plans_list')


@login_required(login_url='superadmin_login')
@require_POST
def edit_plan(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    plan = get_object_or_404(Plan_db, pk=pk)
    try:
        plan.name            = request.POST.get('name', '').strip()
        plan.description     = request.POST.get('description', '').strip()
        plan.price           = Decimal(request.POST.get('price') or 0)
        plan.duration_days   = int(request.POST.get('duration_days') or 30)
        plan.commission_rate = Decimal(request.POST.get('commission_rate') or 0)
        plan.product_limit   = int(request.POST.get('product_limit') or 0)
        plan.free_trial_days = int(request.POST.get('free_trial_days') or 0)
        plan.branding        = request.POST.get('branding') or 'standard'
        plan.logo_upload     = bool(request.POST.get('logo_upload'))
        plan.support         = request.POST.get('support') or 'email'
        plan.status          = request.POST.get('status') or 'active'
        plan.is_featured     = bool(request.POST.get('is_featured'))
        plan.features        = request.POST.get('features', '').strip()
        plan.save()
        messages.success(request, 'Plan updated successfully.')
    except Exception as e:
        messages.error(request, 'Error updating plan: {}'.format(e))
    return redirect('plans_list')


@login_required(login_url='superadmin_login')
@require_POST
def delete_plan(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    plan = get_object_or_404(Plan_db, pk=pk)
    try:
        plan.delete()
        messages.success(request, 'Plan deleted successfully.')
    except Exception as e:
        messages.error(request, 'Error deleting plan: {}'.format(e))
    return redirect('plans_list')


@login_required(login_url='superadmin_login')
def get_plan_data(request, pk):
    plan = get_object_or_404(Plan_db, pk=pk)
    return JsonResponse({
        'id':              plan.id,
        'name':            plan.name,
        'description':     plan.description or '',
        'price':           str(plan.price),
        'duration_days':   plan.duration_days,
        'commission_rate': str(plan.commission_rate),
        'product_limit':   plan.product_limit,
        'free_trial_days': plan.free_trial_days,
        'branding':        plan.branding,
        'logo_upload':     plan.logo_upload,
        'support':         plan.support,
        'status':          plan.status,
        'is_featured':     plan.is_featured,
        'features':        plan.features or '',
    })


@login_required(login_url='superadmin_login')
def plan_detail(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    plan = get_object_or_404(Plan_db, pk=pk)
    plan.features_list = [f.strip() for f in plan.features.split(',') if f.strip()] if plan.features else []
    vendors = Vendor_db.objects.filter(plan=plan)
    active_vendor_count = vendors.filter(is_active=True).count()
    return render(request, 'superadmin/plan_detail.html', {
        'plan': plan,
        'vendors': vendors,
        'active_vendor_count': active_vendor_count,
    })

# ------------------settings--------------------

@login_required
def settings(request):
    return render(request, 'superadmin/settings.html')

@login_required
@require_POST
def change_password(request):
    current_password = request.POST.get('current_password')
    new_password     = request.POST.get('new_password')
    confirm_password = request.POST.get('confirm_password')
    user = request.user
    if not user.check_password(current_password):
        messages.error(request, 'Current password is incorrect.')
        return redirect('settings')
    if new_password != confirm_password:
        messages.error(request, 'New passwords do not match.')
        return redirect('settings')
    if len(new_password) < 8:
        messages.error(request, 'Password must be at least 8 characters.')
        return redirect('settings')
    user.set_password(new_password)
    user.save()
    update_session_auth_hash(request, user)
    messages.success(request, 'Password changed successfully.')
    return redirect('settings')

 
@login_required
@require_POST
def delete_account(request):
    user = request.user
    try:
        user.delete()
        messages.success(request, 'Account deleted successfully.')
        return redirect('login')
    except Exception as e:
        messages.error(request, 'Error deleting account: {}'.format(e))
        return redirect('settings')

# ----------------------invoice ------------------------------

@login_required(login_url='superadmin_login')
def invoices_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    return render(request, 'superadmin/sp_invoices.html')

# ----------------------sales return------------------------------

# @login_required(login_url='superadmin_login')
# def sales_return_list(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     return render(request, 'superadmin/sales_return.html')

# ----------------------stores------------------------------

@login_required(login_url='superadmin_login')
def stores_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    return render(request, 'superadmin/stores.html')


@login_required(login_url='superadmin_login')
def account_statements(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    bank_accounts = BankAccount_db.objects.filter(
        status='active'
    ).order_by('account_holder_name')

    context = {
        'bank_accounts': bank_accounts,
    }

    return render(
        request,
        'superadmin/account_statements.html',
        context
    )


@login_required(login_url='superadmin_login')
def best_seller(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    return render(request, 'superadmin/best_seller.html')


@login_required(login_url='superadmin_login')
def expense_report(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    return render(request, 'superadmin/expense_report.html')

@login_required(login_url='superadmin_login')
def income_report(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    return render(request, 'superadmin/income_report.html')

@login_required(login_url='superadmin_login')
def profit_and_loss(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    return render(request, 'superadmin/profit_and_loss.html')


@login_required(login_url='superadmin_login')
def vendor_detail(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    vendor              = get_object_or_404(Vendor_db, id=id)
    plans               = Plan_db.objects.filter(status='active')
    business_categories = BusinessCategory.objects.filter(is_active=True).order_by('name')
    orders = Order_db.objects.filter(
        Q(vendor=vendor) | Q(items__vendor=vendor)
    ).distinct().select_related('customer').prefetch_related('items').order_by('-created_at')
    total_revenue    = orders.filter(payment_status='paid').aggregate(                       s=Sum('total_amount'))['s'] or 0
    pending_orders   = orders.filter(order_status='pending').count()
    completed_orders = orders.filter(order_status='delivered').count()
    return render(request, 'superadmin/vendor_view.html', {
        'vendor':            vendor,
        'plans':             plans,
        'business_categories': business_categories,
        'india_states':      INDIA_STATES,
        'orders':            orders,
        'total_revenue':     total_revenue,
        'pending_orders':    pending_orders,
        'completed_orders':  completed_orders,
    })

# --------------------business category---------------------

@login_required(login_url='superadmin_login')
def business_category_list(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # Add Business Category
    if request.method == "POST":

        name = request.POST.get('name', '').strip()

        if not name:
            messages.error(request, "Business category name is required.")
            return redirect('business_category_list')

        if BusinessCategory.objects.filter(name__iexact=name).exists():
            messages.error(request, "A business category with this name already exists.")
            return redirect('business_category_list')

        BusinessCategory.objects.create(
            name=name,
            description=request.POST.get('description', '').strip(),
            icon=request.FILES.get('icon', None),
            order=request.POST.get('order', 0),
            is_active=True if request.POST.get('status') == 'on' else False,
        )

        messages.success(request, "Business category added successfully!")
        return redirect('business_category_list')

    # Get all business categories
    categories = BusinessCategory.objects.all()

    # Search
    search = request.GET.get('search', '').strip()

    if search:
        categories = categories.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )

    # Status Filter
    status = request.GET.get('status', 'all')

    if status == 'active':
        categories = categories.filter(is_active=True)

    elif status == 'inactive':
        categories = categories.filter(is_active=False)

    # Sorting
    sort = request.GET.get('sort', 'recent')

    if sort == 'ascending':
        categories = categories.order_by('name')

    elif sort == 'descending':
        categories = categories.order_by('-name')

    elif sort == 'last_month':
        last_month = timezone.now() - timedelta(days=30)
        categories = categories.filter(
            created_at__gte=last_month
        ).order_by('-created_at')

    elif sort == 'last_7_days':
        last_7_days = timezone.now() - timedelta(days=7)
        categories = categories.filter(
            created_at__gte=last_7_days
        ).order_by('-created_at')

    else:
        categories = categories.order_by('-created_at')

    context = {
        'categories': categories,
        'search': search,
        'selected_status': status,
        'selected_sort': sort,
    }

    return render(
        request,
        'superadmin/business_category.html',
        context
    )
# def business_category_list(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     if request.method == "POST":
#         name = request.POST.get('name', '').strip()
#         if BusinessCategory.objects.filter(name__iexact=name).exists():
#             messages.error(request, "A business category with this name already exists.")
#             return redirect('business_category_list')
#         BusinessCategory.objects.create(
#             name=name,
#             description=request.POST.get('description', '').strip(),
#             icon=request.FILES.get('icon', None),
#             order=request.POST.get('order', 0),
#             is_active=True if request.POST.get('status') == 'on' else False,
#         )
#         messages.success(request, "Business category added successfully!")
#         return redirect('business_category_list')
#     categories = BusinessCategory.objects.all().order_by('order', 'name')
#     return render(request, 'superadmin/business_category.html', {'categories': categories})



@login_required(login_url='superadmin_login')
def edit_business_category(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    cat = get_object_or_404(BusinessCategory, id=id)
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        if BusinessCategory.objects.filter(name__iexact=name).exclude(id=id).exists():
            messages.error(request, "Another business category with this name already exists.")
            return redirect('business_category_list')
        cat.name        = name
        cat.description = request.POST.get('description', '').strip()
        cat.order       = request.POST.get('order', 0)
        cat.is_active   = True if request.POST.get('status') == 'on' else False
        if 'icon' in request.FILES:
            cat.icon = request.FILES['icon']
        cat.save()
        messages.success(request, "Business category updated successfully!")
    return redirect('business_category_list')


@login_required(login_url='superadmin_login')
def delete_business_category(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    cat = get_object_or_404(BusinessCategory, id=id)
    cat.delete()
    messages.success(request, "Business category deleted successfully!")
    return redirect('business_category_list')



@login_required(login_url='superadmin_login')
@require_POST
def change_vendor_plan(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    vendor   = get_object_or_404(Vendor_db, id=id)
    plan_id  = request.POST.get("plan_id") or None
    new_plan = Plan_db.objects.filter(id=plan_id).first() if plan_id else None
    old_plan = vendor.plan
    if new_plan != old_plan:
        PlanHistory_db.objects.filter(vendor=vendor, status='active').update(
            status='inactive',
            ended_at=timezone.now(),
        )
        if new_plan:
            PlanHistory_db.objects.create(
                vendor=vendor,
                plan=new_plan,
                plan_name=new_plan.name,
                plan_price=new_plan.price,
                status='active',
                changed_by=request.user,
            )
        vendor.plan         = new_plan
        vendor.max_products = new_plan.product_limit if new_plan else vendor.max_products
        vendor.save()
        messages.success(request, f"Plan changed to '{new_plan.name}'." if new_plan else "Plan removed.")
    else:
        messages.info(request, "No change — same plan was selected.")
    return redirect('vendor_detail', id=id)



def _save_variants(request, product):
    ProductVariantValue_db.objects.filter(product_id=product).delete() 
    variant_ids = request.POST.getlist('variant_id[]')
    variant_names = request.POST.getlist('variant_name[]')
    variant_values = request.POST.getlist('variant_value[]')   
    for vid, name, value in zip(variant_ids, variant_names, variant_values):
        vid = vid.strip()
        name = name.strip()
        value = value.strip()    
        if not vid or not name or not value:
            continue     
        try:
            variant_type = ProductVariant_db.objects.get(id=vid)
            ProductVariantValue_db.objects.create(
                product_id=product,
                variant=variant_type,
                name=name,
                value=value,
            )
        except ProductVariant_db.DoesNotExist:
            continue
 


def _save_discounts(request, product):
    product.standalone_discounts.all().delete()
    titles   = request.POST.getlist('discount_title[]')
    prices   = request.POST.getlist('discount_price[]')
    ends     = request.POST.getlist('discount_end[]')
    actives  = request.POST.getlist('discount_active[]')  
    for i, (title, price, end) in enumerate(zip(titles, prices, ends)):
        title = title.strip()
        price = price.strip()
        if title or price:
            from decimal import Decimal, InvalidOperation
            try:
                disc_price = Decimal(price) if price else Decimal('0')
            except InvalidOperation:
                continue
            end_date = end if end else None
            Discount.objects.create(
                products=product,
                title=title,
                price=disc_price,
                end_date=end_date,
                is_active=True,
            )

# ------------------admin products------------------------   

@login_required(login_url='superadmin_login')
def admin_products_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    products = Product.objects.filter(
        added_by_admin=True
    ).select_related('category', 'subcategory', 'unit').order_by('-created_at')
    categories = Category_db.objects.filter(is_active=True)
    search          = request.GET.get('search', '').strip()
    category_id     = request.GET.get('category', '').strip()
    selected_status = request.GET.get('status', '').strip()
    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(brand__icontains=search) |
            Q(sku__icontains=search) |
            Q(product_id__icontains=search)
        )
    if category_id:
        products = products.filter(category_id=category_id)
    if selected_status:
        products = products.filter(status=selected_status)
    base = Product.objects.filter(added_by_admin=True)
    total_count       = base.count()
    active_count      = base.filter(status='active').count()
    out_of_stock_count = base.filter(status='out_of_stock').count()
    inactive_count    = base.filter(status='inactive').count()
    return render(request, 'superadmin/admin_products.html', {
        'products':          products,
        'categories':        categories,
        'search':            search,
        'selected_category': category_id,
        'selected_status':   selected_status,
        'total_count':        total_count,
        'active_count':       active_count,
        'out_of_stock_count': out_of_stock_count,
        'inactive_count':     inactive_count,
    })
 
# -------------------vendor  products----------------

@login_required(login_url='superadmin_login')
def vendor_products_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    products = Product.objects.filter(
        added_by_admin=False
    ).select_related('category', 'subcategory', 'vendor', 'unit').order_by('-created_at')
    categories = Category_db.objects.filter(is_active=True)
    vendors    = Vendor_db.objects.filter(is_active=True).order_by('name')
    search          = request.GET.get('search', '').strip()
    category_id     = request.GET.get('category', '').strip()
    selected_vendor = request.GET.get('vendor', '').strip()
    selected_status = request.GET.get('status', '').strip()
    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(brand__icontains=search) |
            Q(sku__icontains=search) |
            Q(product_id__icontains=search) |
            Q(vendor__name__icontains=search)
        )
    if category_id:
        products = products.filter(category_id=category_id)
    if selected_vendor:
        products = products.filter(vendor_id=selected_vendor)
    if selected_status:
        products = products.filter(status=selected_status)
    base = Product.objects.filter(added_by_admin=False)
    total_count        = base.count()
    active_count       = base.filter(status='active').count()
    out_of_stock_count = base.filter(status='out_of_stock').count()
    inactive_count     = base.filter(status='inactive').count()
    return render(request, 'superadmin/vendor_products.html', {
        'products':          products,
        'categories':        categories,
        'vendors':           vendors,
        'search':            search,
        'selected_category': category_id,
        'selected_vendor':   selected_vendor,
        'selected_status':   selected_status,
        'total_count':        total_count,
        'active_count':       active_count,
        'out_of_stock_count': out_of_stock_count,
        'inactive_count':     inactive_count,
    })
 


@login_required(login_url='superadmin_login')
def add_product_page(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    if request.method == 'POST':
        name           = request.POST.get('name', '').strip()
        slug           = request.POST.get('slug', '').strip()
        vendor_id      = request.POST.get('vendor_id') or None
        category_id    = request.POST.get('category_id') or None
        subcategory_id = request.POST.get('subcategory_id') or None   
        unit_id        = request.POST.get('unit_id') or None           
        seller_type    = request.POST.get('seller_type', 'admin')
        price          = request.POST.get('price', 0)
        compare_price  = request.POST.get('compare_price') or None
        stock          = int(request.POST.get('stock', 0))
        selling_type = request.POST.get('selling_type', 'b2c').lower()
        if selling_type not in ['b2c', 'b2b']:
            selling_type = 'b2c'
        try:
            min_order_quantity = int(request.POST.get('min_order_quantity') or 1)
        except (ValueError, TypeError):
            messages.error(request, 'Enter a valid minimum order quantity.')
            return redirect('add_product_page')
        if selling_type == 'b2b':
            if min_order_quantity < 1:
                messages.error(request, 'Minimum order quantity must be at least 1.')
                return redirect('add_product_page')
            if min_order_quantity > stock:
                messages.error(request, 'Minimum order quantity cannot exceed stock quantity.')
                return redirect('add_product_page')
        else:
            min_order_quantity = 1
        sku            = request.POST.get('sku', '').strip()
        brand          = request.POST.get('brand', '').strip()
        short_desc     = request.POST.get('short_description', '').strip()
        description    = request.POST.get('description', '').strip()
        tags           = request.POST.get('tags', '').strip()
        product_type   = request.POST.get('product_type', '').strip()
        status_val     = request.POST.get('status_action') or request.POST.get('status', 'active')
        cover_image    = request.FILES.get('cover_image', None)
        if not name:
            messages.error(request, 'Product name is required.')
            return redirect('add_product_page')
        is_admin    = (seller_type == 'admin')
        vendor      = Vendor_db.objects.filter(id=vendor_id).first() if vendor_id and not is_admin else None
        category    = Category_db.objects.filter(id=category_id).first() if category_id else None
        subcategory = SubCategory_db.objects.filter(id=subcategory_id).first() if subcategory_id else None  # NEW
        unit        = Unit_db.objects.filter(id=unit_id).first() if unit_id else None                        # NEW
        product = Product.objects.create(
            name=name,
            slug=slug or '',
            brand=brand,
            short_description=short_desc,
            description=description,
            category=category,
            subcategory=subcategory,   
            vendor=vendor,
            price=price,
            compare_price=compare_price,
           stock=stock,
           selling_type=selling_type,
           min_order_quantity=min_order_quantity,
           sku=sku,
            unit=unit,                   
            cover_image=cover_image,
            tags=tags,
            product_type=product_type,
            status=status_val if status_val in ['active','inactive','out_of_stock'] else 'active',
            added_by_admin=is_admin,
        )
        for img_file in request.FILES.getlist('product_images'):
            ProductImage.objects.create(product=product, image=img_file)
        _save_variants(request, product)
        _save_discounts(request, product)
        messages.success(request, f"Product '{name}' created successfully! ID: {product.product_id}")
        return redirect('admin_products_list')
    categories = Category_db.objects.filter(is_active=True).prefetch_related(
    Prefetch('subcategories', queryset=SubCategory_db.objects.filter(is_active=True).order_by('name')))
    vendors    = Vendor_db.objects.filter(is_active=True).order_by('name')
    units      = Unit_db.objects.filter(is_active=True).order_by('name')  
    available_variants = ProductVariant_db.objects.all().order_by('name')  
    return render(request, 'superadmin/create_product.html', {
        'categories': categories,
        'vendors':    vendors,
        'units':      units,    
        'available_variants': available_variants,
        'product':    None,
        'is_admin_product': True,
    })


@login_required(login_url='superadmin_login')
def edit_product_page(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    product    = get_object_or_404(Product, pk=pk)
    categories = Category_db.objects.filter(is_active=True).prefetch_related(
    Prefetch('subcategories', queryset=SubCategory_db.objects.filter(is_active=True).order_by('name')))
    vendors    = Vendor_db.objects.filter(is_active=True).order_by('name')
    units      = Unit_db.objects.filter(is_active=True).order_by('name')
    if request.method == 'POST':
        seller_type    = request.POST.get('seller_type', 'admin')
        # vendor_id      = request.POST.get('vendor_id') or None
        is_admin       = (seller_type == 'admin')
        # vendor         = Vendor_db.objects.filter(id=vendor_id).first() if vendor_id and not is_admin else None
        category_id    = request.POST.get('category_id') or None
        subcategory_id = request.POST.get('subcategory_id') or None
        category       = Category_db.objects.filter(id=category_id).first() if category_id else product.category
        subcategory    = SubCategory_db.objects.filter(id=subcategory_id).first() if subcategory_id else None
        unit_id = request.POST.get('unit_id') or None
        unit    = Unit_db.objects.filter(id=unit_id).first() if unit_id else None
        compare_price = request.POST.get('compare_price') or None
        selling_type = request.POST.get('selling_type', 'b2c').lower()

        if selling_type not in ['b2c', 'b2b']:
            selling_type = 'b2c'

        try:
            new_stock = int(request.POST.get('stock', product.stock))
            min_order_quantity = int(request.POST.get('min_order_quantity') or 1)
        except (ValueError, TypeError):
            messages.error(request, 'Enter valid stock and minimum order quantities.')
            return redirect('edit_product_page', pk=pk)

        if selling_type == 'b2b':
            if min_order_quantity < 1:
                messages.error(request, 'Minimum order quantity must be at least 1.')
                return redirect('edit_product_page', pk=pk)

            if min_order_quantity > new_stock:
                messages.error(request, 'Minimum order quantity cannot exceed stock quantity.')
                return redirect('edit_product_page', pk=pk)
        else:
            min_order_quantity = 1
        status_val    = request.POST.get('status_action') or request.POST.get('status_action', product.status)
        product.name              = request.POST.get('name', product.name).strip()
        product.slug              = request.POST.get('slug', product.slug).strip() or product.slug
        product.brand             = request.POST.get('brand', product.brand).strip()
        product.sku               = request.POST.get('sku', product.sku).strip()
        product.short_description = request.POST.get('short_description', product.short_description).strip()
        product.description       = request.POST.get('description', product.description).strip()
        product.category          = category
        product.subcategory     = subcategory   
        # product.vendor            = vendor
        # product.added_by_admin    = is_admin
        product.price             = request.POST.get('price', product.price)
        product.compare_price     = compare_price
        product.stock = new_stock
        product.selling_type = selling_type
        product.min_order_quantity = min_order_quantity
        product.unit              = unit
        product.tags              = request.POST.get('tags', product.tags).strip()
        product.product_type      = request.POST.get('product_type', product.product_type).strip()
        product.status            = status_val if status_val in ['active', 'inactive', 'out_of_stock'] else product.status
        if 'cover_image' in request.FILES:
            product.cover_image = request.FILES['cover_image']
        product.save()
        for img_file in request.FILES.getlist('product_images'):
            ProductImage.objects.create(product=product, image=img_file)
        _save_variants(request, product)   
        messages.success(request, f"Product '{product.name}' updated successfully!")
        if (product.added_by_admin==is_admin):
            return redirect('admin_products_list')
        else:
            return redirect('vendor_products_list')
    subcategories = []
    if product.category:
        subcategories = SubCategory_db.objects.filter(
            category=product.category, is_active=True
        ).order_by('name')
        
    available_variants = ProductVariant_db.objects.all().order_by('name')  
    return render(request, 'superadmin/create_product.html', {
        'product':       product,
        'categories':    categories,
        'vendors':       vendors,
        'units':         units,
        'subcategories': subcategories,
        'available_variants': available_variants,
        'is_admin_product': product.added_by_admin,
    })

 
@login_required(login_url='superadmin_login')
@login_required(login_url='superadmin_login')
def delete_product(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    if request.method != 'POST':
        return redirect('admin_products_list')

    product = get_object_or_404(Product, pk=pk)

    name = product.name
    is_admin_product = product.added_by_admin

    product.delete()

    messages.success(request, f"Product '{name}' deleted.")

    if is_admin_product:
        return redirect('admin_products_list')
    else:
        return redirect('vendor_products_list')
    
# def delete_product(request, pk):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     product = get_object_or_404(Product, pk=pk)
#     name = product.name
#     product.delete()
#     messages.success(request, f"Product '{name}' deleted.")
#     return redirect('admin_products_list')
 

@login_required(login_url='superadmin_login')
def delete_product_image(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    img = get_object_or_404(ProductImage, pk=pk)
    product_pk = img.product.pk
    img.delete()
    messages.success(request, "Image removed.")
    return redirect('edit_product_page', pk=product_pk)



@login_required(login_url='superadmin_login')
def product_detail(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    product = get_object_or_404(
        Product.objects.select_related(
            'category', 'subcategory', 'vendor', 'unit'
        ),
        pk=pk
    )

    if request.method == "POST":

        if product.selling_type != 'b2b':
            messages.error(request, "Wholesale pricing is available only for B2B products.")
            return redirect('product_detail', pk=product.pk)

        action = request.POST.get('action')

        # ADD PRICE SLAB
        if action == 'add_wholesale_price':

            try:
                min_quantity = int(request.POST.get('min_quantity'))
                max_quantity = int(request.POST.get('max_quantity'))
                unit_price = Decimal(request.POST.get('unit_price'))

                if min_quantity < product.min_order_quantity:
                    raise ValueError(
                        f"Minimum quantity must be at least {product.min_order_quantity}."
                    )

                if max_quantity < min_quantity:
                    raise ValueError("Maximum quantity must be greater than or equal to minimum quantity.")

                if unit_price <= 0:
                    raise ValueError("Unit price must be greater than zero.")

                WholesalePrice.objects.create(
                    product=product,
                    min_quantity=min_quantity,
                    max_quantity=max_quantity,
                    unit_price=unit_price
                )

                messages.success(request, "Wholesale price slab added successfully!")

            except (ValueError, TypeError, InvalidOperation) as e:
                messages.error(request, str(e) or "Please enter valid price details.")

        # UPDATE PRICE SLAB
        elif action == 'update_wholesale_price':

            slab = get_object_or_404(
                WholesalePrice,
                pk=request.POST.get('slab_id'),
                product=product
            )

            try:
                min_quantity = int(request.POST.get('min_quantity'))
                max_quantity = int(request.POST.get('max_quantity'))
                unit_price = Decimal(request.POST.get('unit_price'))

                if min_quantity < product.min_order_quantity:
                    raise ValueError(
                        f"Minimum quantity must be at least {product.min_order_quantity}."
                    )

                if max_quantity < min_quantity:
                    raise ValueError("Maximum quantity must be greater than or equal to minimum quantity.")

                if unit_price <= 0:
                    raise ValueError("Unit price must be greater than zero.")

                slab.min_quantity = min_quantity
                slab.max_quantity = max_quantity
                slab.unit_price = unit_price
                slab.save()

                messages.success(request, "Wholesale price slab updated successfully!")

            except (ValueError, TypeError, InvalidOperation) as e:
                messages.error(request, str(e) or "Please enter valid price details.")

        # DELETE PRICE SLAB
        elif action == 'delete_wholesale_price':

            slab = get_object_or_404(
                WholesalePrice,
                pk=request.POST.get('slab_id'),
                product=product
            )

            slab.delete()
            messages.success(request, "Wholesale price slab deleted successfully!")

        return redirect('product_detail', pk=product.pk)

    variants = ProductVariantValue_db.objects.filter(
        product_id=product
    ).select_related('variant').order_by('variant__name')

    tags_list = [
        t.strip() for t in product.tags.split(',') if t.strip()
    ] if product.tags else []

    wholesale_prices = WholesalePrice.objects.filter(
        product=product
    ).order_by('min_quantity')

    return render(request, 'superadmin/product_detail.html', {
        'product': product,
        'variants': variants,
        'tags_list': tags_list,
        'wholesale_prices': wholesale_prices,
    })

@login_required(login_url='superadmin_login')
def get_product_data(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return JsonResponse({
        'id':            product.pk,
        'product_id':    product.product_id,
        'name':          product.name,
        'vendor_id':     product.vendor_id or '',
        'category_id':   product.category_id or '',
        'price':         str(product.price),
        'compare_price': str(product.compare_price) if product.compare_price else '',
        'stock':         product.stock,
        'sku':           product.sku,
        'description':   product.description,
        'status':        product.status,
        'cover_url':     product.cover_image.url if product.cover_image else '',
    })

# -----------------------customers------------

@login_required(login_url='superadmin_login')
def customers_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    customers = Customer_db.objects.all().order_by('-created_at')
    status = request.GET.get('status')
    search = request.GET.get('search', '').strip()
    if status == 'active':
        customers = customers.filter(is_active=True)
    elif status == 'inactive':
        customers = customers.filter(is_active=False)
    if search:
        customers = (
            customers.filter(full_name__icontains=search) |
            customers.filter(email__icontains=search) |
            customers.filter(phone__icontains=search)
        )
    return render(request, 'superadmin/customers.html', {
        'customers':       customers,
        'selected_status': status,
        'search':          search,
    })
@login_required(login_url='superadmin_login')

@login_required(login_url='superadmin_login')
def customer_detail(request, id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    from django.db.models import Sum

    customer = get_object_or_404(Customer_db, id=id)

    # Product Orders
    orders = Order_db.objects.filter(
        customer=customer
    ).select_related(
        'vendor'
    ).order_by('-created_at')

    # Service Bookings
    bookings = ServiceBooking_db.objects.filter(
        customer=customer
    ).select_related(
        'vendor', 'service'
    ).order_by('-created_at')

    # Combine Product Orders and Service Bookings
    customer_orders = []

    for order in orders:
        customer_orders.append({
            'type': 'Product Order',
            'reference': order.order_id,
            'date': order.created_at,
            'items': f"{order.item_count} item{'s' if order.item_count != 1 else ''}",
            'vendor': order.vendor,
            'payment_method': order.get_payment_method_display(),
            'amount': order.total_amount,
            'status': order.order_status,
            'payment_status': order.payment_status,
            'object': order,
        })

    for booking in bookings:
        customer_orders.append({
            'type': 'Service Booking',
            'reference': booking.booking_id,
            'date': booking.created_at,
            'items': booking.service_name,
            'vendor': booking.vendor,
            'payment_method': booking.get_payment_method_display(),
            'amount': booking.total_amount,
            'status': booking.booking_status,
            'payment_status': booking.payment_status,
            'object': booking,
        })

    customer_orders.sort(key=lambda x: x['date'],reverse=True)
    # Pagination - 10 records per page
    paginator = Paginator(customer_orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    # Saved Addresses
    saved_addresses = CustomerAddress_db.objects.filter(
        customer=customer
    ).order_by('-is_default', '-created_at')

    # Total Product Order Spending
    total_spent = orders.filter(
        payment_status='paid'
    ).aggregate(
        s=Sum('total_amount')
    )['s'] or 0

    # Order Counts
    completed_orders = orders.filter(
        order_status='delivered'
    ).count()

    pending_orders = orders.filter(
        order_status__in=[
            'pending', 'confirmed', 'processing', 'shipped'
        ]
    ).count()

    cancelled_orders = orders.filter(
        order_status='cancelled'
    ).count()

    return render(request, 'superadmin/customer_detail.html', {
        'customer': customer,
        'orders': orders,
        'bookings': bookings,
        'customer_orders': customer_orders,
        'saved_addresses': saved_addresses,
        'total_spent': total_spent,
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'cancelled_orders': cancelled_orders,
        'customer_orders': page_obj,
        'page_obj': page_obj,
    })

# -------------------coupons-------------------

@login_required(login_url='superadmin_login')
def coupon_list(request):
    if request.method == "POST":
        name        = request.POST.get('name', '').strip()
        code        = request.POST.get('code', '').strip().upper()
        description = request.POST.get('description', '').strip()
        coupon_type = request.POST.get('type', '')
        discount    = request.POST.get('discount', 0)
        limit       = request.POST.get('limit', 0)
        start_date  = request.POST.get('start_date', '')
        end_date    = request.POST.get('end_date', '')
        is_active   = request.POST.get('status') == 'on'
        if not all([name, code, coupon_type, discount, start_date, end_date]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('coupon_list') 
        if Coupon.objects.filter(code=code, vendor__isnull=True).exists():
            messages.error(request, f'Admin coupon code "{code}" already exists.')
            return redirect('coupon_list')
        Coupon.objects.create(
            name=name,
            code=code,
            description=description,
            coupon_type=coupon_type,
            discount=float(discount),
            limit=int(limit) if limit else 0,
            start_date=start_date,
            end_date=end_date,
            is_active=is_active,
            vendor=None  
        )
        messages.success(request, "Admin coupon added successfully!")
        return redirect('coupon_list')
    coupons = Coupon.objects.all().order_by('-id')
    return render(request, 'superadmin/coupons.html', {'coupons': coupons})


@login_required(login_url='superadmin_login')
def edit_coupon(request, id):
    coupon = get_object_or_404(Coupon, id=id)
    if request.method == "POST":
        name        = request.POST.get('name', '').strip()
        code        = request.POST.get('code', '').strip().upper()
        description = request.POST.get('description', '').strip()
        coupon_type = request.POST.get('type', '')
        discount    = request.POST.get('discount', 0)
        limit       = request.POST.get('limit', 0)
        start_date  = request.POST.get('start_date', '')
        end_date    = request.POST.get('end_date', '')
        is_active   = request.POST.get('status') == 'on'
        if Coupon.objects.filter(code=code, vendor=coupon.vendor).exclude(id=id).exists():
            messages.error(request, f'Coupon code "{code}" is already in use.')
            return redirect('coupon_list')
        coupon.name        = name
        coupon.code        = code
        coupon.description = description
        coupon.coupon_type = coupon_type
        coupon.discount    = float(discount)
        coupon.limit       = int(limit) if limit else 0
        coupon.start_date  = start_date
        coupon.end_date    = end_date
        coupon.is_active   = is_active
        coupon.save()
        messages.success(request, f"Coupon '{code}' updated successfully!")
        return redirect('coupon_list')
    return redirect('coupon_list')



@login_required(login_url='superadmin_login')
def delete_coupon(request, id):
    coupon = get_object_or_404(Coupon, id=id)
    if request.method == "POST":
        code = coupon.code
        coupon.delete()
        messages.success(request, f"Coupon '{code}' deleted successfully!")
    else:
        messages.error(request, "Invalid delete request.")
    return redirect('coupon_list')


# -----------------gift cards---------------

@login_required(login_url='superadmin_login')
def gift_cards_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    gift_cards = GiftCard.objects.all().select_related(
        'customer', 'issued_by', 'vendor'
    ).order_by('-created_at')
    customers = Customer_db.objects.filter(is_active=True).order_by('full_name')
    status = request.GET.get('status')
    search = request.GET.get('search', '').strip()
    sort   = request.GET.get('sort', '')
    if status in ['active', 'redeemed', 'inactive', 'expired']:
        gift_cards = gift_cards.filter(status=status)
    if search:
        gift_cards = gift_cards.filter(
            Q(code__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(vendor__shop_name__icontains=search)
        )
    if sort == 'asc':
        gift_cards = gift_cards.order_by('created_at')
    elif sort == 'desc':
        gift_cards = gift_cards.order_by('-created_at')
    elif sort == 'last_7':
        from datetime import timedelta
        gift_cards = gift_cards.filter(created_at__gte=timezone.now() - timedelta(days=7))
    elif sort == 'last_month':
        from datetime import timedelta
        gift_cards = gift_cards.filter(created_at__gte=timezone.now() - timedelta(days=30))
    return render(request, 'superadmin/gift_cards.html', {
        'gift_cards':      gift_cards,
        'customers':       customers,
        'selected_status': status,
        'search':          search,
        'sort':            sort,
    })



@login_required(login_url='superadmin_login')
@require_POST
def add_gift_card(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    customer_id         = request.POST.get('customer_id') or None
    issued_date         = request.POST.get('issued_date')
    expiry_date         = request.POST.get('expiry_date')
    amount              = request.POST.get('amount', '0')
    balance             = request.POST.get('balance', amount)
    is_active           = request.POST.get('status') == 'on'
    min_purchase_amount = request.POST.get('min_purchase_amount') or None
    customer = Customer_db.objects.filter(id=customer_id).first() if customer_id else None
    try:
        GiftCard.objects.create(
            vendor              = None,  
            customer            = customer,
            issued_date         = issued_date,
            expiry_date         = expiry_date,
            amount              = amount,
            balance             = balance,
            status              = 'active' if is_active else 'inactive',
            issued_by           = request.user,
            min_purchase_amount = min_purchase_amount,
        )
        messages.success(request, 'Gift card created successfully.')
    except Exception as e:
        messages.error(request, f'Error creating gift card: {e}')
    return redirect('gift_cards_list')



@login_required(login_url='superadmin_login')
@require_POST
def edit_gift_card(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    gift_card   = get_object_or_404(GiftCard, pk=pk)
    customer_id = request.POST.get('customer_id') or None
    gift_card.customer            = Customer_db.objects.filter(id=customer_id).first() if customer_id else gift_card.customer
    gift_card.issued_date         = request.POST.get('issued_date', gift_card.issued_date)
    gift_card.expiry_date         = request.POST.get('expiry_date', gift_card.expiry_date)
    gift_card.amount              = request.POST.get('amount', gift_card.amount)
    gift_card.balance             = request.POST.get('balance', gift_card.balance)
    gift_card.status              = request.POST.get('status', gift_card.status)
    gift_card.min_purchase_amount = request.POST.get('min_purchase_amount') or None
    gift_card.save()
    messages.success(request, f'Gift card {gift_card.code} updated successfully.')
    return redirect('gift_cards_list')


@login_required(login_url='superadmin_login')
def delete_gift_card(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    gift_card = get_object_or_404(GiftCard, pk=pk)
    code = gift_card.code
    gift_card.delete()
    messages.success(request, f'Gift card {code} deleted successfully.')
    return redirect('gift_cards_list')



@login_required(login_url='superadmin_login')
def get_gift_card_data(request, pk):
    gc = get_object_or_404(GiftCard, pk=pk)
    return JsonResponse({
        'id':                  gc.pk,
        'code':                gc.code,
        'customer_id':         gc.customer_id or '',
        'customer_name':       gc.customer.full_name if gc.customer else '',
        'issued_date':         gc.issued_date.strftime('%Y-%m-%d') if gc.issued_date else '',
        'expiry_date':         gc.expiry_date.strftime('%Y-%m-%d') if gc.expiry_date else '',
        'min_purchase_amount': str(gc.min_purchase_amount) if gc.min_purchase_amount else '',
        'amount':              str(gc.amount),
        'balance':             str(gc.balance),
        'status':              gc.status,
        # 'created_by':          gc.vendor.store_name if gc.vendor else 'Admin',
        'created_by': gc.vendor.shop_name if gc.vendor else 'Admin',  
    })


@login_required(login_url='superadmin_login')
def gift_card_detail_data(request, pk):
    gc = get_object_or_404(GiftCard, pk=pk)
    transactions = gc.transactions.all().order_by('-date')
    txn_list = [
        {
            'date':             t.date.strftime('%d %b %Y'),
            'transaction_type': t.get_transaction_type_display(),
            # 'store':            t.store,
            'store': str(t.store) if t.store else '—',
            'amount':           str(t.amount),
            'balance_after':    str(t.balance_after),
        }
        for t in transactions
    ]
    return JsonResponse({
        'code':                gc.code,
        'amount':              str(gc.amount),
        'balance':             str(gc.balance),
        'customer':            gc.customer.full_name if gc.customer else '—',
        'issued_date':         gc.issued_date.strftime('%d %b %Y') if gc.issued_date else '—',
        'expiry_date':         gc.expiry_date.strftime('%d %b %Y') if gc.expiry_date else '—',
        'issued_by':           gc.issued_by.get_full_name() or gc.issued_by.username if gc.issued_by else 'Admin',
        'status':              gc.status,
        'min_purchase_amount': str(gc.min_purchase_amount) if gc.min_purchase_amount else '',
        # 'created_by':          gc.vendor.store_name if gc.vendor else 'Admin', 
        'created_by': gc.vendor.shop_name if gc.vendor else 'Admin', 
        'transactions':        txn_list,
    })


# -----------------------------discounts----------------------

@login_required(login_url='superadmin_login')
def discounts_list(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    discounts = (
        Discount.objects
        .prefetch_related('products', 'services')
        .select_related('vendor')
        .order_by('-created_at')
    )

    owner = request.GET.get('owner', 'admin').strip()

    # Default: Admin discounts only
    if owner == 'vendor':
        discounts = discounts.filter(vendor__isnull=False)
    else:
        owner = 'admin'
        discounts = discounts.filter(vendor__isnull=True)

    # ADMIN PRODUCTS ONLY
    products = (
        Product.objects
        .filter(
            added_by_admin=True,
            status='active'
        )
        .order_by('name')
    )

    # ADMIN SERVICES ONLY
    services = (
        Service_db.objects
        .filter(
            vendor__isnull=True,
            status='active'
        )
        .order_by('name')
    )

    status = request.GET.get('status', '').strip()
    search = request.GET.get('search', '').strip()
    owner = request.GET.get('owner', '').strip()

    # Status filter
    if status == 'active':
        discounts = discounts.filter(is_active=True)
    elif status == 'inactive':
        discounts = discounts.filter(is_active=False)

    # Admin / Vendor filter
    # if owner == 'admin':
    #     discounts = discounts.filter(vendor__isnull=True)
    # elif owner == 'vendor':
    #     discounts = discounts.filter(vendor__isnull=False)

    # Automatic search
    if search:
        discounts = discounts.filter(name__icontains=search)

    return render(request, 'superadmin/discounts.html', {
        'discounts': discounts,
        'products': products,
        'services': services,
        'selected_status': status,
        'selected_owner': owner,
        'search': search,
    })

# @login_required(login_url='superadmin_login')
# def discounts_list(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')

#     discounts = (
#         Discount.objects
#         .prefetch_related('products')
#         .select_related('vendor')
#         .order_by('-created_at')
#     )

#     products = (
#         Product.objects
#         .filter(status='active')
#         .select_related('vendor')
#         .order_by('name')
#     )

#     status = request.GET.get('status', '').strip()
#     search = request.GET.get('search', '').strip()
#     owner = request.GET.get('owner', '').strip()

#     # Status filter
#     if status == 'active':
#         discounts = discounts.filter(is_active=True)
#     elif status == 'inactive':
#         discounts = discounts.filter(is_active=False)

#     # Admin / Vendor filter
#     if owner == 'admin':
#         discounts = discounts.filter(vendor__isnull=True)
#     elif owner == 'vendor':
#         discounts = discounts.filter(vendor__isnull=False)

#     # Automatic search
#     if search:
#         discounts = discounts.filter(name__icontains=search)

#     return render(request, 'superadmin/discounts.html', {
#         'discounts': discounts,
#         'products': products,
#         'selected_status': status,
#         'selected_owner': owner,
#         'search': search,
#     })

@login_required(login_url='superadmin_login')
@require_POST
def add_discount(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    name = request.POST.get('name', '').strip()
    discount_type = request.POST.get('discount_type', '').strip()
    value = request.POST.get('value', '0').strip()
    valid_from = request.POST.get('valid_from', '').strip()
    valid_till = request.POST.get('valid_till', '').strip()
    valid_days = ','.join(request.POST.getlist('valid_days'))

    # Product or Service selection
    item_type = request.POST.get('item_type', '').strip()
    product_ids = request.POST.getlist('product_id')
    service_ids = request.POST.getlist('service_id')

    image = request.FILES.get('image')
    is_active = request.POST.get('status') == 'on'

    # BASIC VALIDATION
    if not all([name, discount_type, value, valid_from, valid_till]):
        messages.error(request, 'Please fill in all required fields.')
        return redirect('discounts_list')

    if discount_type not in ['percentage', 'flat']:
        messages.error(request, 'Invalid discount type.')
        return redirect('discounts_list')

    # PRODUCT / SERVICE VALIDATION

    products = Product.objects.none()
    services = Service_db.objects.none()

    if item_type == 'product':

        if not product_ids:
            messages.error(request, 'Please select at least one product.')
            return redirect('discounts_list')

        products = Product.objects.filter(
            id__in=product_ids,
            added_by_admin=True,
            status='active'
        )

        if products.count() != len(set(product_ids)):
            messages.error(request, 'Invalid admin product selected.')
            return redirect('discounts_list')

    elif item_type == 'service':

        if not service_ids:
            messages.error(request, 'Please select at least one service.')
            return redirect('discounts_list')

        services = Service_db.objects.filter(
            id__in=service_ids,
            vendor__isnull=True,
            status='active'
        )

        if services.count() != len(set(service_ids)):
            messages.error(request, 'Invalid admin service selected.')
            return redirect('discounts_list')

    # DISCOUNT VALUE VALIDATION
    try:
        discount_value = Decimal(value)

        if discount_value <= 0:
            raise InvalidOperation

        if discount_type == 'percentage' and discount_value > 100:
            messages.error(request, 'Percentage discount cannot exceed 100%.')
            return redirect('discounts_list')

    except (InvalidOperation, ValueError):
        messages.error(request, 'Invalid discount value.')
        return redirect('discounts_list')
    # CREATE DISCOUNT
    try:

        discount = Discount.objects.create(
            vendor=None,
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

        elif item_type == 'service':
            discount.services.set(services)

        messages.success(
            request,
            f'Discount "{name}" created successfully.'
        )

    except Exception as e:
        messages.error(request, f'Error creating discount: {e}')

    return redirect('discounts_list')


@login_required(login_url='superadmin_login')
@require_POST

@login_required(login_url='superadmin_login')
@require_POST
def edit_discount(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    discount = get_object_or_404(
        Discount,
        pk=pk,
        vendor__isnull=True
    )

    name = request.POST.get('name', '').strip()
    discount_type = request.POST.get('discount_type', '').strip()
    value = request.POST.get('value', '0').strip()
    valid_from = request.POST.get('valid_from', '').strip()
    valid_till = request.POST.get('valid_till', '').strip()
    valid_days = ','.join(request.POST.getlist('valid_days'))

    # Product or Service selection
    item_type = request.POST.get('item_type', '').strip()

    product_ids = request.POST.getlist('product_id')
    service_ids = request.POST.getlist('service_id')

    is_active = request.POST.get('status') == 'on'

    # BASIC VALIDATION
    if not all([name, discount_type, value, valid_from, valid_till]):
        messages.error(request, 'Please fill in all required fields.')
        return redirect('discounts_list')

    if discount_type not in ['percentage', 'flat']:
        messages.error(request, 'Invalid discount type.')
        return redirect('discounts_list')

    # PRODUCT / SERVICE VALIDATION
    if item_type not in ['product', 'service']:
        messages.error(request, 'Please select Product or Service.')
        return redirect('discounts_list')

    products = Product.objects.none()
    services = Service_db.objects.none()

    if item_type == 'product':

        if not product_ids:
            messages.error(request, 'Please select at least one product.')
            return redirect('discounts_list')

        products = Product.objects.filter(
            id__in=product_ids,
            added_by_admin=True,
            status='active'
        )

        if products.count() != len(set(product_ids)):
            messages.error(request, 'Invalid admin product selected.')
            return redirect('discounts_list')

    elif item_type == 'service':

        if not service_ids:
            messages.error(request, 'Please select at least one service.')
            return redirect('discounts_list')

        services = Service_db.objects.filter(
            id__in=service_ids,
            vendor__isnull=True,
            status='active'
        )

        if services.count() != len(set(service_ids)):
            messages.error(request, 'Invalid admin service selected.')
            return redirect('discounts_list')

    # DISCOUNT VALUE VALIDATION
    try:

        discount_value = Decimal(value)

        if discount_value <= 0:
            raise InvalidOperation

        if discount_type == 'percentage' and discount_value > 100:
            messages.error(request, 'Percentage discount cannot exceed 100%.')
            return redirect('discounts_list')

    except (InvalidOperation, ValueError):
        messages.error(request, 'Invalid discount value.')
        return redirect('discounts_list')

    # UPDATE DISCOUNT
    try:

        discount.name = name
        discount.discount_type = discount_type
        discount.value = discount_value
        discount.applicable_for = 'specific'
        discount.valid_from = valid_from
        discount.valid_till = valid_till
        discount.valid_days = valid_days
        discount.is_active = is_active

        # Update image only when a new image is selected
        new_image = request.FILES.get('image')

        if new_image:
            discount.image = new_image

        discount.save()

        # Clear previous selections
        discount.products.clear()
        discount.services.clear()

        # Save multiple selected items
        if item_type == 'product':
            discount.products.set(products)

        elif item_type == 'service':
            discount.services.set(services)

        messages.success(
            request,
            f'Discount "{discount.name}" updated successfully.'
        )

    except Exception as e:
        messages.error(request, f'Error updating discount: {e}')

    return redirect('discounts_list')


# def edit_discount(request, pk):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     discount = get_object_or_404(Discount, pk=pk)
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
#         return redirect('discounts_list')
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
#         discount.products.set(product_ids)
#         messages.success(request, f'Discount "{discount.name}" updated successfully.')
#     except Exception as e:
#         messages.error(request, f'Error updating discount: {e}')
#     return redirect('discounts_list')




@login_required(login_url='superadmin_login')
@require_POST
def delete_discount(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    discount = get_object_or_404(Discount, pk=pk)
    try:
        name = discount.name
        discount.delete()
        messages.success(request, f'Discount "{name}" deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting discount: {e}')
    return redirect('discounts_list')



@login_required(login_url='superadmin_login')
def get_discount_data(request, pk):

    # Admin Login
    if request.user.is_superuser or request.user.is_staff:

        discount = get_object_or_404(
            Discount,
            pk=pk
        )

    else:
        return JsonResponse(
            {'error': 'Permission denied'},
            status=403
        )

    products = discount.products.all().values(
        'id',
        'name'
    )

    services = discount.services.all().values(
        'id',
        'name'
    )

    return JsonResponse({

        'id': discount.pk,

        'name': discount.name,

        'image': discount.image.url if discount.image else '',

        'discount_type': discount.discount_type,

        'value': str(discount.value),

        'valid_from': discount.valid_from.strftime('%Y-%m-%d') if discount.valid_from else '',

        'valid_till': discount.valid_till.strftime('%Y-%m-%d') if discount.valid_till else '',

        'valid_days': [
            day.strip()
            for day in (discount.valid_days or '').split(',')
            if day.strip()
        ],

        'is_active': discount.is_active,

        'applicable_for': discount.applicable_for,

        'products': list(products),

        'services': list(services),

        'created_by': discount.vendor.store_name if discount.vendor else 'Admin',

    })
# ----------------------bank accounts-------------------

@login_required(login_url='superadmin_login')
def bank_accounts(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    bank_accs = BankAccount_db.objects.select_related('account_type', 'created_by').all()
    status  = request.GET.get('status')
    search  = request.GET.get('search', '').strip()
    sort_by = request.GET.get('sort', 'latest')
    if status in ['active', 'closed']:
        bank_accs = bank_accs.filter(status=status)
    if search:
        bank_accs = bank_accs.filter(
            Q(account_holder_name__icontains=search) |
            Q(account_number__icontains=search)      |
            Q(description__icontains=search)
        )
    if sort_by == 'asc':
        bank_accs = bank_accs.order_by('created_at')
    elif sort_by == 'desc':
        bank_accs = bank_accs.order_by('-created_at')
    else: 
        bank_accs = bank_accs.order_by('-created_at')
    account_types = AccountType_db.objects.all().order_by('name')
    account_types_filter = request.GET.get('type_status')
    if account_types_filter in ['active', 'inactive']:
        is_active = account_types_filter == 'active'
        account_types = account_types.filter(is_active=is_active)
    return render(request, 'superadmin/bank_accounts.html', {
        'bank_accounts':        bank_accs,
        'account_types':        account_types,
        'selected_status':      status,
        'search':               search,
        'sort':                 sort_by,
        'selected_type_status': account_types_filter,
    })



@login_required(login_url='superadmin_login')
@require_POST
def add_bank_account(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    try:
        account_holder_name = request.POST.get('account_holder_name', '').strip()
        account_number = request.POST.get('account_number', '').strip()
        account_type_id = request.POST.get('account_type_id')
        opening_balance = request.POST.get('opening_balance', '0').strip()
        description = request.POST.get('description', '').strip()
        status = request.POST.get('status', 'active')
        if not all([account_holder_name, account_number, account_type_id]):
            messages.error(request, 'Please fill in all required fields.')
            return redirect('bank_accounts')
        if BankAccount_db.objects.filter(account_number=account_number).exists():
            messages.error(request, f'Account number {account_number} already exists.')
            return redirect('bank_accounts')
        account_type = get_object_or_404(AccountType_db, id=account_type_id)
        if description and len(description.split()) > 60:
            messages.error(request, 'Description must be maximum 60 words.')
            return redirect('bank_accounts')
        BankAccount_db.objects.create(
            account_holder_name=account_holder_name,
            account_number=account_number,
            account_type=account_type,
            opening_balance=Decimal(opening_balance) if opening_balance else Decimal('0'),
            description=description,
            status=status,
            created_by=request.user,
        )
        messages.success(request, f'Bank account for {account_holder_name} created successfully.')
    except Exception as e:
        messages.error(request, f'Error creating bank account: {e}')
    return redirect('bank_accounts')


@login_required(login_url='superadmin_login')
@require_POST
def edit_bank_account(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    bank_account = get_object_or_404(BankAccount_db, pk=pk)  
    try:
        account_holder_name = request.POST.get('account_holder_name', '').strip()
        account_number = request.POST.get('account_number', '').strip()
        account_type_id = request.POST.get('account_type_id')
        opening_balance = request.POST.get('opening_balance', '0').strip()
        description = request.POST.get('description', '').strip()
        status = request.POST.get('status', 'active')
        if BankAccount_db.objects.filter(account_number=account_number).exclude(pk=pk).exists():
            messages.error(request, f'Account number {account_number} is already used by another account.')
            return redirect('bank_accounts')
        if description and len(description.split()) > 60:
            messages.error(request, 'Description must be maximum 60 words.')
            return redirect('bank_accounts') 
        account_type = get_object_or_404(AccountType_db, id=account_type_id)  
        bank_account.account_holder_name = account_holder_name
        bank_account.account_number = account_number
        bank_account.account_type = account_type
        bank_account.opening_balance = Decimal(opening_balance) if opening_balance else Decimal('0')
        bank_account.description = description
        bank_account.status = status
        bank_account.save()  
        messages.success(request, f'Bank account updated successfully.')
    except Exception as e:
        messages.error(request, f'Error updating bank account: {e}')
    return redirect('bank_accounts')


@login_required(login_url='superadmin_login')
@require_POST
def delete_bank_account(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    bank_account = get_object_or_404(BankAccount_db, pk=pk)
    try:
        account_name = bank_account.account_holder_name
        bank_account.delete()
        messages.success(request, f'Bank account for {account_name} deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting bank account: {e}')
    return redirect('bank_accounts')


@login_required(login_url='superadmin_login')
def get_bank_account_data(request, pk):
    bank_account = get_object_or_404(BankAccount_db, pk=pk)
    return JsonResponse({
        'id': bank_account.pk,
        'account_holder_name': bank_account.account_holder_name,
        'account_number': bank_account.account_number,
        'account_type_id': bank_account.account_type.id,
        'account_type_name': bank_account.account_type.name,
        'opening_balance': str(bank_account.opening_balance),
        'current_balance': str(bank_account.current_balance),
        'description': bank_account.description,
        'status': bank_account.status,
    })


@login_required(login_url='superadmin_login')
@require_POST
def add_account_type(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login') 
    try:
        name = request.POST.get('name', '').strip()
        status = request.POST.get('status', 'active') 
        if not name:
            messages.error(request, 'Account type name is required.')
            return redirect('bank_accounts') 
        if AccountType_db.objects.filter(name__iexact=name).exists():
            messages.error(request, f'Account type "{name}" already exists.')
            return redirect('bank_accounts')  
        AccountType_db.objects.create(
            name=name,
            is_active=(status == 'active'),
        ) 
        messages.success(request, f'Account type "{name}" created successfully.')
    except Exception as e:
        messages.error(request, f'Error creating account type: {e}') 
    return redirect('bank_accounts')


@login_required(login_url='superadmin_login')
@require_POST
def edit_account_type(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    account_type = get_object_or_404(AccountType_db, pk=pk)  
    try:
        name = request.POST.get('name', '').strip()
        status = request.POST.get('status', 'active')   
        if AccountType_db.objects.filter(name__iexact=name).exclude(pk=pk).exists():
            messages.error(request, f'Account type "{name}" already exists.')
            return redirect('bank_accounts') 
        account_type.name = name
        account_type.is_active = (status == 'active')
        account_type.save() 
        messages.success(request, f'Account type updated successfully.')
    except Exception as e:
        messages.error(request, f'Error updating account type: {e}')
    return redirect('bank_accounts')


@login_required(login_url='superadmin_login')
@require_POST
def delete_account_type(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    account_type = get_object_or_404(AccountType_db, pk=pk)
    if account_type.bank_accounts.exists():
        messages.error(request, f'Cannot delete "{account_type.name}" - it is being used by {account_type.bank_accounts.count()} bank account(s).')
        return redirect('bank_accounts')
    try:
        name = account_type.name
        account_type.delete()
        messages.success(request, f'Account type "{name}" deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting account type: {e}')
    return redirect('bank_accounts')


@login_required(login_url='superadmin_login')
def get_account_type_data(request, pk):
    account_type = get_object_or_404(AccountType_db, pk=pk)
    return JsonResponse({
        'id': account_type.pk,
        'name': account_type.name,
        'is_active': account_type.is_active,
        'status': 'active' if account_type.is_active else 'inactive',
    })


#--------------money transfer------------------------
 
@login_required(login_url='superadmin_login')
def money_transfer(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    transfers = MoneyTransfer.objects.select_related('vendor', 'to_bank_account').all()
    status_filter = request.GET.get('status', '').strip()
    search        = request.GET.get('search', '').strip()
    sort          = request.GET.get('sort', 'latest').strip()
    vendor_filter = request.GET.get('vendor', '').strip()
    method_filter = request.GET.get('method', '').strip()
    if status_filter in ['pending', 'completed', 'failed', 'refund']:
        transfers = transfers.filter(status=status_filter)
    if vendor_filter:
        transfers = transfers.filter(vendor_id=vendor_filter)
    if method_filter:
        transfers = transfers.filter(payment_method=method_filter)
    if search:
        transfers = transfers.filter(
            Q(reference_number__icontains=search) |
            Q(vendor__name__icontains=search)     |
            Q(vendor__shop_name__icontains=search)
        )
    if sort == 'oldest':
        transfers = transfers.order_by('date', 'created_at')
    elif sort == 'amount_high':
        transfers = transfers.order_by('-amount')
    elif sort == 'amount_low':
        transfers = transfers.order_by('amount')
    elif sort == 'last_7':
        transfers = transfers.filter(date__gte=timezone.now().date() - timedelta(days=7))
    elif sort == 'last_month':
        transfers = transfers.filter(date__gte=timezone.now().date() - timedelta(days=30))
    else:  
        transfers = transfers.order_by('-date', '-created_at')
    all_transfers   = MoneyTransfer.objects.all()
    total_amount    = all_transfers.filter(status='completed').aggregate(s=Sum('amount'))['s'] or 0
    completed_count = all_transfers.filter(status='completed').count()
    pending_count   = all_transfers.filter(status='pending').count()
    failed_count    = all_transfers.filter(status='failed').count()
    vendors       = Vendor_db.objects.filter(is_active=True).order_by('name')
    bank_accounts = BankAccount_db.objects.filter(status='active').order_by('account_holder_name')
    return render(request, 'superadmin/money_transfer.html', {
        'transfers':        transfers,
        'vendors':          vendors,
        'bank_accounts':    bank_accounts,
        'total_amount':     total_amount,
        'completed_count':  completed_count,
        'pending_count':    pending_count,
        'failed_count':     failed_count,
        'selected_status':  status_filter,
        'selected_vendor':  vendor_filter,
        'selected_method':  method_filter,
        'search':           search,
        'sort':             sort,
        'payment_methods':  MoneyTransfer.PAYMENT_METHOD_CHOICES,
    })


@login_required(login_url='superadmin_login')
@require_POST
def update_transfer_status(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    transfer = get_object_or_404(MoneyTransfer, pk=pk)
    new_status = request.POST.get('status', '').strip()
    if new_status not in ['pending', 'completed', 'failed', 'refund']:
        messages.error(request, 'Invalid status.')
        return redirect('money_transfer')
    transfer.status = new_status
    transfer.save()
    messages.success(request, f'Transfer #{transfer.reference_number} marked as {new_status}.')
    return redirect('money_transfer')
 
 
@login_required(login_url='superadmin_login')
@require_POST
def delete_transfer(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    transfer = get_object_or_404(MoneyTransfer, pk=pk)
    ref = transfer.reference_number
    transfer.delete()
    messages.success(request, f'Transfer #{ref} deleted successfully.')
    return redirect('money_transfer')
 
 
@login_required(login_url='superadmin_login')
def get_transfer_data(request, pk):
    try:
        transfer = get_object_or_404(MoneyTransfer, pk=pk)
        response_data = {
            'id':             transfer.pk,
            'reference_number': transfer.reference_number,
            'vendor_name':    transfer.vendor.name if transfer.vendor else '—',
            'vendor_store':   transfer.vendor.shop_name or transfer.vendor.name if transfer.vendor else '—',
            'vendor_email':   transfer.vendor.email if transfer.vendor else '—',
            'to_bank':        str(transfer.to_bank_account) if transfer.to_bank_account else '—',
            'amount':         str(transfer.amount),
            'payment_method': transfer.get_payment_method_display() if transfer.payment_method else '—',
            'status':         transfer.status,
            'date':           transfer.date.strftime('%d %b %Y') if transfer.date else '—',
            'note':           transfer.note or '',
            'proof_url':      transfer.transaction_proof.url if transfer.transaction_proof else '',
        }  
        return JsonResponse(response_data)    
    except MoneyTransfer.DoesNotExist:
        return JsonResponse({
            'error': 'Transfer not found'
        }, status=404)
    except Exception as e:
        print(f"Error in get_transfer_data: {str(e)}")
        return JsonResponse({
            'error': str(e)
        }, status=500)


# -------------------------sub category-------------------

@login_required(login_url='superadmin_login')
def subcategory_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    subcategories = SubCategory_db.objects.select_related('category').order_by('-created_at')
    categories    = Category_db.objects.filter(is_active=True)
    category_filter = request.GET.get('category', '').strip()
    status_filter   = request.GET.get('status', '').strip()
    search          = request.GET.get('search', '').strip()
    if category_filter:
        subcategories = subcategories.filter(category_id=category_filter)
    if status_filter == 'active':
        subcategories = subcategories.filter(is_active=True)
    elif status_filter == 'inactive':
        subcategories = subcategories.filter(is_active=False)
    if search:
        subcategories = subcategories.filter(
            Q(name__icontains=search) |
            Q(code__icontains=search) |
            Q(description__icontains=search)
        )
    return render(request, 'superadmin/subcategory.html', {
        'subcategories':     subcategories,
        'categories':        categories,
        'selected_category': category_filter,
        'selected_status':   status_filter,
        'search':            search,
    })



@login_required(login_url='superadmin_login')
@require_POST
def add_subcategory(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    category_id = request.POST.get('category_id') or None
    name        = request.POST.get('name', '').strip()
    description = request.POST.get('description', '').strip()
    is_active   = request.POST.get('status') == 'on'
    image       = request.FILES.get('image', None)
    if not name or not category_id:
        messages.error(request, 'Category and Sub Category name are required.')
        return redirect('subcategory_list')
    category = Category_db.objects.filter(id=category_id).first()
    if not category:
        messages.error(request, 'Selected category not found.')
        return redirect('subcategory_list')
    last = SubCategory_db.objects.order_by('-id').first()
    next_num = (last.id + 1) if last else 1
    code = f"SC{next_num:03d}"
    SubCategory_db.objects.create(
        category=category,
        name=name,
        code=code,
        description=description,
        is_active=is_active,
        image=image,
    )
    messages.success(request, f'Sub Category "{name}" added successfully.')
    return redirect('subcategory_list')


@login_required(login_url='superadmin_login')
@require_POST
def edit_subcategory(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    subcat = get_object_or_404(SubCategory_db, pk=pk)

    category_id = request.POST.get('category_id')
    name = request.POST.get('name', '').strip()
    code = request.POST.get('code', '').strip()
    description = request.POST.get('description', '').strip()
    is_active = request.POST.get('status') == 'on'

    if not name or not category_id:
        messages.error(request, 'Category and Sub Category name are required.')
        return redirect('subcategory_list')

    category = Category_db.objects.filter(id=category_id).first()

    if not category:
        messages.error(request, 'Selected category not found.')
        return redirect('subcategory_list')

    subcat.category = category
    subcat.name = name
    subcat.code = code
    subcat.description = description
    subcat.is_active = is_active

    # Remove existing image
    if request.POST.get('remove_image') == '1':
        if subcat.image:
            subcat.image.delete(save=False)
        subcat.image = None
    # Replace with new image
    elif 'image' in request.FILES:
        if subcat.image:
            subcat.image.delete(save=False)
        subcat.image = request.FILES['image']
    subcat.save()
    messages.success(
        request,
        f'Sub Category "{name}" updated successfully.'
    )
    return redirect('subcategory_list')

# def edit_subcategory(request, pk):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')

#     subcat      = get_object_or_404(SubCategory_db, pk=pk)
#     category_id = request.POST.get('category_id') or None
#     name        = request.POST.get('name', '').strip()
#     code        = request.POST.get('code', '').strip()
#     description = request.POST.get('description', '').strip()
#     is_active   = request.POST.get('status') == 'on'
#     if not name or not category_id:
#         messages.error(request, 'Category and Sub Category name are required.')
#         return redirect('subcategory_list')
#     category = Category_db.objects.filter(id=category_id).first()
#     if not category:
#         messages.error(request, 'Selected category not found.')
#         return redirect('subcategory_list')
#     subcat.category    = category
#     subcat.name        = name
#     subcat.code        = code
#     subcat.description = description
#     subcat.is_active   = is_active
#     if 'image' in request.FILES:
#         subcat.image = request.FILES['image']
#     subcat.save()
#     messages.success(request, f'Sub Category "{name}" updated successfully.')
#     return redirect('subcategory_list')





@login_required(login_url='superadmin_login')
@require_POST
def delete_subcategory(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    subcat = get_object_or_404(SubCategory_db, pk=pk)
    name   = subcat.name
    subcat.delete()
    messages.success(request, f'Sub Category "{name}" deleted successfully.')
    return redirect('subcategory_list')


@login_required(login_url='superadmin_login')
def get_subcategory_data(request, pk):
    """AJAX endpoint for edit modal population."""
    subcat = get_object_or_404(SubCategory_db, pk=pk)
    return JsonResponse({
        'id':          subcat.pk,
        'name':        subcat.name,
        'code':        subcat.code,
        'description': subcat.description,
        'category_id': subcat.category_id,
        'is_active':   subcat.is_active,
        'image_url':   subcat.image.url if subcat.image else '',
    })

# -------------------------units------------------

@login_required(login_url='superadmin_login')
def units_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    units = Unit_db.objects.all().order_by('-created_at')
    status_filter = request.GET.get('status', '').strip()
    search = request.GET.get('search', '').strip()
    if status_filter == 'active':
        units = units.filter(is_active=True)
    elif status_filter == 'inactive':
        units = units.filter(is_active=False)
    if search:
        units = units.filter(
            Q(name__icontains=search) |
            Q(short_name__icontains=search)
        )
    return render(request, 'superadmin/units.html', {
        'units': units,
        'selected_status': status_filter,
        'search': search,
    })



@login_required(login_url='superadmin_login')
@require_POST
def add_unit(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    name = request.POST.get('name', '').strip()
    short_name = request.POST.get('short_name', '').strip()
    is_active = request.POST.get('status') == 'on'
    if not name or not short_name:
        messages.error(request, 'Unit name and short name are required.')
        return redirect('units_list')
    if Unit_db.objects.filter(name__iexact=name).exists():
        messages.error(request, f'Unit "{name}" already exists.')
        return redirect('units_list')
    if Unit_db.objects.filter(short_name__iexact=short_name).exists():
        messages.error(request, f'Short name "{short_name}" is already in use.')
        return redirect('units_list')
    try:
        Unit_db.objects.create(
            name=name,
            short_name=short_name,
            is_active=is_active,
        )
        messages.success(request, f'Unit "{name}" added successfully.')
    except Exception as e:
        messages.error(request, f'Error adding unit: {e}')
    return redirect('units_list')


@login_required(login_url='superadmin_login')
@require_POST
def edit_unit(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    unit = get_object_or_404(Unit_db, pk=pk)
    name = request.POST.get('name', '').strip()
    short_name = request.POST.get('short_name', '').strip()
    is_active = request.POST.get('status') == 'on'
    if not name or not short_name:
        messages.error(request, 'Unit name and short name are required.')
        return redirect('units_list')
    if Unit_db.objects.filter(name__iexact=name).exclude(pk=pk).exists():
        messages.error(request, f'Unit "{name}" already exists.')
        return redirect('units_list')
    if Unit_db.objects.filter(short_name__iexact=short_name).exclude(pk=pk).exists():
        messages.error(request, f'Short name "{short_name}" is already in use.')
        return redirect('units_list')
    try:
        unit.name = name
        unit.short_name = short_name
        unit.is_active = is_active
        unit.save()
        messages.success(request, f'Unit "{name}" updated successfully.')
    except Exception as e:
        messages.error(request, f'Error updating unit: {e}')

    return redirect('units_list')


@login_required(login_url='superadmin_login')
@require_POST
def delete_unit(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    unit = get_object_or_404(Unit_db, pk=pk)
    product_count = Product.objects.filter(unit=unit).count()
    if product_count > 0:
        messages.error(
            request, 
            f'Cannot delete "{unit.name}" - it is being used by {product_count} product(s).'
        )
        return redirect('units_list')
    try:
        name = unit.name
        unit.delete()
        messages.success(request, f'Unit "{name}" deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting unit: {e}')
    return redirect('units_list')


@login_required(login_url='superadmin_login')
def get_unit_data(request, pk):
    unit = get_object_or_404(Unit_db, pk=pk)
    return JsonResponse({
        'id': unit.pk,
        'name': unit.name,
        'short_name': unit.short_name,
        'is_active': unit.is_active,
        'product_count': Product.objects.filter(unit=unit).count(),
    })

# ------------------sales list------------------------

@login_required(login_url='superadmin_login')
def sales_list(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # ==========================================
    # ADMIN ORDERS ONLY
    # ==========================================

    orders = Order_db.objects.filter(
        order_type='admin'
    ).select_related(
        'customer', 'vendor'
    ).prefetch_related(
        'items'
    ).order_by('-created_at')

    # ==========================================
    # FILTERS
    # ==========================================

    customer_filter = request.GET.get('customer', '').strip()
    status_filter   = request.GET.get('status', '').strip()
    payment_filter  = request.GET.get('payment_status', '').strip()
    sort_filter     = request.GET.get('sort', '').strip()
    search          = request.GET.get('search', '').strip()

    if customer_filter:
        orders = orders.filter(customer_id=customer_filter)

    if status_filter:
        orders = orders.filter(order_status=status_filter)

    if payment_filter:
        orders = orders.filter(payment_status=payment_filter)

    if search:
        orders = orders.filter(
            Q(order_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(transaction_id__icontains=search)
        )

    # ==========================================
    # SORTING
    # ==========================================

    if sort_filter == 'asc':
        orders = orders.order_by('created_at')

    elif sort_filter == 'desc':
        orders = orders.order_by('-created_at')

    elif sort_filter == 'last_7':
        orders = orders.filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        )

    elif sort_filter == 'last_month':
        orders = orders.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        )

    # ==========================================
    # EXPORT DATA (EXCEL FILE)
    # ==========================================

    if request.GET.get('export') == '1':

        export_orders = orders.select_related(
            'customer', 'vendor'
        ).prefetch_related('items')

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Admin Orders"

        headers = [
            'Order ID',
            'Order Date',
            'Customer Name',
            'Transaction ID',
            'Total Amount',
            'Payment Status',
            'Order Status',
        ]

        worksheet.append(headers)

        for order in export_orders:
            worksheet.append([
                order.order_number,

                order.created_at.strftime('%d-%m-%Y')
                if order.created_at else '',

                order.customer.full_name
                if order.customer else 'Guest',

                order.transaction_id or '',

                float(order.total_amount or 0),

                order.get_payment_status_display(),

                order.get_order_status_display(),
            ])

        # Header styling
        from openpyxl.styles import Font, PatternFill, Alignment

        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                start_color="4472C4",
                end_color="4472C4",
                fill_type="solid"
            )
            cell.alignment = Alignment(horizontal="center")

        # Column widths
        column_widths = {
            'A': 22,
            'B': 18,
            'C': 25,
            'D': 25,
            'E': 18,
            'F': 18,
            'G': 18,
        }

        for column, width in column_widths.items():
            worksheet.column_dimensions[column].width = width

        worksheet.freeze_panes = 'A2'
        worksheet.auto_filter.ref = worksheet.dimensions

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="Admin_Orders.xlsx"'
        )

        workbook.save(response)

        return response

    # ==========================================
    # ADMIN ORDER STATISTICS
    # ==========================================

    base_qs = Order_db.objects.filter(
        order_type='admin'
    )

    total_orders = base_qs.count()

    completed_orders = base_qs.filter(
        order_status='delivered'
    ).count()

    pending_orders = base_qs.filter(
        order_status='pending'
    ).count()

    total_revenue = base_qs.filter(
        payment_status='paid'
    ).aggregate(
        s=Sum('total_amount')
    )['s'] or 0

    # ==========================================
    # ADMIN CUSTOMERS ONLY
    # ==========================================

    customers = Customer_db.objects.filter(
        orders__order_type='admin'
    ).distinct().order_by('full_name')

    # ==========================================
    # CONTEXT
    # ==========================================

    return render(request, 'superadmin/sp_sales.html', {

        'orders': orders,
        'customers': customers,

        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'total_revenue': total_revenue,

        'selected_customer': customer_filter,
        'selected_status': status_filter,
        'selected_payment': payment_filter,

        'sort': sort_filter,
        'search': search,

        'order_statuses': Order_db.ORDER_STATUS_CHOICES,
        'payment_statuses': Order_db.PAYMENT_STATUS_CHOICES,

        'is_admin': True,
    })

 
#  -----------------vendor orders------------------------

@login_required(login_url='superadmin_login')
def vendor_orders(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # ==========================================
    # VENDOR ORDERS ONLY
    # ==========================================

    orders = Order_db.objects.filter(
        order_type='vendor'
    ).select_related(
        'customer', 'vendor', 'vendor__plan'
    ).prefetch_related(
        'items'
    ).order_by('-created_at')

    # ==========================================
    # FILTERS
    # ==========================================

    vendor_filter   = request.GET.get('vendor', '').strip()
    status_filter   = request.GET.get('status', '').strip()
    payment_filter  = request.GET.get('payment_status', '').strip()
    sort_filter     = request.GET.get('sort', '').strip()
    search          = request.GET.get('search', '').strip()

    if vendor_filter:
        orders = orders.filter(vendor_id=vendor_filter)

    if status_filter:
        orders = orders.filter(order_status=status_filter)

    if payment_filter:
        orders = orders.filter(payment_status=payment_filter)

    if search:
        orders = orders.filter(
            Q(order_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(transaction_id__icontains=search)
        )

    # ==========================================
    # SORTING
    # ==========================================

    if sort_filter == 'asc':
        orders = orders.order_by('created_at')

    elif sort_filter == 'desc':
        orders = orders.order_by('-created_at')

    elif sort_filter == 'last_7':
        orders = orders.filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        )

    elif sort_filter == 'last_month':
        orders = orders.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        )

    # ==========================================
    # EXPORT DATA (EXCEL FILE)
    # ==========================================

    if request.GET.get('export') == '1':

        export_orders = orders.select_related(
            'customer', 'vendor'
        ).prefetch_related('items')

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Vendor Orders"

        headers = [
            'Order ID',
            'Order Date',
            'Vendor Name',
            'Customer Name',
            'Transaction ID',
            'Total Amount',
            'Payment Status',
            'Order Status',
        ]

        worksheet.append(headers)

        for order in export_orders:
            worksheet.append([
                order.order_number,

                order.created_at.strftime('%d-%m-%Y')
                if order.created_at else '',

                order.vendor.name if order.vendor else '',

                order.customer.full_name
                if order.customer else 'Guest',

                order.transaction_id or '',

                float(order.total_amount or 0),

                order.get_payment_status_display(),

                order.get_order_status_display(),
            ])

        # Header styling
        from openpyxl.styles import Font, PatternFill, Alignment

        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                start_color="4472C4",
                end_color="4472C4",
                fill_type="solid"
            )
            cell.alignment = Alignment(horizontal="center")

        # Column widths
        column_widths = {
            'A': 22,
            'B': 18,
            'C': 25,
            'D': 25,
            'E': 25,
            'F': 18,
            'G': 18,
            'H': 18,
        }

        for column, width in column_widths.items():
            worksheet.column_dimensions[column].width = width

        worksheet.freeze_panes = 'A2'
        worksheet.auto_filter.ref = worksheet.dimensions

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="Vendor_Orders.xlsx"'
        )

        workbook.save(response)

        return response

    # ==========================================
    # VENDOR ORDER STATISTICS
    # ==========================================

    base_qs = Order_db.objects.filter(
        order_type='vendor'
    )

    total_orders = base_qs.count()

    completed_orders = base_qs.filter(
        order_status='delivered'
    ).count()

    pending_orders = base_qs.filter(
        order_status='pending'
    ).count()

    total_revenue = base_qs.filter(
        payment_status='paid'
    ).aggregate(
        s=Sum('total_amount')
    )['s'] or 0

    # ==========================================
    # VENDORS WITH VENDOR ORDERS ONLY
    # ==========================================

    vendors = Vendor_db.objects.filter(
        orders__order_type='vendor'
    ).distinct().order_by('name')

    # ==========================================
    # CONTEXT
    # ==========================================

    return render(request, 'superadmin/vendor_orders.html', {

        'orders': orders,
        'vendors': vendors,

        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'total_revenue': total_revenue,

        'selected_vendor': vendor_filter,
        'selected_status': status_filter,
        'selected_payment': payment_filter,

        'sort': sort_filter,
        'search': search,

        'order_statuses': Order_db.ORDER_STATUS_CHOICES,
        'payment_statuses': Order_db.PAYMENT_STATUS_CHOICES,

        'is_admin': False,
    })


@login_required(login_url='superadmin_login')
def order_detail(request, id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    order = get_object_or_404(
        Order_db.objects.select_related(
            'customer', 'vendor', 'coupon', 'gift_card'
        ),
        id=id
    )

    items = order.items.select_related(
        'product', 'vendor'
    ).prefetch_related(
        'cancellation_requests'
    )

    cancellation_requests = OrderCancellationRequest_db.objects.filter(
        order_item__order=order
    ).select_related(
        'order_item', 'reviewed_by'
    ).order_by('-requested_at')

    status_history = order.status_history.select_related(
        'changed_by'
    ).order_by('-changed_at')

    context = {
        'order': order,
        'items': items,
        'status_history': status_history,
        'cancellation_requests': cancellation_requests,
        'is_admin': order.order_type != 'vendor',
    }

    # Legacy mixed orders
    if order.order_type == 'mixed':
        context['admin_items_total'] = order.get_admin_items_total()
        context['vendor_items_total'] = order.get_vendor_items_total()
        context['vendors_involved'] = order.get_vendors()

    return render(
        request,
        'superadmin/order_detail.html',
        context
    )

@login_required(login_url='superadmin_login')
def refund_orders(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    order_type = request.GET.get('order_type', 'all')

    refunds = []

    # ---------------------------------
    # ADMIN PRODUCT REFUND REQUESTS
    # ---------------------------------
    if order_type in ['all', 'admin']:

        admin_requests = OrderRefundRequest_db.objects.filter(
            vendor__isnull=True,
            refund_requested=True
        ).select_related(
            'order',
            'order__customer'
        ).prefetch_related(
            'order__items__product'
        ).order_by('-requested_at')

        for refund in admin_requests:

            order = refund.order

            admin_items = [
                item for item in order.items.all()
                if item.product
                and item.product.added_by_admin
            ]

            refunds.append({
                'id': refund.id,
                'source': 'order_refund',
                'order': order,
                'customer': order.customer,
                'vendor': None,
                'product_name': ', '.join(
                    item.product_name for item in admin_items
                ) or 'Admin Products',
                'quantity': sum(
                    item.quantity for item in admin_items
                ),
                'refund_amount': refund.refund_amount,
                'request_status': refund.request_status,
                'refund_status': refund.refund_status,
                'requested_at': refund.requested_at,
                'refund_date': refund.refund_date,
                'display_status': (
                    'Not Issued'
                    if refund.request_status == 'rejected'
                    else refund.refund_status.title()
                ),
            })

    
    # ---------------------------------
    # VENDOR PRODUCT REFUND REQUESTS
    # ---------------------------------
    if order_type in ['all', 'vendor']:

        vendor_requests = OrderRefundRequest_db.objects.filter(
            vendor__isnull=False,
            refund_requested=True
        ).filter(
            Q(sales_return__isnull=False) |
            Q(
                sales_return__isnull=True,
                request_status__in=['accepted', 'rejected']
            )
        ).select_related(
            'order',
            'order__customer',
            'vendor',
            'sales_return'
        ).prefetch_related(
            'order__items__product',
            'sales_return__items'
        ).order_by('-requested_at')

        for refund in vendor_requests:

            # PRODUCT RETURN REFUND
            if refund.sales_return_id:

                returned_items = refund.sales_return.items.all()

                product_names = [
                    item.product_name
                    for item in returned_items
                    if item.product_name
                ]

                quantity = sum(
                    item.quantity for item in returned_items
                )

                product_name = ', '.join(product_names) or 'Returned Products'

            # NORMAL VENDOR PRODUCT REFUND
            else:

                vendor_items = [
                    item for item in refund.order.items.all()
                    if item.vendor_id == refund.vendor_id
                    and item.product
                    and not item.product.added_by_admin
                ]

                quantity = sum(
                    item.quantity for item in vendor_items
                )

                product_name = ', '.join(
                    item.product_name for item in vendor_items
                ) or 'Vendor Products'

            refunds.append({
                'id': refund.id,
                'source': 'order_refund',
                'order': refund.order,
                'customer': refund.order.customer,
                'vendor': refund.vendor,
                'sales_return': refund.sales_return,

                'product_name': product_name,
                'quantity': quantity,

                'refund_amount': refund.refund_amount,
                'request_status': refund.request_status,
                'refund_status': refund.refund_status,
                'requested_at': refund.requested_at,
                'refund_date': refund.refund_date,

                'display_status': (
                    'Not Issued'
                    if refund.request_status == 'rejected'
                    else refund.refund_status.title()
                ),
            })

    # ---------------------------------
    # CANCELLATION REFUND REQUESTS
    # ---------------------------------
    if order_type in ['all', 'admin', 'vendor']:

        cancellation_requests = OrderCancellationRequest_db.objects.filter(
            refund_requested=True
        ).select_related(
            'order_item',
            'order_item__order',
            'order_item__order__customer',
            'order_item__product',
            'order_item__vendor'
        ).order_by('-requested_at')

        for refund in cancellation_requests:

            item = refund.order_item
            order = item.order
            product = item.product

            # Admin / Vendor product filtering
            is_admin_product = (
                product and product.added_by_admin
            )

            if order_type == 'admin' and not is_admin_product:
                continue

            if order_type == 'vendor' and is_admin_product:
                continue

            refunds.append({
                'id': refund.id,
                'source': 'cancellation',
                'order': order,
                'customer': order.customer,
                'vendor': item.vendor,
                'product_name': item.product_name,
                'quantity': item.quantity,
                'refund_amount': refund.refund_amount,
                'request_status': refund.request_status,
                'refund_status': refund.refund_status,
                'display_status': (
                    'Not Issued'
                    if refund.refund_status == 'not_required'
                    else refund.refund_status.title()
                ),
                'requested_at': refund.requested_at,
                'refund_date': refund.refund_date,
            })
        # ---------------------------------
    # REFUND SUMMARY COUNTS
    # ---------------------------------

    total_refunds = len(refunds)

    admin_refunds = sum(
        1 for refund in refunds
        if (
            refund['source'] == 'order_refund'
            and refund['vendor'] is None
        ) or (
            refund['source'] == 'cancellation'
            and refund['vendor'] is None
        )
    )

    vendor_refunds = sum(
        1 for refund in refunds
        if (
            refund['source'] == 'order_refund'
            and refund['vendor'] is not None
        ) or (
            refund['source'] == 'cancellation'
            and refund['vendor'] is not None
        )
    )

    pending_refunds = sum(
        1 for refund in refunds
        if refund['refund_status'] in ['pending', 'processing']
        and refund['request_status'] != 'rejected'
    )
    # ---------------------------------
    # LATEST REQUESTS FIRST
    # ---------------------------------
    refunds.sort(
        key=lambda x: x['requested_at'] or timezone.now(),
        reverse=True
    )

    context = {
        'refunds': refunds,
        'order_type': order_type,

        'total_refunds': total_refunds,
        'admin_refunds': admin_refunds,
        'vendor_refunds': vendor_refunds,
        'pending_refunds': pending_refunds,
    }

    return render(
        request,
        'superadmin/refund_orders.html',
        context
    )

#cancelation order


@login_required(login_url='superadmin_login')
@require_POST
def review_order_cancellation(request, request_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    action = request.POST.get('action', '').strip()
    review_note = request.POST.get('review_note', '').strip()

    if action not in ['accepted', 'rejected']:
        messages.error(request, 'Invalid cancellation action.')
        return redirect('sales_list')

    with transaction.atomic():

        cancellation = get_object_or_404(
            OrderCancellationRequest_db.objects.select_for_update().select_related(
                'order_item__order'
            ),
            id=request_id
        )

        order = cancellation.order_item.order

        if cancellation.request_status != 'pending':
            messages.error(request, 'This request has already been reviewed.')
            return redirect('order_detail', id=order.id)

        if action == 'accepted':

            if order.order_status not in [
                'pending', 'confirmed', 'processing', 'shipped'
            ]:
                messages.error(
                    request,
                    'This order cannot be cancelled at its current status.'
                )
                return redirect('order_detail', id=order.id)

            cancellation.request_status = 'accepted'
            cancellation.refund_requested = False
            cancellation.refund_status = 'not_required'
            cancellation.refund_amount = None

        else:
            cancellation.request_status = 'rejected'

        cancellation.reviewed_by = request.user
        cancellation.review_note = review_note
        cancellation.reviewed_at = timezone.now()
        cancellation.save()

        # Check after saving the current accepted request.
        if action == 'accepted':

            all_items = order.items.all()

            all_cancelled = all(
                item.cancellation_requests.filter(
                    request_status='accepted'
                ).exists()
                for item in all_items
            )

            if all_cancelled:
                old_status = order.order_status
                order.order_status = 'cancelled'
                order.cancelled_at = timezone.now()

                order.save(update_fields=[
                    'order_status',
                    'cancelled_at',
                    'updated_at'
                ])

                OrderStatusHistory_db.objects.create(
                    order=order,
                    old_status=old_status,
                    new_status='cancelled',
                    changed_by=request.user,
                    note='All product cancellation requests accepted.'
                )

    messages.success(request, f'Cancellation request {action}.')
    return redirect('order_detail', id=order.id)

@login_required(login_url='superadmin_login')
@require_POST
def send_cancellation_refund_request(request, request_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    with transaction.atomic():
        cancellation = get_object_or_404(
            OrderCancellationRequest_db.objects.select_for_update().select_related(
                'order_item__order'
            ),
            id=request_id
        )

        order = cancellation.order_item.order

        if cancellation.request_status != 'accepted':
            messages.error(request, 'Cancellation request is not accepted.')
            return redirect('order_detail', id=order.id)

        if not (order.is_paid or order.payment_status == 'paid'):
            messages.error(request, 'Refund is not available for unpaid orders.')
            return redirect('order_detail', id=order.id)

        if cancellation.refund_requested:
            messages.warning(request, 'Refund request already submitted.')
            return redirect('order_detail', id=order.id)

        cancellation.refund_requested = True
        cancellation.refund_status = 'pending'
        cancellation.refund_amount = cancellation.order_item.line_total

        cancellation.save(update_fields=[
            'refund_requested',
            'refund_status',
            'refund_amount',
            'updated_at'
        ])

    messages.success(request, 'Refund request submitted successfully.')
    return redirect('order_detail', id=order.id)
#Request-specific refund update
 
@login_required(login_url='superadmin_login')
@require_POST
def update_cancellation_refund(request, request_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    new_status = request.POST.get('refund_status', '').strip()
    transaction_id = request.POST.get('refund_transaction_id', '').strip()
    refund_note = request.POST.get('refund_note', '').strip()

    valid_statuses = ['pending', 'processing', 'completed', 'failed']

    if new_status not in valid_statuses:
        messages.error(request, 'Invalid refund status.')
        return redirect('sales_list')

    with transaction.atomic():

        cancellation = get_object_or_404(
            OrderCancellationRequest_db.objects.select_for_update().select_related(
                'order_item__order'
            ),
            id=request_id
        )

        if cancellation.request_status != 'accepted':
            messages.error(request, 'Accept the cancellation request first.')

        elif cancellation.refund_status == 'not_required':
            messages.error(request, 'This request does not require a refund.')

        elif cancellation.refund_status == 'completed':
            messages.error(request, 'Refund is already completed.')

        else:
            cancellation.refund_status = new_status
            cancellation.refund_transaction_id = transaction_id
            cancellation.refund_note = refund_note

            if new_status == 'completed':
                cancellation.refund_date = timezone.now()

            cancellation.save()

            messages.success(request, 'Refund status updated successfully.')

    return redirect('order_detail', id=cancellation.order_item.order.id)


def create_order_with_items(customer, items_data, **order_kwargs):
    order = Order_db.objects.create(
        customer=customer,
        **order_kwargs
    )  
    for item_data in items_data:
        product = item_data['product']
        quantity = item_data.get('quantity', 1)
        unit_price = item_data.get('unit_price', product.price)
        vendor = None if product.added_by_admin else product.vendor
        OrderItem_db.objects.create(
            order=order,
            product=product,
            vendor=vendor,
            product_name=product.name,
            product_sku=product.sku,
            product_image=product.cover_image.url if product.cover_image else '',
            unit_price=unit_price,
            quantity=quantity,
            discount_amount=item_data.get('discount_amount', Decimal('0.00')),
            tax_amount=item_data.get('tax_amount', Decimal('0.00')),
        )
    order.calculate_order_type()
    order.calculate_commission()
    return order


#------------------sales return-----------------
 
@login_required(login_url='superadmin_login')
def sales_return_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    returns = SalesReturn.objects.select_related(
        'customer', 'order', 'vendor'
    ).prefetch_related('items').filter(
        vendor__isnull=True
    )
    customer_filter = request.GET.get('customer', '').strip()
    status_filter   = request.GET.get('status', '').strip()
    payment_filter  = request.GET.get('payment_status', '').strip()
    sort_filter     = request.GET.get('sort', '').strip()
    search          = request.GET.get('search', '').strip()
    if customer_filter:
        returns = returns.filter(customer_id=customer_filter)
    if status_filter in ['pending', 'received']:
        returns = returns.filter(return_status=status_filter)
    if payment_filter in ['paid', 'unpaid', 'overdue']:
        returns = returns.filter(payment_status=payment_filter)
    if search:
        returns = returns.filter(
            Q(return_number__icontains=search) |
            Q(reference__icontains=search)     |
            Q(customer__full_name__icontains=search)
        )
    if sort_filter == 'asc':
        returns = returns.order_by('date', 'created_at')
    elif sort_filter == 'desc':
        returns = returns.order_by('-date', '-created_at')
    elif sort_filter == 'last_7':
        returns = returns.filter(date__gte=timezone.now().date() - timedelta(days=7))
    elif sort_filter == 'last_month':
        returns = returns.filter(date__gte=timezone.now().date() - timedelta(days=30))
    base_qs = SalesReturn.objects.filter(vendor__isnull=True)

    total_returns = base_qs.count()

    received_count = base_qs.filter(
        return_status='received'
    ).count()

    pending_count = base_qs.filter(
        return_status='pending'
    ).count()

    total_value = base_qs.aggregate(
        s=Sum('grand_total')
    )['s'] or 0
    customers = Customer_db.objects.filter(is_active=True).order_by('full_name')
    products  = Product.objects.filter(status='active').order_by('name')
    return render(request, 'superadmin/sales_return.html', {
        'returns':           returns,
        'customers':         customers,
        'products':          products,
        'total_returns':     total_returns,
        'received_count':    received_count,
        'pending_count':     pending_count,
        'total_value':       total_value,
        'selected_customer': customer_filter,
        'selected_status':   status_filter,
        'selected_payment':  payment_filter,
        'sort':              sort_filter,
        'search':            search,
        'show_vendor': False,
        'status_choices': SalesReturn.RETURN_STATUS_CHOICES,
    })
 

@login_required(login_url='superadmin_login')
def admin_vendor_sales_returns(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    returns = SalesReturn.objects.select_related(
        'customer',
        'order',
        'vendor'
    ).prefetch_related(
        'items'
    ).filter(
        vendor__isnull=False
    )

    # FILTERS
    customer_filter = request.GET.get('customer', '').strip()
    status_filter = request.GET.get('status', '').strip()
    payment_filter = request.GET.get('payment_status', '').strip()
    sort_filter = request.GET.get('sort', '').strip()
    search = request.GET.get('search', '').strip()

    if customer_filter:
        returns = returns.filter(customer_id=customer_filter)

    if status_filter in ['pending', 'received']:
        returns = returns.filter(return_status=status_filter)

    if payment_filter in ['paid', 'unpaid', 'overdue']:
        returns = returns.filter(payment_status=payment_filter)

    if search:
        returns = returns.filter(
            Q(return_number__icontains=search) |
            Q(reference__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(vendor__shop_name__icontains=search)
        )

    # SORTING
    if sort_filter == 'asc':
        returns = returns.order_by('date', 'created_at')

    elif sort_filter == 'desc':
        returns = returns.order_by('-date', '-created_at')

    elif sort_filter == 'last_7':
        returns = returns.filter(
            date__gte=timezone.now().date() - timedelta(days=7)
        )

    elif sort_filter == 'last_month':
        returns = returns.filter(
            date__gte=timezone.now().date() - timedelta(days=30)
        )

    # VENDOR RETURN STATISTICS
    base_qs = SalesReturn.objects.filter(
        vendor__isnull=False
    )

    total_returns = base_qs.count()

    received_count = base_qs.filter(
        return_status='received'
    ).count()

    pending_count = base_qs.filter(
        return_status='pending'
    ).count()

    total_value = base_qs.aggregate(
        s=Sum('grand_total')
    )['s'] or 0

    customers = Customer_db.objects.filter(
        is_active=True
    ).order_by('full_name')

    vendors = Vendor_db.objects.all().order_by('shop_name')

    return render(request, 'superadmin/sales_return.html', {
            'returns': returns,
            'customers': customers,
            'vendors': vendors,
            'total_returns': total_returns,
            'received_count': received_count,
            'pending_count': pending_count,
            'total_value': total_value,
            'selected_customer': customer_filter,
            'selected_status': status_filter,
            'selected_payment': payment_filter,
            'sort': sort_filter,
            'search': search,
            'show_vendor': True,
            'status_choices': SalesReturn.RETURN_STATUS_CHOICES,
        }
    )

# @login_required(login_url='superadmin_login')
# @require_POST
# def add_sales_return(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     try:
#         customer_id = request.POST.get('customer_id') or None
#         date        = request.POST.get('date', '')
#         reference   = request.POST.get('reference', '').strip()
#         order_tax   = Decimal(request.POST.get('order_tax', '0') or '0')
#         discount    = Decimal(request.POST.get('discount', '0') or '0')
#         shipping    = Decimal(request.POST.get('shipping', '0') or '0')
#         status      = request.POST.get('return_status', 'pending')
#         paid_amount = Decimal(request.POST.get('paid_amount', '0') or '0')
#         note        = request.POST.get('note', '').strip()
#         if not date:
#             messages.error(request, 'Date is required.')
#             return redirect('sales_return_list')
#         customer = Customer_db.objects.filter(id=customer_id).first() if customer_id else None
#         sales_return = SalesReturn.objects.create(
#             customer       = customer,
#             date           = date,
#             reference      = reference,
#             order_tax      = order_tax,
#             discount       = discount,
#             shipping       = shipping,
#             return_status  = status if status in ['pending', 'received'] else 'pending',
#             paid_amount    = paid_amount,
#             created_by     = request.user,
#             note           = note,
#         )
#         product_ids  = request.POST.getlist('product_id[]')
#         unit_prices  = request.POST.getlist('unit_price[]')
#         quantities   = request.POST.getlist('quantity[]')
#         discounts    = request.POST.getlist('item_discount[]')
#         taxes        = request.POST.getlist('tax_percent[]')
#         for i, product_id in enumerate(product_ids):
#             if not product_id:
#                 continue
#             product = Product.objects.filter(id=product_id).first()
#             if not product:
#                 continue
#             try:
#                 SalesReturnItem.objects.create(
#                     sales_return    = sales_return,
#                     product         = product,
#                     product_name    = product.name,
#                     product_image   = product.cover_image.url if product.cover_image else '',
#                     unit_price      = Decimal(unit_prices[i] or '0'),
#                     stock           = product.stock,
#                     quantity        = int(quantities[i] or 1),
#                     discount_amount = Decimal(discounts[i] or '0'),
#                     tax_percent     = Decimal(taxes[i] or '0'),
#                 )
#             except (InvalidOperation, IndexError):
#                 continue
#         sales_return.recalculate_totals()
#         if sales_return.due_amount <= 0:
#             pay_status = 'paid'
#         elif sales_return.paid_amount == 0:
#             pay_status = 'unpaid'
#         else:
#             pay_status = 'overdue'
#         SalesReturn.objects.filter(pk=sales_return.pk).update(payment_status=pay_status)
#         messages.success(request, f'Sales return {sales_return.return_number} created successfully.')
#     except Exception as e:
#         messages.error(request, f'Error creating sales return: {e}')
#     return redirect('sales_return_list')
 

 
# @login_required(login_url='superadmin_login')
# @require_POST
# def edit_sales_return(request, pk):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     sales_return = get_object_or_404(SalesReturn, pk=pk)
#     try:
#         customer_id = request.POST.get('customer_id') or None
#         date        = request.POST.get('date', '')
#         reference   = request.POST.get('reference', '').strip()
#         order_tax   = Decimal(request.POST.get('order_tax', '0') or '0')
#         discount    = Decimal(request.POST.get('discount', '0') or '0')
#         shipping    = Decimal(request.POST.get('shipping', '0') or '0')
#         status      = request.POST.get('return_status', sales_return.return_status)
#         paid_amount = Decimal(request.POST.get('paid_amount', '0') or '0')
#         note        = request.POST.get('note', '').strip()
#         sales_return.customer      = Customer_db.objects.filter(id=customer_id).first() if customer_id else sales_return.customer
#         sales_return.date          = date or sales_return.date
#         sales_return.reference     = reference
#         sales_return.order_tax     = order_tax
#         sales_return.discount      = discount
#         sales_return.shipping      = shipping
#         sales_return.return_status = status if status in ['pending', 'received'] else sales_return.return_status
#         sales_return.paid_amount   = paid_amount
#         sales_return.note          = note
#         sales_return.save()
#         sales_return.items.all().delete()
#         product_ids = request.POST.getlist('product_id[]')
#         unit_prices = request.POST.getlist('unit_price[]')
#         quantities  = request.POST.getlist('quantity[]')
#         discounts   = request.POST.getlist('item_discount[]')
#         taxes       = request.POST.getlist('tax_percent[]')
#         for i, product_id in enumerate(product_ids):
#             if not product_id:
#                 continue
#             product = Product.objects.filter(id=product_id).first()
#             if not product:
#                 continue
#             try:
#                 SalesReturnItem.objects.create(
#                     sales_return    = sales_return,
#                     product         = product,
#                     product_name    = product.name,
#                     product_image   = product.cover_image.url if product.cover_image else '',
#                     unit_price      = Decimal(unit_prices[i] or '0'),
#                     stock           = product.stock,
#                     quantity        = int(quantities[i] or 1),
#                     discount_amount = Decimal(discounts[i] or '0'),
#                     tax_percent     = Decimal(taxes[i] or '0'),
#                 )
#             except (InvalidOperation, IndexError):
#                 continue
#         sales_return.recalculate_totals()
#         sales_return.refresh_from_db()
#         if sales_return.due_amount <= 0:
#             pay_status = 'paid'
#         elif sales_return.paid_amount == 0:
#             pay_status = 'unpaid'
#         else:
#             pay_status = 'overdue'
#         SalesReturn.objects.filter(pk=sales_return.pk).update(payment_status=pay_status)
#         messages.success(request, f'Sales return {sales_return.return_number} updated successfully.')
#     except Exception as e:
#         messages.error(request, f'Error updating sales return: {e}')
#     return redirect('sales_return_list')
 
 
# @login_required(login_url='superadmin_login')
# @require_POST
# def delete_sales_return(request, pk):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     sales_return = get_object_or_404(SalesReturn, pk=pk)
#     ref = sales_return.return_number
#     sales_return.delete()
#     messages.success(request, f'Sales return {ref} deleted successfully.')
#     return redirect('sales_return_list')
 
@login_required(login_url='superadmin_login')
def get_sales_return_data(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)

    sr = get_object_or_404(
        SalesReturn.objects.select_related(
            'customer', 'order', 'vendor'
        ).prefetch_related('items'),
        pk=pk
    )

    customer = sr.customer
    order = sr.order

    items = [
        {
            'product_id': item.product_id or '',
            'product_name': item.product_name or '',
            'product_image': item.product_image or '',
            'unit_price': str(item.unit_price or 0),
            'quantity': item.quantity or 0,
            'discount': str(item.discount_amount or 0),
            'line_total': str(item.line_total or 0),
        }
        for item in sr.items.all()
    ]

    return JsonResponse({
        'id': sr.pk,
        'return_number': sr.return_number or '',
        'reference': sr.reference or '',
        'order_number': order.order_id if order else '',
        'customer_id': sr.customer_id or '',
        'customer_name': getattr(customer, 'full_name', '') if customer else '',
        'customer_phone': (
            getattr(customer, 'phone', '') or
            getattr(customer, 'phone_number', '')
        ) if customer else '',
        'customer_email': getattr(customer, 'email', '') if customer else '',
        'date': sr.date.strftime('%d-%m-%Y') if sr.date else '',
        'return_reason': sr.return_reason or '',
        'admin_note': sr.admin_note or '',
        'order_tax': str(sr.order_tax or 0),
        'discount': str(sr.discount or 0),
        'shipping': str(sr.shipping or 0),
        'subtotal': str(sr.subtotal or 0),
        'grand_total': str(sr.grand_total or 0),
        'paid_amount': str(sr.paid_amount or 0),
        'due_amount': str(sr.due_amount or 0),
        'return_status': sr.return_status or '',
        'payment_status': sr.payment_status or '',
        'items': items,
    })

@login_required(login_url='superadmin_login')
@require_POST
def update_sales_return_status(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    sales_return = get_object_or_404(
        SalesReturn,
        pk=pk,
        vendor__isnull=True
    )

    new_status = request.POST.get('return_status', '').strip()
    admin_note = request.POST.get('admin_note', '').strip()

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
            f"Cannot change status from {current_status.title()} to {new_status.title()}."
        )
        return redirect('sales_return_list')

    sales_return.return_status = new_status
    sales_return.admin_note = admin_note

    sales_return.save(update_fields=[
        'return_status',
        'admin_note',
        'updated_at'
    ])

    messages.success(request, "Return status updated successfully.")

    return redirect('sales_return_list')
# @login_required(login_url='superadmin_login')
# def get_sales_return_data(request, pk):
#     sr = get_object_or_404(SalesReturn, pk=pk)
#     items = [
#         {
#             'product_id':    item.product_id or '',
#             'product_name':  item.product_name,
#             'product_image': item.product_image,
#             'unit_price':    str(item.unit_price),
#             'stock':         item.stock,
#             'quantity':      item.quantity,
#             'discount':      str(item.discount_amount),
#             'tax_percent':   str(item.tax_percent),
#             'line_total':    str(item.line_total),
#         }
#         for item in sr.items.all()
#     ]
#     return JsonResponse({
#         'id':             sr.pk,
#         'return_number':  sr.return_number,
#         'reference':      sr.reference,
#         'customer_id':    sr.customer_id or '',
#         'customer_name':  sr.customer.full_name if sr.customer else '',
#         'date':           sr.date.strftime('%Y-%m-%d') if sr.date else '',
#         'order_tax':      str(sr.order_tax),
#         'discount':       str(sr.discount),
#         'shipping':       str(sr.shipping),
#         'subtotal':       str(sr.subtotal),
#         'grand_total':    str(sr.grand_total),
#         'paid_amount':    str(sr.paid_amount),
#         'due_amount':     str(sr.due_amount),
#         'return_status':  sr.return_status,
#         'payment_status': sr.payment_status,
#         'note':           sr.note,
#         'items':          items,
#     })
 
 
@login_required(login_url='superadmin_login')
def get_product_for_return(request):
    q = request.GET.get('q', '').strip()
    if not q:
        return JsonResponse({'products': []})
    products = Product.objects.filter(
        Q(name__icontains=q) | Q(product_id__icontains=q) | Q(sku__icontains=q),
        status='active',
    )[:10]
    data = [
        {
            'id':    p.pk,
            'name':  p.name,
            'price': str(p.price),
            'stock': p.stock,
            'image': p.cover_image.url if p.cover_image else '',
            'sku':   p.sku,
        }
        for p in products
    ]
    return JsonResponse({'products': data})

# ------------------reviews----------------

@login_required(login_url='superadmin_login')
def reviews_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    reviews = Review.objects.select_related('product', 'customer').all()
    status_filter  = request.GET.get('status', '').strip()
    rating_filter  = request.GET.get('rating', '').strip()
    product_filter = request.GET.get('product', '').strip()
    sort_filter    = request.GET.get('sort', '').strip()
    search         = request.GET.get('search', '').strip()
    if status_filter in ['published', 'pending', 'rejected']:
        reviews = reviews.filter(status=status_filter)
    if rating_filter in ['1', '2', '3', '4', '5']:
        reviews = reviews.filter(rating=int(rating_filter))
    if product_filter:
        reviews = reviews.filter(product_id=product_filter)
    if search:
        reviews = reviews.filter(
            Q(reviewer_name__icontains=search)  |
            Q(reviewer_email__icontains=search) |
            Q(title__icontains=search)          |
            Q(body__icontains=search)           |
            Q(product__name__icontains=search)
        )
    if sort_filter == 'asc':
        reviews = reviews.order_by('created_at')
    elif sort_filter == 'rating_high':
        reviews = reviews.order_by('-rating')
    elif sort_filter == 'rating_low':
        reviews = reviews.order_by('rating')
    elif sort_filter == 'last_7':
        reviews = reviews.filter(created_at__gte=timezone.now() - timedelta(days=7))
    elif sort_filter == 'last_month':
        reviews = reviews.filter(created_at__gte=timezone.now() - timedelta(days=30))
    from django.db.models import Avg
    base_qs         = Review.objects.all()
    total_reviews   = base_qs.count()
    published_count = base_qs.filter(status='published').count()
    pending_count   = base_qs.filter(status='pending').count()
    avg_rating      = base_qs.aggregate(a=Avg('rating'))['a'] or 0
    products  = Product.objects.filter(status='active').order_by('name')
    customers = Customer_db.objects.filter(is_active=True).order_by('full_name')
    return render(request, 'superadmin/reviews.html', {
        'reviews':          reviews,
        'products':         products,
        'customers':        customers,
        'total_reviews':    total_reviews,
        'published_count':  published_count,
        'pending_count':    pending_count,
        'avg_rating':       round(avg_rating, 1),
        'selected_status':  status_filter,
        'selected_rating':  rating_filter,
        'selected_product': product_filter,
        'sort':             sort_filter,
        'search':           search,
    })
 
 

@login_required(login_url='superadmin_login')
@require_POST
def add_review(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    product_id     = request.POST.get('product_id') or None
    customer_id    = request.POST.get('customer_id') or None
    reviewer_name  = request.POST.get('reviewer_name', '').strip()
    reviewer_email = request.POST.get('reviewer_email', '').strip()
    rating         = request.POST.get('rating', 5)
    title          = request.POST.get('title', '').strip()
    body           = request.POST.get('body', '').strip()
    status         = request.POST.get('status', 'pending')
    admin_reply    = request.POST.get('admin_reply', '').strip()
    if not product_id:
        messages.error(request, 'Product is required.')
        return redirect('reviews_list')
    product  = Product.objects.filter(id=product_id).first()
    customer = Customer_db.objects.filter(id=customer_id).first() if customer_id else None
    if not product:
        messages.error(request, 'Selected product not found.')
        return redirect('reviews_list')
    try:
        Review.objects.create(
            product        = product,
            customer       = customer,
            reviewer_name  = reviewer_name or (customer.full_name  if customer else 'Anonymous'),
            reviewer_email = reviewer_email or (customer.email     if customer else ''),
            rating         = int(rating),
            title          = title,
            body           = body,
            status         = status if status in ['published', 'pending', 'rejected'] else 'pending',
            admin_reply    = admin_reply,
        )
        messages.success(request, 'Review added successfully.')
    except Exception as e:
        messages.error(request, f'Error adding review: {e}')
    return redirect('reviews_list')
 
 
@login_required(login_url='superadmin_login')
@require_POST
def edit_review(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    review = get_object_or_404(Review, pk=pk)
    try:
        product_id     = request.POST.get('product_id') or None
        customer_id    = request.POST.get('customer_id') or None
        reviewer_name  = request.POST.get('reviewer_name', '').strip()
        reviewer_email = request.POST.get('reviewer_email', '').strip()
        rating         = request.POST.get('rating', review.rating)
        title          = request.POST.get('title', '').strip()
        body           = request.POST.get('body', '').strip()
        status         = request.POST.get('status', review.status)
        admin_reply    = request.POST.get('admin_reply', '').strip()
        product  = Product.objects.filter(id=product_id).first() if product_id else review.product
        customer = Customer_db.objects.filter(id=customer_id).first() if customer_id else review.customer
        review.product        = product
        review.customer       = customer
        review.reviewer_name  = reviewer_name
        review.reviewer_email = reviewer_email
        review.rating         = int(rating)
        review.title          = title
        review.body           = body
        review.status         = status if status in ['published', 'pending', 'rejected'] else review.status
        review.admin_reply    = admin_reply
        review.save()
        messages.success(request, 'Review updated successfully.')
    except Exception as e:
        messages.error(request, f'Error updating review: {e}')
    return redirect('reviews_list')
 
 

@login_required(login_url='superadmin_login')
@require_POST
def delete_review(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    review = get_object_or_404(Review, pk=pk)
    try:
        review.delete()
        messages.success(request, 'Review deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting review: {e}')
    return redirect('reviews_list')
 
 
@login_required(login_url='superadmin_login')
@require_POST
def bulk_review_action(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    action = request.POST.get('bulk_action', '').strip()
    ids    = request.POST.getlist('review_ids[]')
    if not ids:
        messages.error(request, 'No reviews selected.')
        return redirect('reviews_list')
    qs = Review.objects.filter(pk__in=ids)
    if action == 'publish':
        qs.update(status='published')
        messages.success(request, f'{qs.count()} review(s) published.')
    elif action == 'reject':
        qs.update(status='rejected')
        messages.success(request, f'{qs.count()} review(s) rejected.')
    elif action == 'delete':
        count = qs.count()
        qs.delete()
        messages.success(request, f'{count} review(s) deleted.')
    else:
        messages.error(request, 'Invalid action.')
 
    return redirect('reviews_list')
 
 
@login_required(login_url='superadmin_login')
def get_review_data(request, pk):
    review = get_object_or_404(Review, pk=pk)
    return JsonResponse({
        'id':             review.pk,
        'product_id':     review.product_id,
        'product_name':   review.product.name,
        'customer_id':    review.customer_id or '',
        'customer_name':  review.customer.full_name if review.customer else '',
        'reviewer_name':  review.reviewer_name,
        'reviewer_email': review.reviewer_email,
        'rating':         review.rating,
        'title':          review.title,
        'body':           review.body,
        'status':         review.status,
        'admin_reply':    review.admin_reply,
        'created_at':     review.created_at.strftime('%d %b %Y, %I:%M %p'),
    })
 
 
@login_required(login_url='superadmin_login')
def review_detail(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    review = get_object_or_404(Review, pk=pk)
    return render(request, 'superadmin/review_detail.html', {'review': review})


@login_required(login_url='superadmin_login')
def ajax_subcategories(request):
    category_id = request.GET.get('category_id')
    if not category_id:
        return JsonResponse({'subcategories': []})
    subs = SubCategory_db.objects.filter(
        category_id=category_id, is_active=True
    ).order_by('name').values('id', 'name')
    return JsonResponse({'subcategories': list(subs)})

@login_required(login_url='superadmin_login')
@require_POST
def update_order_status(request, id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    new_status = request.POST.get('order_status', '').strip()
    note = request.POST.get('note', '').strip()

    valid_statuses = [s[0] for s in Order_db.ORDER_STATUS_CHOICES]

    if new_status not in valid_statuses:
        messages.error(request, 'Invalid status selected.')
        return redirect('order_detail', id=id)

    # Cancellation must go through product cancellation requests
    if new_status == 'cancelled':
        messages.error(
            request,
            'Please review the product cancellation requests instead of cancelling the entire order.'
        )
        return redirect('order_detail', id=id)

    with transaction.atomic():

        order = get_object_or_404(
            Order_db.objects.select_for_update(),
            id=id
        )

        old_status = order.order_status

        if new_status == old_status:
            messages.info(
                request,
                'No change — same status was selected.'
            )
            return redirect('order_detail', id=id)
        if new_status == 'delivered' and order.shipping_status != 'delivered':
            messages.error(
                request,
                'Please complete the shipping process before marking the order as delivered.'
            )
            return redirect('order_detail', id=id)
        # Record order status history
        OrderStatusHistory_db.objects.create(
            order=order,
            old_status=old_status,
            new_status=new_status,
            changed_by=request.user,
            note=note,
        )

        order.order_status = new_status

        # Delivered date
        if new_status == 'delivered' and not order.delivered_at:
            order.delivered_at = timezone.now()

        # Existing COD delivery behavior
        if new_status == 'delivered' and order.payment_method == 'cod':
            order.payment_status = 'paid'
            order.is_paid = True

        order.save()

    messages.success(
        request,
        f'Order status updated to "{order.get_order_status_display()}".'
    )

    return redirect('order_detail', id=id)

@login_required(login_url='superadmin_login')
@require_POST
def update_shipping(request, id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    with transaction.atomic():

        order = get_object_or_404(
            Order_db.objects.select_for_update(),
            id=id
        )

        # Shipping update only after order is shipped
        if order.order_status != 'shipped':
            messages.error(
                request,
                'Shipping details can only be updated after the order is shipped.'
            )
            return redirect('order_detail', id=id)

        new_shipping_status = request.POST.get(
            'shipping_status', ''
        ).strip()

        tracking_number = request.POST.get(
            'tracking_number', ''
        ).strip()

        shipping_carrier = request.POST.get(
            'shipping_carrier', ''
        ).strip()

        valid_shipping_statuses = [
            s[0] for s in Order_db.SHIPPING_STATUS_CHOICES
        ]

        if new_shipping_status not in valid_shipping_statuses:
            messages.error(request, 'Invalid shipping status selected.')
            return redirect('order_detail', id=id)

        old_shipping_status = order.shipping_status

        if (
            new_shipping_status == old_shipping_status
            and tracking_number == order.tracking_number
            and shipping_carrier == order.shipping_carrier
        ):
            messages.info(request, 'No changes were made.')
            return redirect('order_detail', id=id)

        order.shipping_status = new_shipping_status
        order.tracking_number = tracking_number
        order.shipping_carrier = shipping_carrier

        order.save()

    messages.success(
        request,
        f'Shipping information updated to "{order.get_shipping_status_display()}".'
    )

    return redirect('order_detail', id=id)

@login_required(login_url='superadmin_login')
@require_POST
def update_order_refund_status(request, id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    source = request.POST.get('source', 'cancellation')
    action = request.POST.get('action', 'update_refund')

    if source not in ['cancellation', 'order_refund']:
        messages.error(request, 'Invalid refund source.')
        return redirect('refund_orders')

    detail_url = (
        f"{reverse('admin_refund_detail', kwargs={'request_id': id})}"
        f"?source={source}"
    )

    try:
        with transaction.atomic():

            # ---------------------------------
            # 1. GET REFUND REQUEST
            # ---------------------------------

            if source == 'cancellation':

                refund = get_object_or_404(
                    OrderCancellationRequest_db.objects
                    .select_for_update()
                    .select_related('order_item', 'order_item__order'),
                    id=id,
                    refund_requested=True
                )

                order = refund.order_item.order

            else:

                refund = get_object_or_404(
                    OrderRefundRequest_db.objects
                    .select_for_update()
                    .select_related('order', 'vendor', 'sales_return'),
                    id=id,
                    refund_requested=True
                )

                order = refund.order

                if refund.sales_return_id:
                    if refund.sales_return.return_status != 'accepted':
                        messages.error(
                            request,
                            'Product return must be accepted before processing refund.'
                        )
                        return redirect(detail_url)

                if refund.vendor_id and refund.request_status != 'accepted':
                    messages.error(
                        request,
                        'Vendor must accept the refund request first.'
                    )
                    return redirect(detail_url)

            # ---------------------------------
            # 2. ORDER VALIDATION
            # ---------------------------------

            order = Order_db.objects.select_for_update().get(id=order.id)

            if source == 'cancellation' and order.order_status != 'cancelled':
                messages.error(
                    request,
                    'Cancellation refund is available only for cancelled orders.'
                )
                return redirect(detail_url)

            # ---------------------------------
            # 3. ACCEPT REFUND REQUEST
            # ---------------------------------

            if action == 'accept_request':

                if source != 'order_refund':
                    messages.error(request, 'Invalid refund request.')
                    return redirect(detail_url)

                if refund.request_status != 'pending':
                    messages.error(
                        request,
                        'This request is already reviewed.'
                    )
                    return redirect(detail_url)

                refund.request_status = 'accepted'
                refund.save(update_fields=['request_status'])

                messages.success(
                    request,
                    'Refund request accepted successfully.'
                )
                return redirect(detail_url)

            # ---------------------------------
            # 4. DO NOT ISSUE REFUND / REJECT
            # ---------------------------------

            if action == 'do_not_refund':

                note = request.POST.get('refund_note', '').strip()

                if not note:
                    messages.error(
                        request,
                        'Please enter a reason for not issuing the refund.'
                    )
                    return redirect(detail_url)

                if source == 'cancellation':
                    refund.refund_status = 'not_required'
                    refund.refund_note = note

                else:
                    refund.request_status = 'rejected'
                    refund.review_note = note

                refund.save()

                messages.success(
                    request,
                    'Refund request marked as not eligible for refund.'
                )

            # ---------------------------------
            # 5. UPDATE REFUND
            # ---------------------------------

            elif action == 'update_refund':

                if not (order.is_paid or order.payment_status == 'paid'):
                    messages.error(
                        request,
                        'Refund is available only for paid orders.'
                    )
                    return redirect(detail_url)

                if refund.refund_status == 'completed':
                    messages.warning(
                        request,
                        'This refund is already completed.'
                    )
                    return redirect(detail_url)

                if source == 'order_refund' and refund.request_status != 'accepted':
                    messages.error(
                        request,
                        'Please accept the refund request first.'
                    )
                    return redirect(detail_url)

                new_status = request.POST.get('refund_status', '').strip()
                refund_method = request.POST.get('refund_method', '').strip()
                transaction_id = request.POST.get(
                    'refund_transaction_id', ''
                ).strip()
                note = request.POST.get('refund_note', '').strip()

                valid_statuses = [
                    'pending',
                    'processing',
                    'completed',
                    'failed'
                ]

                valid_methods = [
                    'original',
                    'upi',
                    'bank_transfer',
                    'other'
                ]

                if new_status not in valid_statuses:
                    messages.error(request, 'Invalid refund status.')
                    return redirect(detail_url)

                if refund_method not in valid_methods:
                    messages.error(request, 'Select a valid refund method.')
                    return redirect(detail_url)

                # Save request-level refund details
                refund.refund_status = new_status
                refund.refund_transaction_id = transaction_id

                if source == 'cancellation':
                    refund.refund_note = note
                else:
                    refund.review_note = note

                if new_status == 'completed':
                    refund.refund_date = timezone.now()

                refund.save()

                # Save refund method at order level
                order.refund_method = refund_method

                messages.success(
                    request,
                    'Refund details updated successfully.'
                )

            else:
                messages.error(request, 'Invalid refund action.')
                return redirect(detail_url)

            # ---------------------------------
            # 6. UPDATE ORDER-LEVEL REFUND INFO
            # ---------------------------------

            cancellation_refunds = list(
                OrderCancellationRequest_db.objects.filter(
                    order_item__order=order,
                    refund_requested=True
                )
            )

            order_refunds = list(
                OrderRefundRequest_db.objects.filter(
                    order=order,
                    refund_requested=True
                )
            )

            all_refunds = cancellation_refunds + order_refunds

            # Exclude requests where refund was not issued
            active_refunds = [
                r for r in all_refunds
                if not (
                    isinstance(r, OrderCancellationRequest_db)
                    and r.refund_status == 'not_required'
                )
                and not (
                    isinstance(r, OrderRefundRequest_db)
                    and r.request_status == 'rejected'
                )
            ]

            completed_refunds = [
                r for r in active_refunds
                if r.refund_status == 'completed'
            ]

            completed_amount = sum(
                (
                    r.refund_amount or Decimal('0.00')
                    for r in completed_refunds
                ),
                Decimal('0.00')
            )

            statuses = [r.refund_status for r in active_refunds]

            if not statuses:
                order.refund_status = 'not_requested'

            elif all(status == 'completed' for status in statuses):
                order.refund_status = 'completed'

            elif 'processing' in statuses:
                order.refund_status = 'processing'

            elif 'pending' in statuses:
                order.refund_status = 'pending'

            elif 'failed' in statuses:
                order.refund_status = 'failed'

            order.refund_amount = completed_amount

            # Latest completed refund information
            latest_completed = max(
                completed_refunds,
                key=lambda r: (
                    r.refund_date or r.requested_at
                ),
                default=None
            )

            if latest_completed:
                order.refund_date = latest_completed.refund_date
                order.refund_transaction_id = (
                    latest_completed.refund_transaction_id
                )

            # Latest admin refund note
            latest_refund = max(
                all_refunds,
                key=lambda r: (
                    getattr(r, 'reviewed_at', None)
                    or getattr(r, 'updated_at', None)
                    or r.requested_at
                ),
                default=None
            )

            if latest_refund:
                if isinstance(latest_refund, OrderCancellationRequest_db):
                    order.refund_note = latest_refund.refund_note
                else:
                    order.refund_note = latest_refund.review_note

            order.save()

    except Exception as e:
        messages.error(request, f'Refund update failed: {str(e)}')
        return redirect(detail_url)

    return redirect(detail_url)


@login_required(login_url='superadmin_login')
def admin_refund_detail(request, request_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    source = request.GET.get('source', 'cancellation')

    if source == 'order_refund':

        refund = get_object_or_404(
            OrderRefundRequest_db.objects.select_related(
                'order',
                'order__customer',
                'vendor',
                'sales_return',
                'sales_return__customer',
                'sales_return__vendor'
            ).prefetch_related(
                'order__items__product',
                'order__items__vendor',
                'sales_return__items__product'
            ),
            id=request_id,
            refund_requested=True
        )

        order = refund.order

        # ---------------------------------
        # PRODUCT RETURN REFUND
        # ---------------------------------
        if refund.sales_return_id:

            sales_return = refund.sales_return
            items = list(sales_return.items.all())

            context = {
                'refund': refund,
                'order': order,
                'items': items,
                'item': items[0] if items else None,
                'source': source,
                'vendor': refund.vendor,
                'customer': order.customer,
                'sales_return': sales_return,
                'is_order_refund': True,
                'is_sales_return_refund': True,
            }

        # ---------------------------------
        # NORMAL PRODUCT REFUND
        # ---------------------------------
        else:

            if refund.vendor_id is None:
                items = [
                    item for item in order.items.all()
                    if item.product and item.product.added_by_admin
                ]
            else:
                items = [
                    item for item in order.items.all()
                    if item.vendor_id == refund.vendor_id
                    and item.product
                    and not item.product.added_by_admin
                ]

            context = {
                'refund': refund,
                'order': order,
                'items': items,
                'item': items[0] if items else None,
                'source': source,
                'vendor': refund.vendor,
                'customer': order.customer,
                'is_order_refund': True,
                'is_sales_return_refund': False,
            }

    elif source == 'cancellation':

        refund = get_object_or_404(
            OrderCancellationRequest_db.objects.select_related(
                'order_item',
                'order_item__order',
                'order_item__order__customer',
                'order_item__product',
                'order_item__vendor',
                'reviewed_by'
            ),
            id=request_id,
            refund_requested=True
        )

        order = refund.order_item.order

        context = {
            'refund': refund,
            'order': order,
            'item': refund.order_item,
            'items': [refund.order_item],
            'source': source,
            'vendor': refund.order_item.vendor,
            'customer': order.customer,
            'is_order_refund': False,
            'is_sales_return_refund': False,
        }

    else:
        messages.error(request, 'Invalid refund source.')
        return redirect('refund_orders')

    return render(
        request,
        'superadmin/admin_refund_detail.html',
        context
    )

@login_required(login_url='superadmin_login')
def generate_barcode(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    product = get_object_or_404(Product, pk=pk)
    product.regenerate_barcode()
    messages.success(request, f'Barcode generated for {product.name}')
    return redirect('product_detail', pk=pk)

# --------------vendor wallets--------------

@login_required(login_url='superadmin_login')
def vendor_wallet_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    vendors = Vendor_db.objects.select_related('plan', 'wallet').filter(is_active=True).order_by('name')
    for vendor in vendors:
        wallet, _ = VendorWallet.objects.get_or_create(vendor=vendor)
        wallet.recalculate()
    vendors = Vendor_db.objects.select_related('plan', 'wallet').filter(is_active=True).order_by('name')
    search = request.GET.get('search', '').strip()
    if search:
        vendors = vendors.filter(
            Q(name__icontains=search) | Q(email__icontains=search)
        )
    total_earned    = VendorWallet.objects.aggregate(s=Sum('total_earned'))['s'] or 0
    total_withdrawn = VendorWallet.objects.aggregate(s=Sum('total_withdrawn'))['s'] or 0
    total_available = VendorWallet.objects.aggregate(s=Sum('available_balance'))['s'] or 0
    return render(request, 'superadmin/vendor_wallet.html', {
        'vendors':         vendors,
        'search':          search,
        'total_earned':    total_earned,
        'total_withdrawn': total_withdrawn,
        'total_available': total_available,
    })


from decimal import Decimal

@login_required(login_url='superadmin_login')
def vendor_wallet_detail(request, vendor_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    vendor = get_object_or_404(
        Vendor_db.objects.select_related('plan'),
        id=vendor_id
    )

    wallet, _ = VendorWallet.objects.get_or_create(
        vendor=vendor
    )
    # REFRESH WALLET BALANCE
    refresh_vendor_wallet(wallet)

    commission_rate = (
        vendor.plan.commission_rate
        if vendor.plan else Decimal('0.00')
    )

    selected_month = request.GET.get(
        'month',
        timezone.localdate().strftime('%Y-%m')
    )

    try:
        month_date = datetime.strptime(
            selected_month, '%Y-%m'
        ).date()
    except ValueError:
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

    # ALL APPROVED BANNER CHARGES
    all_banner_charges = Banner_db.objects.filter(
        vendor=vendor,
        status='approved',
        payment_status__in=['pending', 'paid'],
        admin_payment_amount__gt=0
    )

    # TOTAL BANNER CHARGES
    total_banner_charges = all_banner_charges.aggregate(
        total=Sum('admin_payment_amount')
    )['total'] or Decimal('0.00')


    # PENDING BANNER CHARGES
    pending_banner_charges = all_banner_charges.filter(
        payment_status='pending'
    ).aggregate(
        total=Sum('admin_payment_amount')
    )['total'] or Decimal('0.00')


    # MONTHLY BANNER CHARGES
    # Based on banner request creation month
    monthly_banner_charges = all_banner_charges.filter(
        created_at__date__gte=month_start,
        created_at__date__lt=next_month
    ).aggregate(
        total=Sum('admin_payment_amount')
    )['total'] or Decimal('0.00')
    all_orders = Order_db.objects.filter(
        vendor=vendor,
        order_type='vendor',
        payment_status='paid',
        order_status='delivered'
    ).select_related('customer').order_by('-delivered_at')

    all_bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        booking_source='vendor',
        booking_status='completed',
        payment_status='paid'
    ).select_related(
        'customer', 'service'
    ).order_by('-updated_at')

    monthly_orders = all_orders.filter(
        delivered_at__date__gte=month_start,
        delivered_at__date__lt=next_month
    )

    monthly_bookings = all_bookings.filter(
        updated_at__date__gte=month_start,
        updated_at__date__lt=next_month
    )

    def calculate_earnings(orders, bookings):

        product_rows = []
        service_rows = []

        product_gross = Decimal('0.00')
        product_commission = Decimal('0.00')
        product_net = Decimal('0.00')
        service_gross = Decimal('0.00')
        service_commission = Decimal('0.00')
        service_net = Decimal('0.00')
        for order in orders:
            gross = order.total_amount or Decimal('0.00')
            fee = order.admin_commission or Decimal('0.00')
            net = order.vendor_amount or Decimal('0.00')
            product_gross += gross
            product_commission += fee
            product_net += net
            product_rows.append({
                'order': order,
                'gross': gross,
                'platform_fee': fee,
                'net': net,
                'date': order.delivered_at or order.updated_at,
            })
        for booking in bookings:
            gross = booking.total_amount or Decimal('0.00')
            fee = booking.admin_commission or Decimal('0.00')
            net = booking.vendor_amount or Decimal('0.00')
            service_gross += gross
            service_commission += fee
            service_net += net
            service_rows.append({
                'booking': booking,
                'gross': gross,
                'platform_fee': fee,
                'net': net,
                'date': booking.updated_at,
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
    # FINAL PAYABLE AFTER BANNER CHARGES
    total_payable_after_charges = (
        total_net_income - total_banner_charges
    )
    total_orders = len(all_data['product_rows'])
    total_bookings = len(all_data['service_rows'])

    total_transactions = total_orders + total_bookings

    monthly_data = calculate_earnings(
        monthly_orders,
        monthly_bookings
    )

    monthly_total_orders = len(monthly_data['product_rows'])
    monthly_total_bookings = len(monthly_data['service_rows'])

    monthly_total_transactions = (
        monthly_total_orders + monthly_total_bookings
    )

    monthly_gross_income = (
        monthly_data['product_gross'] +
        monthly_data['service_gross']
    )

    monthly_total_commission = (
        monthly_data['product_commission'] +
        monthly_data['service_commission']
    )

    monthly_total_net = (
        monthly_data['product_net'] +
        monthly_data['service_net']
    )
    # MONTHLY PAYABLE AFTER BANNER CHARGES
    monthly_payable_after_charges = (
        monthly_total_net - monthly_banner_charges
    )

    payouts = wallet.payouts.select_related(
        'paid_by'
    ).order_by('-paid_at')

    total_withdrawn = payouts.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    total_payout_count = payouts.count()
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

        # MONTHLY TRANSACTION TABLE
        'product_rows': monthly_data['product_rows'],
        'service_rows': monthly_data['service_rows'],

        # MONTHLY SUMMARY
        'monthly_total_orders': monthly_total_orders,
        'monthly_total_bookings': monthly_total_bookings,
        'monthly_total_transactions': monthly_total_transactions,
        'monthly_gross_income': monthly_gross_income,
        'monthly_total_commission': monthly_total_commission,
        'monthly_total_net': monthly_total_net,

        # MONTH FILTER
        'selected_month': selected_month,

        # PAYOUTS
        'payouts': payouts,
        'total_payout_count': total_payout_count,

        'total_banner_charges': total_banner_charges,
        'pending_banner_charges': pending_banner_charges,
        'total_payable_after_charges': total_payable_after_charges,

        'monthly_banner_charges': monthly_banner_charges,
        'monthly_payable_after_charges': monthly_payable_after_charges,
    }

    return render(
        request,
        'superadmin/vendor_wallet_detail.html',
        context
    )


# @login_required(login_url='superadmin_login')
# def vendor_wallet_detail(request, vendor_id):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     vendor = get_object_or_404(Vendor_db, id=vendor_id)
#     wallet, _ = VendorWallet.objects.get_or_create(vendor=vendor)
#     wallet.recalculate()
#     commission_rate = vendor.plan.commission_rate if vendor.plan else 0
#     from decimal import Decimal
#     delivered_orders = Order_db.objects.filter(
#         vendor=vendor,
#         payment_status='paid',
#         order_status='delivered',
#     ).select_related('customer').order_by('-created_at')
#     earnings_rows = []
#     for order in delivered_orders:
#         gross = order.total_amount
#         fee   = (gross * Decimal(str(commission_rate)) / Decimal('100')).quantize(Decimal('0.01'))
#         net   = gross - fee
#         earnings_rows.append({
#             'order':        order,
#             'gross':        gross,
#             'platform_fee': fee,
#             'net':          net,
#             'date':         order.created_at,
#         })
#     payouts = wallet.payouts.all()
#     return render(request, 'superadmin/vendor_wallet_detail.html', {
#         'vendor':          vendor,
#         'wallet':          wallet,
#         'commission_rate': commission_rate,
#         'earnings_rows':   earnings_rows,
#         'payouts':         payouts,
#     })

# -------------------pAYOUT-------------------

def refresh_vendor_wallet(wallet):

    # PRODUCT EARNINGS
    product_earnings = Order_db.objects.filter(
        vendor=wallet.vendor,
        order_type='vendor',
        payment_status='paid',
        order_status='delivered'
    ).aggregate(
        total=Sum('vendor_amount')
    )['total'] or Decimal('0.00')

    # SERVICE EARNINGS
    service_earnings = ServiceBooking_db.objects.filter(
        vendor=wallet.vendor,
        booking_source='vendor',
        booking_status='completed',
        payment_status='paid'
    ).aggregate(
        total=Sum('vendor_amount')
    )['total'] or Decimal('0.00')

    wallet.total_earned = product_earnings + service_earnings

    # TOTAL PAYOUTS
    wallet.total_withdrawn = wallet.payouts.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    # BANNER CHARGES
    banner_charges = Banner_db.objects.filter(
        vendor=wallet.vendor,
        status='approved',
        payment_status__in=['pending', 'paid'],
        admin_payment_amount__gt=0
    ).aggregate(
        total=Sum('admin_payment_amount')
    )['total'] or Decimal('0.00')

    # AVAILABLE BALANCE
    wallet.pending_payout = Decimal('0.00')

    wallet.available_balance = (
        wallet.total_earned
        - wallet.total_withdrawn
        - banner_charges
    )

    wallet.save(update_fields=[
        'total_earned',
        'total_withdrawn',
        'pending_payout',
        'available_balance',
        'updated_at'
    ])

    return wallet

@login_required(login_url='superadmin_login')
@require_POST
def add_payout(request, vendor_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    vendor = get_object_or_404(Vendor_db, id=vendor_id)

    try:
        year = int(request.POST.get('year', 0))
        month = int(request.POST.get('month', 0))
    except (ValueError, TypeError):
        messages.error(request, 'Invalid settlement month.')
        return redirect('vendor_payouts', vendor_id=vendor.id)

    detail_url = 'vendor_payout_month_detail'

    def back_to_month():
        return redirect(
            detail_url,
            vendor_id=vendor.id,
            year=year,
            month=month
        )

    # Validate month
    if month < 1 or month > 12 or year < 2000 or year > 2100:
        messages.error(request, 'Invalid settlement month.')
        return redirect('vendor_payouts', vendor_id=vendor.id)

    # Only allow payout during 1st to 4th of the following month
    today = timezone.localdate()

    if month == 12:
        release_year = year + 1
        release_month = 1
    else:
        release_year = year
        release_month = month + 1

    if (
        today.year != release_year
        or today.month != release_month
        or today.day > 4
    ):
        messages.error(
            request,
            'Payout is allowed only from the 1st to 4th '
            'of the following month.'
        )
        return back_to_month()

    # Mandatory verification
    if request.POST.get('verified_monthly_settlement') != '1':
        messages.error(
            request,
            'Please verify the monthly settlement before payout.'
        )
        return back_to_month()

    method = request.POST.get('method', '').strip()
    transaction_ref = request.POST.get('transaction_ref', '').strip()
    note = request.POST.get('note', '').strip()
    attachment = request.FILES.get('attachment')

    if method not in dict(PayoutHistory.METHOD_CHOICES):
        messages.error(request, 'Please select a valid payment method.')
        return back_to_month()

    if not transaction_ref:
        messages.error(request, 'Transaction reference is required.')
        return back_to_month()

    # Month date range
    month_start = date(year, month, 1)

    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)

    start_dt = timezone.make_aware(
        datetime.combine(month_start, time.min)
    )

    end_dt = timezone.make_aware(
        datetime.combine(next_month, time.min)
    )

    zero = Decimal('0.00')

    try:
        with transaction.atomic():

            wallet, _ = VendorWallet.objects.get_or_create(
                vendor=vendor
            )

            wallet = VendorWallet.objects.select_for_update().get(
                pk=wallet.pk
            )

            # Prevent duplicate payout for the same settlement month
            existing_payout = wallet.payouts.filter(
                settlement_year=year,
                settlement_month=month
            ).exists()

            if existing_payout:
                messages.error(
                    request,
                    'Payout has already been released for this month. '
                    'Only one payout is allowed per month.'
                )
                return back_to_month()

            # PRODUCT ORDERS
            orders = Order_db.objects.filter(
                vendor=vendor,
                order_type='vendor',
                payment_status='paid',
                order_status='delivered',
                created_at__gte=start_dt,
                created_at__lt=end_dt
            )

            product_earnings = (
                orders.aggregate(total=Sum('vendor_amount'))['total']
                or zero
            )

            # SERVICE BOOKINGS
            bookings = ServiceBooking_db.objects.filter(
                vendor=vendor,
                booking_source='vendor',
                booking_status='completed',
                payment_status='paid',
                completed_at__gte=start_dt,
                completed_at__lt=end_dt
            )

            service_earnings = (
                bookings.aggregate(total=Sum('vendor_amount'))['total']
                or zero
            )

            vendor_earnings = product_earnings + service_earnings

            # BANNER CHARGES
            banners = Banner_db.objects.filter(
                vendor=vendor,
                status='approved',
                payment_status__in=['pending', 'paid'],
                admin_payment_amount__gt=0,
                created_at__gte=start_dt,
                created_at__lt=end_dt
            )

            banner_charges = (
                banners.aggregate(
                    total=Sum('admin_payment_amount')
                )['total'] or zero
            )

            # Previous payouts for this month
            total_paid = (
                wallet.payouts.filter(
                    settlement_year=year,
                    settlement_month=month
                ).aggregate(total=Sum('amount'))['total']
                or zero
            )

            # Full monthly payable amount
            full_payable = vendor_earnings - banner_charges - total_paid

            if full_payable <= zero:
                messages.error(
                    request,
                    'No payable amount available for this month.'
                )
                return back_to_month()

            # Validate submitted amount
            try:
                submitted_amount = Decimal(
                    request.POST.get('amount', '').strip()
                )
            except (InvalidOperation, ValueError, TypeError):
                messages.error(request, 'Invalid payout amount.')
                return back_to_month()

            # No partial payout or excess payout
            if submitted_amount != full_payable:
                messages.error(
                    request,
                    f'Only the full monthly payable amount '
                    f'₹{full_payable:.2f} can be released.'
                )
                return back_to_month()

            if submitted_amount <= zero:
                messages.error(request, 'Invalid payout amount.')
                return back_to_month()

            # Validate attachment
            if attachment:
                temp_payout = PayoutHistory(
                    wallet=wallet,
                    amount=submitted_amount,
                    method=method,
                    attachment=attachment
                )

                temp_payout.full_clean(
                    exclude=[
                        'reference',
                        'transaction_ref',
                        'note',
                        'paid_by',
                        'settlement_year',
                        'settlement_month'
                    ]
                )

            # Create one full monthly payout
            payout = PayoutHistory(
                wallet=wallet,
                amount=full_payable,
                method=method,
                transaction_ref=transaction_ref,
                note=note,
                attachment=attachment,
                paid_by=request.user,
                settlement_year=year,
                settlement_month=month
            )

            payout.save()

            messages.success(
                request,
                f'Full monthly payout of ₹{full_payable:.2f} '
                f'released successfully.'
            )

            return back_to_month()

    except ValidationError as e:
        messages.error(request, ' '.join(e.messages))
        return back_to_month()

    except Exception as e:
        messages.error(request, f'Payout failed: {str(e)}')
        return back_to_month()

@login_required(login_url='superadmin_login')
@require_POST
def delete_payout(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    from django.db import transaction

    try:

        with transaction.atomic():

            payout = get_object_or_404(
                PayoutHistory.objects.select_related('wallet'),
                pk=pk
            )

            wallet_id = payout.wallet_id
            vendor_id = payout.wallet.vendor_id
            payout_reference = payout.reference

            # LOCK WALLET
            wallet = VendorWallet.objects.select_for_update().get(
                id=wallet_id
            )

            # GET PAYOUT AGAIN AFTER LOCK
            payout = get_object_or_404(
                PayoutHistory,
                pk=pk,
                wallet=wallet
            )

            # DELETE PAYOUT
            payout.delete()

            # RECALCULATE WALLET BALANCE
            refresh_vendor_wallet(wallet)

        messages.success(
            request,
            f'Payout {payout_reference} deleted successfully.'
        )

    except Exception:

        messages.error(
            request,
            'Unable to delete payout. Please try again.'
        )

        return redirect(
            'vendor_wallet_detail',
            vendor_id=vendor_id
        )

    return redirect(
        'vendor_wallet_detail',
        vendor_id=vendor_id
    )

# @login_required(login_url='superadmin_login')
# @require_POST
# def add_payout(request, vendor_id):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     vendor = get_object_or_404(Vendor_db, id=vendor_id)
#     wallet, _ = VendorWallet.objects.get_or_create(vendor=vendor)
#     wallet.recalculate()
#     from decimal import Decimal, InvalidOperation
#     amount = request.POST.get('amount', '0').strip()
#     method = request.POST.get('method', 'bank_transfer')
#     txn_ref = request.POST.get('transaction_ref', '').strip()
#     note   = request.POST.get('note', '').strip()
#     try:
#         amount = Decimal(amount)
#     except InvalidOperation:
#         messages.error(request, 'Invalid amount.')
#         return redirect('vendor_wallet_detail', vendor_id=vendor_id)
#     if amount <= 0:
#         messages.error(request, 'Amount must be greater than zero.')
#         return redirect('vendor_wallet_detail', vendor_id=vendor_id)
#     if amount > wallet.available_balance:
#         messages.error(request, f'Amount ₹{amount} exceeds available balance ₹{wallet.available_balance}.')
#         return redirect('vendor_wallet_detail', vendor_id=vendor_id)
#     PayoutHistory.objects.create(
#         wallet=wallet,
#         amount=amount,
#         method=method,
#         transaction_ref=txn_ref,
#         note=note,
#         paid_by=request.user,
#     )
#     wallet.recalculate()
#     messages.success(request, f'Payout of ₹{amount} recorded successfully.')
#     return redirect('vendor_wallet_detail', vendor_id=vendor_id)



# @login_required(login_url='superadmin_login')
# @require_POST
# def delete_payout(request, pk):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')

#     payout = get_object_or_404(PayoutHistory, pk=pk)
#     vendor_id = payout.wallet.vendor.id
#     ref = payout.reference
#     payout.delete()
#     payout.wallet.recalculate()
#     messages.success(request, f'Payout {ref} deleted.')
#     return redirect('vendor_wallet_detail', vendor_id=vendor_id)



@login_required(login_url='superadmin_login')
def collections_list(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    collections = Collection_db.objects.prefetch_related('products').select_related('vendor').all()
    status_filter = request.GET.get('status', '').strip()
    sort_filter   = request.GET.get('sort', 'order').strip()
    creator_filter = request.GET.get('creator', '').strip()
    if status_filter and status_filter != 'all':
        collections = collections.filter(status=status_filter)
    if creator_filter == 'admin':
        collections = collections.filter(created_by='admin')
    elif creator_filter == 'vendor':
        collections = collections.filter(created_by='vendor')
    sort_label = "Display Order"
    if sort_filter == 'recent':
        collections = collections.order_by('-created_at')
        sort_label = "Recently Added"
    elif sort_filter == 'name':
        collections = collections.order_by('name')
        sort_label = "Name (A-Z)"
    elif sort_filter == 'expiry':
        collections = collections.order_by('expiry_date')
        sort_label = "Expiry Date"
    else:
        collections = collections.order_by('order_id', '-created_at')
    all_col           = Collection_db.objects.all()
    total_collections = all_col.count()
    active_collections = all_col.filter(status='show').count()
    admin_count       = all_col.filter(created_by='admin').count()
    vendor_count      = all_col.filter(created_by='vendor').count()
    today             = date.today()
    expiry_threshold  = today + timedelta(days=7)
    for col in collections:
        col.is_expiring_soon = bool(
            col.expiry_date and
            col.expiry_date >= today and
            col.expiry_date <= expiry_threshold
        )
    vendors = Vendor_db.objects.filter(
        collections__isnull=False
    ).distinct().order_by('name')
    return render(request, 'superadmin/collections_list.html', {
        'collections':       collections,
        'vendors':           vendors,
        'total_collections': total_collections,
        'active_collections': active_collections,
        'admin_count':       admin_count,
        'vendor_count':      vendor_count,
        'expiring_soon':     all_col.filter(
                                 expiry_date__isnull=False,
                                 expiry_date__gte=today,
                                 expiry_date__lte=expiry_threshold
                             ).count(),
        'selected_status':   status_filter,
        'selected_creator':  creator_filter,
        'sort':              sort_filter,
        'sort_label':        sort_label,
    })
 

 
@login_required(login_url='superadmin_login')
@require_POST
def add_collection(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    name        = request.POST.get('name', '').strip()
    expiry_date = request.POST.get('expiry_date') or None
    status      = request.POST.get('status', 'show')
    if not name:
        messages.error(request, "Collection name is required!")
        return redirect('collections_list')
    last = Collection_db.objects.order_by('-order_id').first()
    next_order = (last.order_id + 1) if last and last.order_id else 1
    try:
        Collection_db.objects.create(
            name=name,
            expiry_date=expiry_date,
            status=status,
            order_id=next_order,
            created_by='admin',  
            vendor=None  
        )
        messages.success(request, f"Collection '{name}' created successfully!")
    except Exception as e:
        messages.error(request, f"Error creating collection: {e}")
    return redirect('collections_list')
 
 

@login_required(login_url='superadmin_login')
@require_POST
def edit_collection(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    collection = get_object_or_404(Collection_db, pk=pk)
    name         = request.POST.get('name', '').strip()
    expiry_date  = request.POST.get('expiry_date') or None
    status       = request.POST.get('status', collection.status)
    new_order_id = request.POST.get('order_id')
    if not name:
        messages.error(request, "Collection name is required!")
        return redirect('collections_list')
    try:
        collection.name = name
        collection.expiry_date = expiry_date
        collection.status = status
        if new_order_id:
            new_order_id = int(new_order_id)
            if new_order_id != collection.order_id:
                with transaction.atomic():           
                    conflict = Collection_db.objects.filter(
                        order_id=new_order_id,
                        created_by='admin'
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
    return redirect('collections_list')
 
 
@login_required(login_url='superadmin_login')
@require_POST
def delete_collection(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    collection = get_object_or_404(Collection_db, pk=pk)
    name = collection.name
 
    try:
        collection.delete()
        messages.success(request, f"Collection '{name}' deleted successfully!")
    except Exception as e:
        messages.error(request, f"Error deleting collection: {e}")
 
    return redirect('collections_list')
 
 

@login_required(login_url='superadmin_login')
def view_collection(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    collection = get_object_or_404(Collection_db, pk=pk)
    collection_products = collection.products.select_related(
        'vendor', 'category', 'unit'
    ).prefetch_related('images').all()
    
    in_stock_count = collection_products.filter(stock__gt=0).count()
    out_of_stock_count = collection_products.filter(stock=0).count()
    total_value = collection_products.aggregate(
        total=Sum('price')
    )['total'] or 0
    
    creator_info = {
        'type': collection.created_by, 
        'name': 'Admin' if collection.created_by == 'admin' else (collection.vendor.name if collection.vendor else 'Unknown Vendor')
    }
 
    return render(request, 'superadmin/view_collection.html', {
        'collection':          collection,
        'collection_products': collection_products,
        'in_stock_count':      in_stock_count,
        'out_of_stock_count':  out_of_stock_count,
        'total_value':         total_value,
        'creator_info':        creator_info,
    })


@login_required(login_url='superadmin_login')
@require_POST
def remove_collection_product(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    collection = get_object_or_404(Collection_db, pk=pk, created_by='admin')
    product_id = request.POST.get('product_id')
    if product_id:
        try:
            collection.products.remove(product_id)
            messages.success(request, "Product removed from collection.")
        except Exception as e:
            messages.error(request, f"Error removing product: {e}")
    return redirect('view_collection', pk=pk)
 
 
@login_required(login_url='superadmin_login')
@require_POST
def add_products_to_collection(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    collection = get_object_or_404(Collection_db, pk=pk, created_by='admin')
    product_ids = request.POST.getlist('product_ids')
    if product_ids:
        try:
            existing_ids = collection.products.values_list('id', flat=True)
            new_product_ids = [
                pid for pid in product_ids 
                if int(pid) not in existing_ids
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
 
    return redirect('view_collection', pk=pk)
 

@login_required(login_url='superadmin_login')
def collection_search_products(request):
    """
    Search for products to add to a collection.
    - Admin collections: Show ADMIN products only (added_by_admin=True)
    - Vendor collections: Show VENDOR products for that vendor only
    Filters out products already in the collection.
    """
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'results': []}, status=403)
    
    q             = request.GET.get('q', '').strip()
    collection_id = request.GET.get('collection_id')
    if collection_id:
        try:
            col = Collection_db.objects.get(id=collection_id)
        except Collection_db.DoesNotExist:
            return JsonResponse({'results': []}, status=403)
    else:
        return JsonResponse({'results': []}, status=400)
    if col.created_by == 'admin':
        products = Product.objects.filter(added_by_admin=True)
    elif col.created_by == 'vendor':
        if not col.vendor:
            return JsonResponse({'results': []}, status=400)
        products = Product.objects.filter(vendor=col.vendor)
    else:
        products = Product.objects.none()
    existing_product_ids = col.products.values_list('id', flat=True)
    products = products.exclude(id__in=existing_product_ids)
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
    ).prefetch_related('images').order_by('-created_at')[:100]
    results = []
    for p in products:
        first_image = p.images.first()
        results.append({
            'id':    p.id,
            'name':  p.name,
            'brand': p.brand or '',
            'price': str(p.price),
            'stock': p.stock,
            'sku':   p.sku or p.product_id or f"PRD{str(p.id).zfill(4)}",
            'image': first_image.image.url if first_image else '',
            'status': p.status,
        })
    
    return JsonResponse({'results': results})

@login_required(login_url='superadmin_login')
def variant_attributes(request):
    """List all product variant attributes (admin + vendor)."""
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    variants = ProductVariant_db.objects.select_related('vendor').all().order_by('-created_at')
    search = request.GET.get('search', '').strip()
    creator_filter = request.GET.get('creator', '').strip()
    vendor_filter = request.GET.get('vendor', '').strip()
    if search:
        variants = variants.filter(name__icontains=search)
    if creator_filter == 'admin':
        variants = variants.filter(vendor__isnull=True)
    elif creator_filter == 'vendor':
        variants = variants.filter(vendor__isnull=False)
    if vendor_filter:
        variants = variants.filter(vendor_id=vendor_filter)
    all_variants = ProductVariant_db.objects.all()
    total_variants = all_variants.count()
    admin_variants = all_variants.filter(vendor__isnull=True).count()
    vendor_variants = all_variants.filter(vendor__isnull=False).count()
    vendors = Vendor_db.objects.filter(
        variants__isnull=False
    ).distinct().order_by('name')
 
    return render(request, 'superadmin/variant_attributes.html', {
        'variants': variants,
        'vendors': vendors,
        'search': search,
        'creator_filter': creator_filter,
        'vendor_filter': vendor_filter,
        'total_variants': total_variants,
        'admin_variants': admin_variants,
        'vendor_variants': vendor_variants,
    })
 
 
@login_required(login_url='superadmin_login')
@require_POST
def add_variant_attribute(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    name = request.POST.get('name', '').strip()
    if not name:
        messages.error(request, 'Variant name is required.')
        return redirect('variant_attributes')
    if ProductVariant_db.objects.filter(name__iexact=name).exists():
        messages.error(request, f'A variant named "{name}" already exists.')
        return redirect('variant_attributes')
    try:
        ProductVariant_db.objects.create(name=name)
        messages.success(request, f'Variant "{name}" added successfully.')
    except Exception as e:
        messages.error(request, f'Error adding variant: {e}')
    return redirect('variant_attributes')
 
 
@login_required(login_url='superadmin_login')
@require_POST
def edit_variant_attribute(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    variant = get_object_or_404(ProductVariant_db, pk=pk)
    name    = request.POST.get('name', '').strip()
    if not name:
        messages.error(request, 'Variant name is required.')
        return redirect('variant_attributes')
    if ProductVariant_db.objects.filter(name__iexact=name).exclude(pk=pk).exists():
        messages.error(request, f'A variant named "{name}" already exists.')
        return redirect('variant_attributes')
    try:
        variant.name = name
        variant.save()
        messages.success(request, f'Variant "{name}" updated successfully.')
    except Exception as e:
        messages.error(request, f'Error updating variant: {e}')
    return redirect('variant_attributes')
 
 
@login_required(login_url='superadmin_login')
@require_POST
def delete_variant_attribute(request, pk):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    variant = get_object_or_404(ProductVariant_db, pk=pk)
    linked_count = ProductVariantValue_db.objects.filter(variant=variant).count()
    if linked_count > 0:
        messages.error(
            request,
            f'Cannot delete "{variant.name}" — it has {linked_count} value(s) assigned to products.'
        )
        return redirect('variant_attributes')
    try:
        name = variant.name
        variant.delete()
        messages.success(request, f'Variant "{name}" deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting variant: {e}')
 
    return redirect('variant_attributes')
 
 
@login_required(login_url='superadmin_login')
def get_variant_attribute_data(request, pk):
    variant = get_object_or_404(ProductVariant_db, pk=pk)
    return JsonResponse({
        'id':   variant.pk,
        'name': variant.name,
    })
 


# ----------------sales report--------------------

@login_required(login_url='superadmin_login')
def sales_report(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # FILTER VALUES
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    vendor_id = request.GET.get('vendor', '')
    product_id = request.GET.get('product', '')

    # DATE FILTER
    df = None
    dt = None

    if date_from:
        try:
            df = datetime.strptime(date_from, '%d/%m/%Y').date()
        except ValueError:
            date_from = ''

    if date_to:
        try:
            dt = datetime.strptime(date_to, '%d/%m/%Y').date()
        except ValueError:
            date_to = ''

    # ORDERS QUERYSET
    all_orders_qs = Order_db.objects.all()

    if df:
        all_orders_qs = all_orders_qs.filter(
            created_at__date__gte=df
        )

    if dt:
        all_orders_qs = all_orders_qs.filter(
            created_at__date__lte=dt
        )

    if vendor_id:
        all_orders_qs = all_orders_qs.filter(
            vendor_id=vendor_id
        )

    orders_qs = all_orders_qs.filter(
        payment_status__in=['paid', 'refunded']
    )

    # ORDER ITEMS QUERYSET
    items_qs = OrderItem_db.objects.filter(
        order__payment_status__in=['paid', 'refunded']
    ).select_related(
        'order',
        'product',
        'vendor',
        'order__customer'
    )

    if df:
        items_qs = items_qs.filter(
            order__created_at__date__gte=df
        )

    if dt:
        items_qs = items_qs.filter(
            order__created_at__date__lte=dt
        )

    if vendor_id:
        items_qs = items_qs.filter(
            vendor_id=vendor_id
        )

    if product_id:
        items_qs = items_qs.filter(
            product_id=product_id
        )

    # SALES SUMMARY
    total_amount = orders_qs.aggregate(
        t=Sum('total_amount')
    )['t'] or Decimal('0')

    total_paid = all_orders_qs.filter(
        payment_status='paid'
    ).aggregate(
        t=Sum('total_amount')
    )['t'] or Decimal('0')

    total_unpaid = all_orders_qs.filter(
        payment_status='unpaid'
    ).aggregate(
        t=Sum('total_amount')
    )['t'] or Decimal('0')

    total_overdue = all_orders_qs.filter(
        payment_status='unpaid',
        created_at__date__lt=timezone.now().date() - timedelta(days=30)
    ).aggregate(
        t=Sum('total_amount')
    )['t'] or Decimal('0')

    # SALES RETURN QUERYSET
    returned_items_qs = SalesReturnItem.objects.filter(
        sales_return__return_status='received',
        product__isnull=False,
    )

    if df:
        returned_items_qs = returned_items_qs.filter(
            sales_return__date__gte=df
        )

    if dt:
        returned_items_qs = returned_items_qs.filter(
            sales_return__date__lte=dt
        )

    if product_id:
        returned_items_qs = returned_items_qs.filter(
            product_id=product_id
        )

    if vendor_id:
        matching_vendor_item = OrderItem_db.objects.filter(
            order_id=OuterRef('sales_return__order_id'),
            product_id=OuterRef('product_id'),
            vendor_id=vendor_id,
        )

        returned_items_qs = returned_items_qs.annotate(
            has_vendor_item=Exists(matching_vendor_item)
        ).filter(
            has_vendor_item=True
        )

    # ORDER + PRODUCT WISE RETURN AGGREGATION
    returned_sales = (
        returned_items_qs
        .values(
            'sales_return__order_id',
            'product_id'
        )
        .annotate(
            returned_qty=Sum('quantity'),
            return_amount=Sum('line_total'),
        )
    )

    # RETURN DATA DICTIONARY
    return_data = {
        (item['sales_return__order_id'], item['product_id']): item
        for item in returned_sales
    }

    # TRANSACTION-WISE SALES DETAILS
    sales_details = list(
        items_qs.order_by('-order__created_at')
    )

    # NET SALES CALCULATION FOR EACH TRANSACTION
    for item in sales_details:

        returned = return_data.get(
            (item.order_id, item.product_id),
            {}
        )

        returned_qty = returned.get(
            'returned_qty', 0
        ) or 0

        return_amount = returned.get(
            'return_amount', Decimal('0')
        ) or Decimal('0')

        sold_qty = item.quantity or 0
        sold_amount = item.line_total or Decimal('0')

        item.returned_qty = returned_qty
        item.return_amount = return_amount
        item.net_sold_qty = sold_qty - returned_qty
        item.net_sales = sold_amount - return_amount

    # DROPDOWN DATA
    all_vendors = Vendor_db.objects.filter(
        is_active=True
    ).order_by('name')

    all_products = Product.objects.filter(
        status='active'
    ).order_by('name')

    # TRANSACTION-WISE TOTALS
    total_sold_qty = sum(
        item.quantity or 0 for item in sales_details
    )

    total_returned_qty = sum(
        item.returned_qty for item in sales_details
    )

    total_net_sold_qty = sum(
        item.net_sold_qty for item in sales_details
    )

    total_sold_amount = sum(
        (item.line_total or Decimal('0'))
        for item in sales_details
    )

    total_return_amount = sum(
        (item.return_amount or Decimal('0'))
        for item in sales_details
    )

    total_net_sales = sum(
        (item.net_sales or Decimal('0'))
        for item in sales_details
    )

    # EXCEL EXPORT
    if request.GET.get('export') == 'excel':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = 'Sales Report'

        headers = [
            '#',
            'Order ID',
            'Order Date',
            'Product Name',
            'Sold Qty',
            'Returned Qty',
            'Net Sold Qty',
            'Sold Amount',
            'Return Amount',
            'Net Sales',
            'Payment Status',
            'Order Status',
        ]

        worksheet.append(headers)

        for index, item in enumerate(sales_details, start=1):

            worksheet.append([
                index,
                item.order.order_id,
                item.order.created_at.strftime('%d-%m-%Y'),
                item.product.name,
                item.quantity or 0,
                item.returned_qty,
                item.net_sold_qty,
                float(item.line_total or 0),
                float(item.return_amount or 0),
                float(item.net_sales or 0),
                item.order.payment_status,
                item.order.order_status,
            ])

        # COLUMN WIDTHS
        column_widths = {
            'A': 8,
            'B': 22,
            'C': 18,
            'D': 30,
            'E': 12,
            'F': 15,
            'G': 15,
            'H': 18,
            'I': 18,
            'J': 18,
            'K': 18,
            'L': 18,
        }

        for column, width in column_widths.items():
            worksheet.column_dimensions[column].width = width

        # HEADER BOLD
        from openpyxl.styles import Font

        for cell in worksheet[1]:
            cell.font = Font(bold=True)

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="sales_report.xlsx"'
        )

        workbook.save(response)

        return response

    # PAGINATION
    paginator = Paginator(sales_details, 25)
    sales_details = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'total_amount': total_amount,
        'total_paid': total_paid,
        'total_unpaid': total_unpaid,
        'total_overdue': total_overdue,

        'sales_details': sales_details,

        'all_vendors': all_vendors,
        'all_products': all_products,

        'selected_vendor': vendor_id,
        'selected_product': product_id,

        'date_from': date_from,
        'date_to': date_to,

        'total_sold_qty': total_sold_qty,
        'total_returned_qty': total_returned_qty,
        'total_net_sold_qty': total_net_sold_qty,

        'total_sold_amount': total_sold_amount,
        'total_return_amount': total_return_amount,
        'total_net_sales': total_net_sales,
    }

    return render(
        request,
        'superadmin/sales_report.html',
        context
    )
# @login_required(login_url='superadmin_login')
# def sales_report(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     date_from   = request.GET.get('date_from', '')
#     date_to     = request.GET.get('date_to', '')
#     vendor_id   = request.GET.get('vendor', '')
#     product_id  = request.GET.get('product', '')
#     orders_qs = Order_db.objects.filter(
#         payment_status='paid'
#     )
#     items_qs = OrderItem_db.objects.filter(
#         order__payment_status='paid'
#     )
#     if date_from:
#         try:
#             df = datetime.datetime.strptime(date_from, '%d/%m/%Y').date()
#             orders_qs = orders_qs.filter(created_at__date__gte=df)
#             items_qs  = items_qs.filter(order__created_at__date__gte=df)
#         except ValueError:
#             pass
#     if date_to:
#         try:
#             dt = datetime.datetime.strptime(date_to, '%d/%m/%Y').date()
#             orders_qs = orders_qs.filter(created_at__date__lte=dt)
#             items_qs  = items_qs.filter(order__created_at__date__lte=dt)
#         except ValueError:
#             pass
#     if vendor_id:
#         orders_qs = orders_qs.filter(vendor_id=vendor_id)
#         items_qs  = items_qs.filter(vendor_id=vendor_id)
#     if product_id:
#         items_qs = items_qs.filter(product_id=product_id)
#     total_amount  = orders_qs.aggregate(t=Sum('total_amount'))['t'] or Decimal('0')
#     total_paid    = orders_qs.filter(payment_status='paid').aggregate(
#                         t=Sum('total_amount'))['t'] or Decimal('0')
#     total_unpaid  = orders_qs.filter(payment_status='unpaid').aggregate(
#                         t=Sum('total_amount'))['t'] or Decimal('0')
#     total_overdue = orders_qs.filter(
#                         payment_status='unpaid',
#                         created_at__date__lt=timezone.now().date() - timedelta(days=30)
#                     ).aggregate(t=Sum('total_amount'))['t'] or Decimal('0')
#     product_sales = (
#         items_qs
#         .values(
#             'product__id',
#             'product__product_id',
#             'product__name',
#             'product__brand',
#             'product__category__name',
#             'product__stock',
#             'product__cover_image',
#             'product__sku',
#         )
#         .annotate(
#             sold_qty    = Sum('quantity'),
#             sold_amount = Sum('line_total'),
#         )
#         .order_by('-sold_amount')
#     )
#     all_vendors  = Vendor_db.objects.filter(is_active=True).order_by('name')
#     all_products = Product.objects.filter(status='active').order_by('name')
#     context = {
#         'total_amount':   total_amount,
#         'total_paid':     total_paid,
#         'total_unpaid':   total_unpaid,
#         'total_overdue':  total_overdue,
#         'product_sales':  product_sales,
#         'all_vendors':    all_vendors,
#         'all_products':   all_products,
#         'selected_vendor':  vendor_id,
#         'selected_product': product_id,
#         'date_from':        date_from,
#         'date_to':          date_to,
#     }
#     return render(request, 'superadmin/sales_report.html', context)


# ------------booking repot-------------


@login_required(login_url='superadmin_login')
def booking_report(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # FILTER VALUES
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    vendor_id = request.GET.get('vendor', '')
    service_id = request.GET.get('service', '')

    # DATE FILTER
    df = None
    dt = None

    if date_from:
        try:
            df = datetime.strptime(date_from, '%d/%m/%Y').date()
        except ValueError:
            date_from = ''

    if date_to:
        try:
            dt = datetime.strptime(date_to, '%d/%m/%Y').date()
        except ValueError:
            date_to = ''

    # BASE BOOKINGS QUERYSET
    bookings_qs = ServiceBooking_db.objects.all()

    if df:
        bookings_qs = bookings_qs.filter(service_date__gte=df)

    if dt:
        bookings_qs = bookings_qs.filter(service_date__lte=dt)

    # VENDOR FILTER
    if vendor_id:
        bookings_qs = bookings_qs.filter(vendor_id=vendor_id)

    # SERVICE FILTER
    if service_id:
        bookings_qs = bookings_qs.filter(service_id=service_id)

    # BOOKING SUMMARY
    total_bookings = bookings_qs.count()

    cancelled_bookings = bookings_qs.filter(
        booking_status='cancelled'
    ).count()

    successful_bookings = bookings_qs.filter(
        booking_status='completed'
    ).count()

    total_booking_amount = bookings_qs.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')

    total_refund_amount = bookings_qs.aggregate(
        total=Sum('refund_amount')
    )['total'] or Decimal('0')

    total_net_booking_amount = (
        total_booking_amount - total_refund_amount
    )

    # INDIVIDUAL BOOKING REPORT
    bookings = list(
        bookings_qs.select_related(
            'customer',
            'vendor',
            'service'
        ).order_by('-service_date', '-id')
    )

    # CALCULATE NET AMOUNT FOR EACH BOOKING
    for booking in bookings:

        total_amount = booking.total_amount or Decimal('0')
        refund_amount = booking.refund_amount or Decimal('0')

        booking.net_amount = total_amount - refund_amount

    # DROPDOWN DATA
    all_vendors = Vendor_db.objects.filter(
        is_active=True
    ).order_by('name')

    all_services = Service_db.objects.all().order_by('id')

    # EXCEL EXPORT
    if request.GET.get('export') == 'excel':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = 'Booking Report'

        headers = [
            'Sl.No',
            'Booking ID',
            'Booking Date',
            'Service Date',
            'Customer Name',
            'Vendor Name',
            'Service Name',
            'Total Amount',
            'Refund Amount',
            'Net Amount',
            'Payment Status',
            'Booking Status',
        ]

        worksheet.append(headers)

        for index, booking in enumerate(bookings, start=1):

            total_amount = booking.total_amount or Decimal('0')
            refund_amount = booking.refund_amount or Decimal('0')

            worksheet.append([
                index,
                booking.booking_id,
                booking.created_at.strftime('%d-%m-%Y') if booking.created_at else '',
                booking.service_date.strftime('%d-%m-%Y') if booking.service_date else '',
                str(booking.customer) if booking.customer else '',
                str(booking.vendor) if booking.vendor else '',
                booking.service_name,
                float(total_amount),
                float(refund_amount),
                float(booking.net_amount),
                booking.payment_status,
                booking.booking_status,
            ])
        # COLUMN WIDTHS
        column_widths = {
            'A': 10,
            'B': 20,
            'C': 18,
            'D': 18,
            'E': 25,
            'F': 25,
            'G': 25,
            'H': 18,
            'I': 18,
            'J': 18,
            'K': 18,
            'L': 18,
        }

        for column, width in column_widths.items():
            worksheet.column_dimensions[column].width = width

        # HEADER BOLD
        from copy import copy

        for cell in worksheet[1]:
            font = copy(cell.font)
            font.bold = True
            cell.font = font

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="booking_report.xlsx"'
        )

        workbook.save(response)

        return response

    # PAGINATION
    paginator = Paginator(bookings, 10)
    bookings = paginator.get_page(request.GET.get('page'))

    # CONTEXT
    context = {
        'bookings': bookings,

        'all_vendors': all_vendors,
        'all_services': all_services,

        'selected_vendor': vendor_id,
        'selected_service': service_id,

        'date_from': date_from,
        'date_to': date_to,

        'total_bookings': total_bookings,
        'cancelled_bookings': cancelled_bookings,
        'successful_bookings': successful_bookings,

        'total_booking_amount': total_booking_amount,
        'total_refund_amount': total_refund_amount,
        'total_net_booking_amount': total_net_booking_amount,
    }

    return render(
        request,
        'superadmin/booking_report.html',
        context
    )

# -----------------customer report---------------

@login_required(login_url='superadmin_login')
def customer_report(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # DATE FILTER
    date_range = request.GET.get('date_range', '').strip()

    date_from = ''
    date_to = ''
    df = None
    dt = None

    if date_range:
        try:
            date_from, date_to = date_range.split(' - ')

            df = datetime.strptime(
                date_from.strip(), '%d/%m/%Y'
            ).date()

            dt = datetime.strptime(
                date_to.strip(), '%d/%m/%Y'
            ).date()

            if df > dt:
                df, dt = dt, df
                date_from, date_to = date_to, date_from

        except (ValueError, TypeError):
            date_from = ''
            date_to = ''
            df = None
            dt = None

    # SEARCH & STATE FILTER
    search = request.GET.get('search', '').strip()
    state_filter = request.GET.get('state', '')

    customers_qs = Customer_db.objects.filter(is_active=True)

    if search:
        customers_qs = customers_qs.filter(
            Q(full_name__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search) |
            Q(username__icontains=search)
        )

    if state_filter:
        customers_qs = customers_qs.filter(state=state_filter)

    # ORDER DATE FILTER
    order_date_filter = Q()

    if df and dt:
        order_date_filter = Q(
            orders__created_at__date__range=[df, dt]
        )
    elif df:
        order_date_filter = Q(
            orders__created_at__date__gte=df
        )
    elif dt:
        order_date_filter = Q(
            orders__created_at__date__lte=dt
        )

    # CUSTOMER ORDER DETAILS
    customers_qs = customers_qs.annotate(
        total_orders=Count(
            'orders',
            filter=order_date_filter,
            distinct=True
        ),
        total_spent=Sum(
            'orders__total_amount',
            filter=(
                Q(orders__payment_status='paid') &
                order_date_filter
            )
        ),
        paid_orders=Count(
            'orders',
            filter=(
                Q(orders__payment_status='paid') &
                order_date_filter
            ),
            distinct=True
        ),
        pending_orders=Count(
            'orders',
            filter=(
                Q(orders__payment_status='unpaid') &
                order_date_filter
            ),
            distinct=True
        ),
    )

    # SHOW ONLY CUSTOMERS HAVING ORDERS IN SELECTED DATE RANGE
    if df or dt:
        customers_qs = customers_qs.filter(
            order_date_filter
        ).distinct()

    customers_qs = customers_qs.order_by('-total_spent')
    # Pagination
    paginator = Paginator(customers_qs, 25)

    page_number = request.GET.get('page')
    customers_page = paginator.get_page(page_number)
    # SUMMARY COUNTS
    customer_summary = Customer_db.objects.filter(is_active=True)

    if df and dt:
        customer_summary = customer_summary.filter(
            orders__created_at__date__range=[df, dt]
        )
    elif df:
        customer_summary = customer_summary.filter(
            orders__created_at__date__gte=df
        )
    elif dt:
        customer_summary = customer_summary.filter(
            orders__created_at__date__lte=dt
        )

    total_customers = customer_summary.distinct().count()

    new_customers = Customer_db.objects.filter(is_active=True)

    if df and dt:
        new_customers = new_customers.filter(
            created_at__date__range=[df, dt]
        )
    elif df:
        new_customers = new_customers.filter(created_at__date__gte=df)
    elif dt:
        new_customers = new_customers.filter(created_at__date__lte=dt)
    else:
        new_customers = new_customers.filter(
            created_at__month=timezone.now().month,
            created_at__year=timezone.now().year
        )

    new_this_month = new_customers.count()

    verified_customers = Customer_db.objects.filter(
        is_active=True,
        is_verified=True
    )

    if df and dt:
        verified_customers = verified_customers.filter(
            created_at__date__range=[df, dt]
        )
    elif df:
        verified_customers = verified_customers.filter(
            created_at__date__gte=df
        )
    elif dt:
        verified_customers = verified_customers.filter(
            created_at__date__lte=dt
        )

    verified_count = verified_customers.count()

    # TOTAL REVENUE
    revenue_orders = Order_db.objects.filter(
        payment_status='paid'
    )

    if df and dt:
        revenue_orders = revenue_orders.filter(
            created_at__date__range=[df, dt]
        )
    elif df:
        revenue_orders = revenue_orders.filter(
            created_at__date__gte=df
        )
    elif dt:
        revenue_orders = revenue_orders.filter(
            created_at__date__lte=dt
        )

    total_revenue = revenue_orders.aggregate(
        t=Sum('total_amount')
    )['t'] or Decimal('0')

    # STATE OPTIONS
    all_states = Customer_db.objects.filter(
        is_active=True
    ).exclude(
        state=''
    ).values_list(
        'state', flat=True
    ).distinct().order_by('state')
    # EXCEL EXPORT
    if request.GET.get('export') == 'excel':

        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Customer Report"

        headers = [
            'Customer Name',
            'Username',
            'Email',
            'Phone',
            'State',
            'Total Orders',
            'Paid Orders',
            'Pending Orders',
            'Total Spent',
            'Verified',
            'Joined Date'
        ]

        sheet.append(headers)

        # Header Styling
        for cell in sheet[1]:
            cell.font = Font(bold=True)

        # Export ALL filtered customers (not only current page)
        for cust in customers_qs:

            sheet.append([
                cust.full_name,
                cust.username,
                cust.email,
                cust.phone,
                cust.state,
                cust.total_orders or 0,
                cust.paid_orders or 0,
                cust.pending_orders or 0,
                float(cust.total_spent or 0),
                'Yes' if cust.is_verified else 'No',
                cust.created_at.strftime('%d-%m-%Y')
                if cust.created_at else ''
            ])

        # Auto column width
        for column_cells in sheet.columns:
            max_length = 0
            column_letter = column_cells[0].column_letter

            for cell in column_cells:
                if cell.value is not None:
                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )

            sheet.column_dimensions[column_letter].width = max_length + 3

        # Amount formatting
        for row in range(2, sheet.max_row + 1):
            sheet.cell(row=row, column=9).number_format = '₹#,##0.00'

        # Freeze header
        sheet.freeze_panes = 'A2'

        # Auto Filter
        sheet.auto_filter.ref = sheet.dimensions

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="customer_report.xlsx"'
        )

        workbook.save(response)

        return response
    # CONTEXT
    context = {
        'customers': customers_page,

        'total_customers': total_customers,
        'new_this_month': new_this_month,
        'verified_count': verified_count,
        'total_revenue': total_revenue,

        'all_states': all_states,

        'selected_state': state_filter,
        'search': search,

        'date_from': date_from,
        'date_to': date_to,
    }

    return render(
        request,
        'superadmin/customer_report.html',
        context
    )


# ----product report-----
@login_required(login_url='superadmin_login')
def product_report(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    products = Product.objects.all()
    # start_date = request.GET.get('start_date')
    # end_date = request.GET.get('end_date')
    vendors = Vendor_db.objects.all().order_by('name')
    # DATE FILTER
    date_range = request.GET.get('date_range', '')

    date_from = ''
    date_to = ''

    if date_range:
        try:
            date_from, date_to = date_range.split(' - ')

            start = datetime.strptime(
                date_from.strip(), '%d/%m/%Y'
            ).date()

            end = datetime.strptime(
                date_to.strip(), '%d/%m/%Y'
            ).date()

            products = products.filter(
                created_at__date__range=[start, end]
            )

        except (ValueError, TypeError):
            date_from = ''
            date_to = ''
    # if start_date and end_date:
    #     try:
    #         start = datetime.strptime(start_date, '%d/%m/%Y').date()
    #         end = datetime.strptime(end_date, '%d/%m/%Y').date()
    #         products = products.filter(created_at__date__range=[start, end])
    #     except:
    #         pass
    category = request.GET.get('category')
    if category and category != 'All':
        products = products.filter(category__name__iexact=category)
    brand = request.GET.get('brand')
    if brand and brand != 'All':
        products = products.filter(brand__iexact=brand)
    product_name = request.GET.get('product')
    if product_name and product_name != 'All':
        products = products.filter(name__icontains=product_name)
    product_data = []
    # Product Source Filter
    product_source = request.GET.get('product_source', 'All')

    if product_source == 'Admin':
        products = products.filter(vendor__isnull=True)

    elif product_source == 'Vendor':
        products = products.filter(vendor__isnull=False)

    elif product_source.startswith('vendor_'):
        vendor_id = product_source.replace('vendor_', '')
        products = products.filter(vendor_id=vendor_id)
    for product in products:
        orders = OrderItem_db.objects.filter(product=product)
        delivered_items = OrderItem_db.objects.filter(
            product=product,
            order__order_status='delivered'
        )
        total_units_sold = delivered_items.aggregate(
            total=Coalesce(Sum('quantity'), 0)
        )['total']
        total_revenue = delivered_items.aggregate(
            total=Coalesce(Sum('line_total'), Decimal('0.00'))
        )['total']
        product_data.append({
            'sku': product.product_id or product.sku,
            'product': product,
            'category': product.category.name if product.category else 'N/A',
            'brand': product.brand or 'N/A',
            'quantity': product.stock,
            'price': product.price,
            'total_units_sold': total_units_sold,
            'revenue': float(total_revenue) if total_revenue else 0,
        })
    # EXCEL EXPORT
    if request.GET.get('export') == 'excel':

        wb = Workbook()
        ws = wb.active
        ws.title = "Product Report"

        headers = [
            'SKU',
            'Product Name',
            'Vendor Name',
            'Category',
            'Brand',
            'Qty',
            'Price',
            'Total Ordered',
            'Revenue'
        ]

        ws.append(headers)

        # Header styling
        for cell in ws[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(
                start_color='2563EB',
                end_color='2563EB',
                fill_type='solid'
            )
            cell.alignment = Alignment(horizontal='center')

        # Export all filtered products
        for item in product_data:

            product = item['product']

            vendor_name = (
                product.vendor.name
                if product.vendor else 'Admin'
            )

            ws.append([
                item['sku'],
                product.name,
                vendor_name,
                item['category'],
                item['brand'],
                item['quantity'],
                float(item['price'] or 0),
                item['total_units_sold'],
                item['revenue']
            ])

        # Column widths
        widths = [18, 30, 25, 20, 20, 12, 15, 18, 18]

        for index, width in enumerate(widths, start=1):
            ws.column_dimensions[
                ws.cell(row=1, column=index).column_letter
            ].width = width

        # Number formatting
        for row in range(2, ws.max_row + 1):
            ws[f'G{row}'].number_format = '₹#,##0.00'
            ws[f'I{row}'].number_format = '₹#,##0.00'

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="Product_Report.xlsx"'
        )

        wb.save(response)
        return response
    categories = Product.objects.exclude(category__isnull=True).values_list('category__name', flat=True).distinct()
    brands = Product.objects.exclude(brand__exact='').values_list('brand', flat=True).distinct()
    product_names = Product.objects.values_list('name', flat=True).distinct()
    # Pagination
    paginator = Paginator(product_data, 25)

    page_number = request.GET.get('page')
    sales_page = paginator.get_page(page_number)
    context = {
        'products': sales_page,
        'categories': ['All'] + list(set(categories)),
        'brands': ['All'] + list(set(brands)),
        'product_names': ['All'] + list(set(product_names)),
        'total_products': len(product_data),
        'selected_category': category or 'All',
        'selected_brand': brand or 'All',
        'selected_product': product_name or 'All',
        'vendors': vendors,
        'selected_product_source': product_source,
        'date_from': date_from,
        'date_to': date_to,
    } 
    return render(request, 'superadmin/product_report.html', context)
#
# -----service report------
@login_required(login_url='superadmin_login')
def service_report(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    services = Service_db.objects.select_related(
        'vendor', 'service_category'
    ).all()

    vendors = Vendor_db.objects.all().order_by('name')

    # DATE FILTER
    date_range = request.GET.get('date_range', '')

    date_from = ''
    date_to = ''

    if date_range:
        try:
            date_from, date_to = date_range.split(' - ')

            start = datetime.strptime(
                date_from.strip(), '%d/%m/%Y'
            ).date()

            end = datetime.strptime(
                date_to.strip(), '%d/%m/%Y'
            ).date()

            services = services.filter(
                created_at__date__range=[start, end]
            )

        except (ValueError, TypeError):
            date_from = ''
            date_to = ''

    # SERVICE NAME FILTER
    service_name = request.GET.get('service')

    if service_name and service_name != 'All':
        services = services.filter(
            name__icontains=service_name
        )

    # CATEGORY FILTER
    category = request.GET.get('category')

    if category and category != 'All':
        services = services.filter(
            service_category__name__iexact=category
        )

    # SERVICE SOURCE FILTER
    service_source = request.GET.get(
        'service_source', 'All'
    )

    if service_source == 'Admin':
        services = services.filter(
            vendor__isnull=True
        )

    elif service_source == 'Vendor':
        services = services.filter(
            vendor__isnull=False
        )

    elif service_source.startswith('vendor_'):
        vendor_id = service_source.replace(
            'vendor_', ''
        )

        services = services.filter(
            vendor_id=vendor_id
        )

    service_data = []

    total_revenue = Decimal('0.00')
    total_bookings_count = 0
    total_completed_count = 0

    for service in services:

        # SERVICE BOOKINGS
        bookings = ServiceBooking_db.objects.filter(
            service=service
        )

        total_bookings = bookings.count()

        completed_bookings = bookings.filter(
            booking_status='completed'
        )

        completed_count = completed_bookings.count()

        # REVENUE FROM COMPLETED BOOKINGS
        revenue = completed_bookings.aggregate(
            total=Coalesce(
                Sum('total_amount'),
                Decimal('0.00')
            )
        )['total']

        total_revenue += revenue

        total_bookings_count += total_bookings
        total_completed_count += completed_count

        service_data.append({
            'service': service,
            'service_id': service.service_id,
            'service_name': service.name,
            'vendor': service.vendor,
            'category': (
                service.service_category.name
                if service.service_category else 'N/A'
            ),
            'service_type': service.get_location_type_display(),
            'price': service.price,
            'total_bookings': total_bookings,
            'completed_bookings': completed_count,
            'revenue': revenue,
        })

    # CATEGORY FILTER OPTIONS
    categories = (
        ServiceCategory_db.objects
        .values_list('name', flat=True)
        .distinct()
    )

    # SERVICE NAME FILTER OPTIONS
    service_names = (
        Service_db.objects
        .values_list('name', flat=True)
        .distinct()
    )
    # ================= EXCEL EXPORT =================

    if request.GET.get('export') == 'excel':

        wb = Workbook()
        ws = wb.active
        ws.title = "Service Report"

        headers = [
            'Service ID',
            'Service Name',
            'Vendor Name',
            'Category',
            'Service Type',
            'Price',
            'Total Bookings',
            'Completed Bookings',
            'Revenue'
        ]

        ws.append(headers)

        # Header Styling
        for cell in ws[1]:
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
                horizontal='center',
                vertical='center'
            )

        # Export Filtered Services
        for item in service_data:

            vendor_name = (
                item['vendor'].name
                if item['vendor'] else 'Admin'
            )

            ws.append([
                item['service_id'],
                item['service_name'],
                vendor_name,
                item['category'],
                item['service_type'],
                float(item['price'] or 0),
                item['total_bookings'],
                item['completed_bookings'],
                float(item['revenue'] or 0)
            ])

        # Column Widths
        widths = [18, 30, 25, 22, 20, 15, 18, 22, 18]

        for index, width in enumerate(widths, start=1):
            column_letter = ws.cell(
                row=1,
                column=index
            ).column_letter

            ws.column_dimensions[column_letter].width = width

        # Alignment
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(
                    horizontal='center'
                )

        # Price and Revenue Formatting
        for row in range(2, ws.max_row + 1):
            ws[f'F{row}'].number_format = '₹#,##0.00'
            ws[f'I{row}'].number_format = '₹#,##0.00'

        # Response
        response = HttpResponse(
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            )
        )

        response['Content-Disposition'] = (
            'attachment; filename="Service_Report.xlsx"'
        )

        wb.save(response)

        return response
        # PAGINATION
    paginator = Paginator(service_data, 5)

    page_number = request.GET.get('page')
    services_page = paginator.get_page(page_number)
    context = {
        'services': services_page,

        'service_names': ['All'] + sorted(
            set(service_names)
        ),

        'categories': ['All'] + sorted(
            set(categories)
        ),

        'vendors': vendors,

        'total_services': len(service_data),
        'total_bookings': total_bookings_count,
        'completed_bookings': total_completed_count,
        'total_revenue': total_revenue,

        'selected_service': service_name or 'All',
        'selected_category': category or 'All',
        'selected_service_source': service_source,

        'date_from': date_from,
        'date_to': date_to,
    }

    return render(
        request,
        'superadmin/service_report.html',
        context
    )


# -------invoice report-----

@login_required(login_url='superadmin_login')
def invoice_report(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    # DATE RANGE FILTER
    date_range = request.GET.get('date_range', '').strip()
    date_from = ''
    date_to = ''
    df = None
    dt = None
    if date_range:
        try:
            date_from, date_to = date_range.split(' - ')
            df = datetime.strptime(
                date_from.strip(), '%d/%m/%Y'
            ).date()
            dt = datetime.strptime(
                date_to.strip(), '%d/%m/%Y'
            ).date()
        except (ValueError, TypeError):
            date_from = ''
            date_to = ''
            df = None
            dt = None
    # PRODUCT ORDERS
    orders = Order_db.objects.select_related(
        'customer'
    ).all()
    # SERVICE BOOKINGS
    bookings = ServiceBooking_db.objects.select_related(
        'customer'
    ).all()
    # APPLY DATE FILTER
    if df and dt:
        orders = orders.filter(
            created_at__date__range=[df, dt]
        )
        bookings = bookings.filter(
            created_at__date__range=[df, dt]
        )
    elif df:
        orders = orders.filter(
            created_at__date__gte=df
        )
        bookings = bookings.filter(
            created_at__date__gte=df
        )
    elif dt:
        orders = orders.filter(
            created_at__date__lte=dt
        )
        bookings = bookings.filter(
            created_at__date__lte=dt
        )

    # CUSTOMER FILTER
    customer = request.GET.get('customer', 'All')

    if customer and customer != 'All':
        orders = orders.filter(
            customer__full_name__icontains=customer
        )
        bookings = bookings.filter(
            customer__full_name__icontains=customer
        )

    # PAYMENT STATUS FILTER
    status = request.GET.get('status', 'All')

    if status == 'Paid':
        orders = orders.filter(payment_status='paid')
        bookings = bookings.filter(payment_status='paid')

    elif status == 'Unpaid':
        unpaid_statuses = ['unpaid', 'partial', 'failed']

        orders = orders.filter(
            payment_status__in=unpaid_statuses
        )
        bookings = bookings.filter(
            payment_status__in=unpaid_statuses
        )

    # SUMMARY AMOUNTS
    total_amount = (
        orders.aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    ) + (
        bookings.aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    )

    total_paid = (
        orders.filter(payment_status='paid').aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    ) + (
        bookings.filter(payment_status='paid').aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    )

    unpaid_statuses = ['unpaid', 'partial', 'failed']

    total_unpaid = (
        orders.filter(
            payment_status__in=unpaid_statuses
        ).aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    ) + (
        bookings.filter(
            payment_status__in=unpaid_statuses
        ).aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    )

    # OVERDUE INVOICES
    thirty_days_ago = timezone.now().date() - timedelta(days=30)

    overdue_orders = orders.filter(
        created_at__date__lt=thirty_days_ago,
        payment_status__in=unpaid_statuses
    )

    overdue_bookings = bookings.filter(
        created_at__date__lt=thirty_days_ago,
        payment_status__in=unpaid_statuses
    )

    total_overdue = (
        overdue_orders.aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    ) + (
        overdue_bookings.aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')
    )

    # INVOICE DATA
    invoice_data = []

    # PRODUCT ORDER INVOICES
    for order in orders:

        customer_name = (
            order.customer.full_name
            if order.customer else 'Guest'
        )

        due_date = (
            order.created_at.date() + timedelta(days=30)
        ).strftime('%d %b %Y')

        if order.payment_status == 'paid':
            paid_amount = order.total_amount
            amount_due = Decimal('0.00')
        else:
            paid_amount = Decimal('0.00')
            amount_due = order.total_amount

        invoice_data.append({
            'invoice_no': order.order_number,
            'customer_name': customer_name,
            'due_date': due_date,
            'amount': order.total_amount,
            'paid': paid_amount,
            'amount_due': amount_due,
            'payment_status': order.payment_status,
            'created_at': order.created_at,
            'invoice_type': 'Product Order',
        })

    # SERVICE BOOKING INVOICES
    for booking in bookings:

        customer_name = (
            booking.customer.full_name
            if booking.customer else 'Guest'
        )

        due_date = (
            booking.created_at.date() + timedelta(days=30)
        ).strftime('%d %b %Y')

        if booking.payment_status == 'paid':
            paid_amount = booking.total_amount
            amount_due = Decimal('0.00')
        else:
            paid_amount = Decimal('0.00')
            amount_due = booking.total_amount

        invoice_data.append({
            'invoice_no': booking.booking_id,
            'customer_name': customer_name,
            'due_date': due_date,
            'amount': booking.total_amount,
            'paid': paid_amount,
            'amount_due': amount_due,
            'payment_status': booking.payment_status,
            'created_at': booking.created_at,
            'invoice_type': 'Service Booking',
        })

    # Sort invoices by date
    invoice_data.sort(
        key=lambda x: x['created_at'],
        reverse=True
    )
    # EXCEL EXPORT
    if request.GET.get('export') == 'excel':

        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Invoice Report"

        headers = [
            'Invoice No',
            'Invoice Type',
            'Customer',
            'Due Date',
            'Amount',
            'Paid',
            'Amount Due',
            'Payment Status'
        ]

        sheet.append(headers)

        for cell in sheet[1]:
            cell.font = Font(bold=True)

        for inv in invoice_data:
            sheet.append([
                inv['invoice_no'],
                inv['invoice_type'],
                inv['customer_name'],
                inv['due_date'],
                float(inv['amount']),
                float(inv['paid']),
                float(inv['amount_due']),
                inv['payment_status'].title()
            ])

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response['Content-Disposition'] = (
            'attachment; filename="invoice_report.xlsx"'
        )

        workbook.save(response)

        return response
    # Pagination
    paginator = Paginator(invoice_data, 25)

    page_number = request.GET.get('page')
    invoices_page = paginator.get_page(page_number)

    # CUSTOMER DROPDOWN
    order_customers = Order_db.objects.exclude(
        customer__isnull=True
    ).values_list(
        'customer__full_name', flat=True
    ).distinct()

    booking_customers = ServiceBooking_db.objects.exclude(
        customer__isnull=True
    ).values_list(
        'customer__full_name', flat=True
    ).distinct()

    customers = sorted(
        set(order_customers) | set(booking_customers)
    )

    # CONTEXT
    context = {
        'invoices': invoices_page,

        'total_amount': float(total_amount),
        'total_paid': float(total_paid),
        'total_unpaid': float(total_unpaid),
        'total_overdue': float(total_overdue),

        'customers': ['All'] + customers,
        'selected_customer': customer or 'All',
        'selected_status': status or 'All',

        'total_invoices': len(invoice_data),

        'date_from': date_from,
        'date_to': date_to,
    }

    return render(
        request,
        'superadmin/invoice_report.html',
        context
    )

# @login_required(login_url='superadmin_login')
# def invoice_report(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
#     orders = Order_db.objects.select_related('customer').all()
#     start_date = request.GET.get('start_date')
#     end_date = request.GET.get('end_date')
#     if start_date and end_date:
#         try:
#             start = datetime.strptime(start_date, '%d/%m/%Y').date()
#             end = datetime.strptime(end_date, '%d/%m/%Y').date()
#             orders = orders.filter(created_at__date__range=[start, end])
#         except:
#             pass
#     customer = request.GET.get('customer')
#     if customer and customer != 'All':
#         orders = orders.filter(customer__full_name__icontains=customer)
#     status = request.GET.get('status')
#     if status and status != 'All':
#         if status == 'Paid':
#             orders = orders.filter(payment_status='paid')
#         elif status == 'Unpaid':
#             orders = orders.filter(payment_status__in=['unpaid', 'partial', 'failed'])
#     total_amount = orders.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
#     total_paid = orders.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
#     total_unpaid = orders.filter(payment_status__in=['unpaid', 'partial', 'failed']).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
#     thirty_days_ago = timezone.now().date() - timedelta(days=30)
#     overdue_orders = orders.filter(created_at__date__lt=thirty_days_ago, payment_status__in=['unpaid', 'partial', 'failed'])
#     total_overdue = overdue_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
#     invoice_data = []
#     for order in orders:
#         customer_name = order.customer.full_name if order.customer else 'Guest'
#         due_date = (order.created_at.date() + timedelta(days=30)).strftime('%d %b %Y')
#         if order.payment_status == 'paid':
#             amount_due = Decimal('0.00')
#             paid_amount = order.total_amount
#         else:
#             amount_due = order.total_amount
#             paid_amount = Decimal('0.00')
#         invoice_data.append({
#             'order': order,
#             'invoice_no': order.order_number,
#             'customer_name': customer_name,
#             'due_date': due_date,
#             'amount': order.total_amount,
#             'paid': paid_amount,
#             'amount_due': amount_due,
#             'payment_status': order.payment_status,
#         })
#     customers = Order_db.objects.exclude(customer__isnull=True).values_list('customer__full_name', flat=True).distinct()
#     context = {
#         'invoices': invoice_data,
#         'total_amount': float(total_amount),
#         'total_paid': float(total_paid),
#         'total_unpaid': float(total_unpaid),
#         'total_overdue': float(total_overdue),
#         'customers': ['All'] + list(set(customers)),
#         'selected_customer': customer or 'All',
#         'selected_status': status or 'All',
#         'total_invoices': orders.count(),
#     } 
#     return render(request, 'superadmin/invoice_report.html', context)



# REPLACE WITH THIS:
 # If you need the module separately



# --------anual report---------


@login_required(login_url='superadmin_login')
def annual_report(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # YEAR FILTER
    try:
        selected_year = int(
            request.GET.get('year', timezone.now().year)
        )

        if selected_year < 2020 or selected_year > timezone.now().year:
            selected_year = timezone.now().year

    except (ValueError, TypeError):
        selected_year = timezone.now().year

    # VENDOR FILTER
    all_vendors = Vendor_db.objects.all().order_by('id')

    selected_vendor = request.GET.get('vendor', '')

    if selected_vendor and not all_vendors.filter(id=selected_vendor).exists():
        selected_vendor = ''

    vendors = all_vendors

    if selected_vendor:
        vendors = vendors.filter(id=selected_vendor)

    # BASE QUERYSETS - SAME AS WALLET LOGIC
    product_orders = Order_db.objects.filter(
        order_type='vendor',
        payment_status='paid',
        order_status='delivered',
        delivered_at__isnull=False
    )

    service_bookings = ServiceBooking_db.objects.filter(
        booking_source='vendor',
        booking_status='completed',
        payment_status='paid'
    )

    # YEAR FILTER
    product_orders = product_orders.filter(
        delivered_at__year=selected_year
    )

    service_bookings = service_bookings.filter(
        updated_at__year=selected_year
    )

    # KEEP ALL VENDORS DATA FOR FIRST TABLE
    all_vendor_product_orders = product_orders
    all_vendor_service_bookings = service_bookings

    # APPLY VENDOR FILTER ONLY FOR FINANCIAL BREAKDOWN
    if selected_vendor:
        product_orders = product_orders.filter(
            vendor_id=selected_vendor
        )

        service_bookings = service_bookings.filter(
            vendor_id=selected_vendor
        )

    # CALCULATION FUNCTION
    def calculate_totals(orders, bookings):

        product_sales = orders.aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')

        product_refund = orders.aggregate(
            total=Sum('refund_amount')
        )['total'] or Decimal('0.00')

        product_commission = orders.aggregate(
            total=Sum('admin_commission')
        )['total'] or Decimal('0.00')

        product_earnings = orders.aggregate(
            total=Sum('vendor_amount')
        )['total'] or Decimal('0.00')

        service_sales = bookings.aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')

        service_refund = bookings.aggregate(
            total=Sum('refund_amount')
        )['total'] or Decimal('0.00')

        service_commission = bookings.aggregate(
            total=Sum('admin_commission')
        )['total'] or Decimal('0.00')

        service_earnings = bookings.aggregate(
            total=Sum('vendor_amount')
        )['total'] or Decimal('0.00')

        gross_sales = product_sales + service_sales
        total_refund = product_refund + service_refund
        total_commission = product_commission + service_commission
        total_earnings = product_earnings + service_earnings

        return {
            'product_sales': product_sales,
            'service_sales': service_sales,
            'gross_sales': gross_sales,
            'product_refund': product_refund,
            'service_refund': service_refund,
            'total_refund': total_refund,
            'product_commission': product_commission,
            'service_commission': service_commission,
            'total_commission': total_commission,
            'product_earnings': product_earnings,
            'service_earnings': service_earnings,
            'total_earnings': total_earnings,
        }

    # ANNUAL SUMMARY
    annual_data = calculate_totals(
        product_orders,
        service_bookings
    )

    # MONTH NAMES
    month_names = [
        'January', 'February', 'March', 'April',
        'May', 'June', 'July', 'August',
        'September', 'October', 'November', 'December'
    ]

    months = []
    monthly_breakdown = []

    # MONTHLY FINANCIAL BREAKDOWN
    for month_num in range(1, 13):

        month_start = datetime(
            selected_year, month_num, 1
        ).date()

        if month_num == 12:
            next_month = datetime(
                selected_year + 1, 1, 1
            ).date()
        else:
            next_month = datetime(
                selected_year, month_num + 1, 1
            ).date()

        month_orders = product_orders.filter(
            delivered_at__date__gte=month_start,
            delivered_at__date__lt=next_month
        )

        month_bookings = service_bookings.filter(
            updated_at__date__gte=month_start,
            updated_at__date__lt=next_month
        )

        data = calculate_totals(
            month_orders,
            month_bookings
        )

        monthly_breakdown.append({
            'month': month_names[month_num - 1],
            **data
        })

        months.append({
            'name': month_names[month_num - 1],
            'short_name': month_names[month_num - 1][:3],
            'number': month_num,
            'revenue': data['gross_sales'],
        })

    # VENDOR-WISE MONTHLY SALES
    vendor_monthly_data = []

    for vendor in all_vendors:

        vendor_orders = all_vendor_product_orders.filter(
            vendor=vendor
        )

        vendor_bookings = all_vendor_service_bookings.filter(
            vendor=vendor
        )
        vendor_months = []

        vendor_product_total = Decimal('0.00')
        vendor_service_total = Decimal('0.00')

        for month_num in range(1, 13):

            month_start = datetime(
                selected_year, month_num, 1
            ).date()

            if month_num == 12:
                next_month = datetime(
                    selected_year + 1, 1, 1
                ).date()
            else:
                next_month = datetime(
                    selected_year, month_num + 1, 1
                ).date()

            month_product = vendor_orders.filter(
                delivered_at__date__gte=month_start,
                delivered_at__date__lt=next_month
            ).aggregate(
                total=Sum('total_amount')
            )['total'] or Decimal('0.00')

            month_service = vendor_bookings.filter(
                updated_at__date__gte=month_start,
                updated_at__date__lt=next_month
            ).aggregate(
                total=Sum('total_amount')
            )['total'] or Decimal('0.00')

            month_total = month_product + month_service

            vendor_product_total += month_product
            vendor_service_total += month_service

            vendor_months.append({
                'name': month_names[month_num - 1],
                'product_sales': month_product,
                'service_sales': month_service,
                'total_sales': month_total,
            })

        vendor_monthly_data.append({
            'vendor': vendor,
            'months': vendor_months,
            'product_total': vendor_product_total,
            'service_total': vendor_service_total,
            'annual_total': (
                vendor_product_total + vendor_service_total
            ),
        })
    # ================= EXCEL EXPORT =================

    if request.GET.get('export') == 'excel':

        wb = Workbook()

        # =================================
        # SHEET 1: VENDOR-WISE MONTHLY SALES
        # =================================

        ws1 = wb.active
        ws1.title = "Vendor Monthly Sales"

        headers1 = [
            'Vendor',
            'Jan', 'Feb', 'Mar', 'Apr',
            'May', 'Jun', 'Jul', 'Aug',
            'Sep', 'Oct', 'Nov', 'Dec',
            'Annual Total'
        ]

        ws1.append([
            f'Vendor-wise Monthly Sales - {selected_year}'
        ])

        ws1.merge_cells('A1:N1')

        ws1['A1'].font = Font(
            bold=True,
            size=14,
            color='FFFFFF'
        )
        ws1['A1'].fill = PatternFill(
            start_color='1E3A8A',
            end_color='1E3A8A',
            fill_type='solid'
        )

        ws1.append(headers1)

        # Header styling
        for cell in ws1[2]:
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

        # Vendor rows
        for vendor_data in vendor_monthly_data:

            vendor = vendor_data['vendor']

            vendor_name = (
                f"{vendor.name} ({vendor.id})"
            )

            row = [vendor_name]

            for month in vendor_data['months']:
                row.append(month['total_sales'])

            row.append(vendor_data['annual_total'])

            ws1.append(row)

        # Number formatting
        for row in range(3, ws1.max_row + 1):
            for col in range(2, 15):
                ws1.cell(
                    row=row,
                    column=col
                ).number_format = '₹#,##0.00'

        # Column widths
        ws1.column_dimensions['A'].width = 30

        for col in range(2, 15):
            ws1.column_dimensions[
                ws1.cell(row=2, column=col).column_letter
            ].width = 16

        ws1.freeze_panes = 'B3'

        # =================================
        # SHEET 2: MONTHLY FINANCIAL BREAKDOWN
        # =================================

        ws2 = wb.create_sheet(
            title="Monthly Financial Breakdown"
        )

        ws2.append([
            f'Monthly Financial Breakdown - {selected_year}'
        ])

        ws2.merge_cells('A1:G1')

        ws2['A1'].font = Font(
            bold=True,
            size=14,
            color='FFFFFF'
        )
        ws2['A1'].fill = PatternFill(
            start_color='1E3A8A',
            end_color='1E3A8A',
            fill_type='solid'
        )

        headers2 = [
            'Month',
            'Product Sales',
            'Service Sales',
            'Gross Sales',
            'Refund',
            'Commission',
            'Vendor Earnings'
        ]

        ws2.append(headers2)

        for cell in ws2[2]:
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

        # Monthly rows
        for month_data in monthly_breakdown:

            ws2.append([
                month_data['month'],
                month_data['product_sales'],
                month_data['service_sales'],
                month_data['gross_sales'],
                month_data['total_refund'],
                month_data['total_commission'],
                month_data['total_earnings']
            ])

        # Currency formatting
        for row in range(3, ws2.max_row + 1):
            for col in range(2, 8):
                ws2.cell(
                    row=row,
                    column=col
                ).number_format = '₹#,##0.00'

        # Column widths
        widths = [18, 20, 20, 20, 18, 20, 22]

        for index, width in enumerate(widths, start=1):
            ws2.column_dimensions[
                ws2.cell(row=2, column=index).column_letter
            ].width = width

        ws2.freeze_panes = 'B3'

        # =================================
        # RESPONSE
        # =================================

        response = HttpResponse(
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            )
        )

        response['Content-Disposition'] = (
            f'attachment; filename="Annual_Report_{selected_year}.xlsx"'
        )

        wb.save(response)

        return response
    # CONTEXT
    context = {
        'selected_year': selected_year,
        'years': range(2020, timezone.now().year + 1),

        'vendors': all_vendors,
        'selected_vendor': selected_vendor,

        # ANNUAL SUMMARY
        'annual_data': annual_data,
        **annual_data,

        # MONTHLY DATA
        'months': months,
        'monthly_breakdown': monthly_breakdown,

        # VENDOR-WISE MONTHLY SALES
        'vendor_monthly_data': vendor_monthly_data,

        'total_annual_revenue': annual_data['gross_sales'],
    }

    return render(
        request,
        'superadmin/annual_report.html',
        context
    )


# @login_required(login_url='superadmin_login')
# def annual_report(request):
#     if not (request.user.is_superuser or request.user.is_staff):
#         return redirect('superadmin_login')
    
#     selected_year = int(request.GET.get('year', timezone.now().year))
#     months = []
#     month_names = ['January', 'February', 'March', 'April', 'May', 'June',
#                    'July', 'August', 'September', 'October', 'November', 'December']
    
#     # Loop through all 12 months
#     for month_num in range(1, 13):
#         # Use the datetime class directly (not datetime.datetime)
#         month_start = datetime(selected_year, month_num, 1).date()
#         if month_num == 12:
#             month_end = datetime(selected_year + 1, 1, 1).date() - timedelta(days=1)
#         else:
#             month_end = datetime(selected_year, month_num + 1, 1).date() - timedelta(days=1)
        
#         month_orders = Order_db.objects.filter(
#             payment_status='paid',
#             created_at__date__range=[month_start, month_end]
#         )  
#         month_revenue = month_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')  
        
#         months.append({
#             'name': month_names[month_num - 1],
#             'short_name': month_names[month_num - 1][:3],
#             'number': month_num,
#             'revenue': float(month_revenue),
#         })
    
#     total_annual_revenue = sum(m['revenue'] for m in months)
    
#     # Build month columns
#     month_columns = []
#     for month_num in range(1, 5): 
#         month_start = datetime(selected_year, month_num, 1).date()
#         if month_num == 12:
#             month_end = datetime(selected_year + 1, 1, 1).date() - timedelta(days=1)
#         else:
#             month_end = datetime(selected_year, month_num + 1, 1).date() - timedelta(days=1)
        
#         month_orders = Order_db.objects.filter(
#             payment_status='paid',
#             created_at__date__range=[month_start, month_end]
#         )
#         month_revenue = month_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
        
#         month_columns.append({
#             'name': f"{month_names[month_num - 1]} {selected_year}",
#             'revenue': float(month_revenue),
#         })
    
#     # Build table data
#     table_data = []
#     for i in range(1, 13):  
#         row = {
#             'month': month_names[i - 1],
#             'columns': []
#         }
#         for col_month in range(1, 5):  
#             month_start = datetime(selected_year, col_month, 1).date()
#             if col_month == 12:
#                 month_end = datetime(selected_year + 1, 1, 1).date() - timedelta(days=1)
#             else:
#                 month_end = datetime(selected_year, col_month + 1, 1).date() - timedelta(days=1)
            
#             month_orders = Order_db.objects.filter(
#                 payment_status='paid',
#                 created_at__date__range=[month_start, month_end]
#             )
#             month_revenue = month_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
            
#             row['columns'].append(float(month_revenue))
        
#         table_data.append(row)
    
#     context = {
#         'selected_year': selected_year,
#         'months': months,
#         'total_annual_revenue': total_annual_revenue,
#         'month_columns': month_columns,
#         'table_data': table_data,
#         'years': range(2020, timezone.now().year + 1),
#     }
    
#     return render(request, 'superadmin/annual_report.html', context)



    # -------Admin Services------------

@login_required(login_url='superadmin_login')
def admin_services_list(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # Admin Services
    services = Service_db.objects.filter(
        added_by_admin=True
    ).select_related(
        'service_category'
    ).prefetch_related(
        'packages'
    ).order_by('-created_at')

    categories = ServiceCategory_db.objects.filter(is_active=True)

    search = request.GET.get('search', '').strip()
    category_id = request.GET.get('category', '').strip()
    selected_status = request.GET.get('status', '').strip()

    if search:
        services = services.filter(
            Q(name__icontains=search) |
            Q(service_id__icontains=search) |
            Q(service_category__name__icontains=search)
        )

    if category_id:
        services = services.filter(service_category_id=category_id)

    if selected_status:
        services = services.filter(status=selected_status)

    base = Service_db.objects.filter(added_by_admin=True)

    total_count = base.count()
    active_count = base.filter(status='active').count()
    inactive_count = base.filter(status='inactive').count()
    unavailable_count = base.filter(status='unavailable').count()

    return render(request, 'superadmin/admin_services.html', {
        'services': services,
        'categories': categories,
        'search': search,
        'selected_category': category_id,
        'selected_status': selected_status,
        'total_count': total_count,
        'active_count': active_count,
        'inactive_count': inactive_count,
        'unavailable_count': unavailable_count,
    })


# --------Vendor services----------
@login_required(login_url='superadmin_login')
def vendor_services_list(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')
    # Vendor Services
    services = Service_db.objects.filter(
        added_by_admin=False
    ).select_related(
        'service_category', 'vendor'
    ).prefetch_related(
        'packages'
    ).order_by('-created_at')

    categories = ServiceCategory_db.objects.filter(is_active=True)
    vendors = Vendor_db.objects.filter(is_active=True).order_by('name')

    search = request.GET.get('search', '').strip()
    category_id = request.GET.get('category', '').strip()
    selected_vendor = request.GET.get('vendor', '').strip()
    selected_status = request.GET.get('status', '').strip()

    if search:
        services = services.filter(
            Q(name__icontains=search) |
            Q(service_id__icontains=search) |
            Q(service_category__name__icontains=search) |
            Q(vendor__name__icontains=search)
        )

    if category_id:
        services = services.filter(service_category_id=category_id)

    if selected_vendor:
        services = services.filter(vendor_id=selected_vendor)

    if selected_status:
        services = services.filter(status=selected_status)

    base = Service_db.objects.filter(added_by_admin=False)

    total_count = base.count()
    active_count = base.filter(status='active').count()
    inactive_count = base.filter(status='inactive').count()
    unavailable_count = base.filter(status='unavailable').count()

    return render(request, 'superadmin/vendor_services.html', {
        'services': services,
        'categories': categories,
        'vendors': vendors,
        'search': search,
        'selected_category': category_id,
        'selected_vendor': selected_vendor,
        'selected_status': selected_status,
        'total_count': total_count,
        'active_count': active_count,
        'inactive_count': inactive_count,
        'unavailable_count': unavailable_count,
    })


# ------create services--------
def get_service_packages_from_post(request):

    package_names = request.POST.getlist('package_name[]')
    package_amounts = request.POST.getlist('package_amount[]')
    pricing_units = request.POST.getlist('pricing_unit[]')
    package_indexes = request.POST.getlist('package_index[]')
    package_ids = request.POST.getlist('package_id[]')

    if not (
        len(package_names) == len(package_amounts) == len(pricing_units)
        == len(package_indexes) == len(package_ids)
    ):
        return None, "Invalid package data. Please refresh and try again."

    package_data = []

    for i in range(len(package_names)):

        name = package_names[i].strip()
        amount = package_amounts[i].strip()
        unit = pricing_units[i].strip()

        # Completely empty package row
        if not name and not amount and not unit:
            continue

        if not name:
            return None, "Please enter the Package Name."

        if not unit:
            return None, "Please select the Pricing Unit."

        if not amount:
            return None, "Please enter the Package Amount."

        try:
            amount = Decimal(amount)

            if not amount.is_finite() or amount <= 0:
                raise ValueError

        except (InvalidOperation, ValueError):
            return None, "Enter a valid package amount greater than zero."

        index = package_indexes[i]
        package_id = package_ids[i]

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

    # At least one package is mandatory
    if not package_data:
        return None, "Please add at least one service package."

    return package_data, None
def save_service_packages(service, package_data, update=False):

    retained_package_ids = []

    for data in package_data:

        package = None

        if update and data['id']:

            package = ServicePackage.objects.filter(
                id=data['id'],
                service=service
            ).first()

            if not package:
                raise ValueError("Invalid service package selected.")

        if package:

            package.package_name = data['name']
            package.amount = data['amount']
            package.pricing_unit = data['unit']
            package.save()

        else:

            package = ServicePackage.objects.create(
                service=service,
                package_name=data['name'],
                amount=data['amount'],
                pricing_unit=data['unit']
            )

        retained_package_ids.append(package.id)

        # Replace package points
        package.points.all().delete()

        ServicePackagePoint.objects.bulk_create([
            ServicePackagePoint(
                package=package,
                point=point
            )
            for point in data['points']
        ])

    if update:

        ServicePackage.objects.filter(
            service=service
        ).exclude(
            id__in=retained_package_ids
        ).delete()

    # Update service price using the first saved package
    first_package = service.packages.order_by('id').first()

    if first_package:
        service.price = first_package.amount
        service.save(update_fields=['price'])
@login_required(login_url='superadmin_login')
def add_service_page(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        slug = request.POST.get('slug', '').strip()
        category_id = request.POST.get('category_id') or None

        short_description = request.POST.get('short_description', '').strip()
        description = request.POST.get('description', '').strip()
        requirements = request.POST.get('requirements', '').strip()

        # price = request.POST.get('price', 0)
        # compare_price = request.POST.get('compare_price') or None

        duration = int(request.POST.get('duration', 60))
        duration_unit = request.POST.get('duration_unit', 'minutes')

        cover_image = request.FILES.get('cover_image')

        # Service Photos
        uploaded_images = request.FILES.getlist('service_images')

        if len(uploaded_images) > 5:
            messages.error(
                request,
                'You can upload a maximum of 5 service photos.'
            )
            return redirect('add_service_page')

        tags = request.POST.get('tags', '').strip()

        # Service Type & Location
        service_mode = request.POST.get('service_mode', 'offline')

        # Online service-ന് Location Type ആവശ്യമില്ല.
        if service_mode == 'online':
            location_type = 'vendor_shop'  # Model default; online booking-ൽ ഇത് ഉപയോഗിക്കില്ല.
        else:
            location_type = request.POST.get('location_type', '')

        is_home_service = location_type in ['customer_home', 'both']

        location_scope = request.POST.get('location_scope', '') if is_home_service else ''

        service_radius = (
            request.POST.get('service_radius') or None
        ) if is_home_service else None

        # JavaScript hidden input name: service_locations
        location_names = [
            name.strip()
            for name in request.POST.getlist('service_locations')
            if name.strip()
        ]

        # Store provider locations as comma-separated text too
        service_location = ', '.join(location_names)
        # Service Availability
        availability_type = request.POST.get('availability_type', 'all')
        available_days = request.POST.getlist('available_days')
        start_time = request.POST.get('start_time') or None
        end_time = request.POST.get('end_time') or None

        if availability_type != 'custom':
            available_days = []

        # Cancellation Time
        cancellation_time = int(
            request.POST.get('cancellation_time') or 0
        )
        cancellation_unit = request.POST.get(
            'cancellation_unit', 'hours'
        )

        if cancellation_unit not in ['minutes', 'hours', 'days']:
            cancellation_unit = 'hours'

        # Booking Policy
        min_notice = int(request.POST.get('min_notice', 2))
        cancellation_policy = request.POST.get(
            'cancellation_policy', 'flexible'
        )

        status_val = (
            request.POST.get('status_action')
            or request.POST.get('status', 'active')
        )

        if not name:
            messages.error(request, 'Service name is required.')
            return redirect('add_service_page')

        # Validate Service Packages
        package_data, package_error = get_service_packages_from_post(request)

        if package_error:
            messages.error(request, package_error)
            return redirect('add_service_page')
        if not package_data:
            messages.error(request, 'Please add at least one service package.')
            return redirect('add_service_page')
        # Location Validation
        if service_mode not in ['online', 'offline', 'hybrid']:
            messages.error(request, 'Please select a valid Service Mode.')
            return redirect('add_service_page')

        if service_mode != 'online':

            if location_type not in ['vendor_shop', 'customer_home', 'both']:
                messages.error(request, 'Please select a valid Service Location.')
                return redirect('add_service_page')

            if location_type in ['vendor_shop', 'both'] and not location_names:
                messages.error(
                    request,
                    'Please add at least one Service Provider Location.'
                )
                return redirect('add_service_page')

            if location_type in ['customer_home', 'both']:

                if not location_scope:
                    messages.error(request, 'Please select a Home Service Area Type.')
                    return redirect('add_service_page')

                if not service_radius or float(service_radius) <= 0:
                    messages.error(
                        request,
                        'Please enter a valid Home Service Radius.'
                    )
                    return redirect('add_service_page')
        category = (
            ServiceCategory_db.objects.filter(id=category_id).first()
            if category_id else None
        )

        try:
            with transaction.atomic():

                service = Service_db.objects.create(
                    name=name,
                    slug=slug or '',
                    service_category=category,
                    short_description=short_description,
                    description=description,
                    requirements=requirements,
                    # price=price,
                    # compare_price=compare_price,
                    price=package_data[0]['amount'],
                    duration=duration,
                    duration_unit=duration_unit,
                    cover_image=cover_image,
                    tags=tags,
                    is_home_service=is_home_service,
                    location_type=location_type,

                    # Service Type & Location
                    service_mode=service_mode,
                    location_scope=location_scope,
                    service_location=service_location,
                    service_radius=service_radius,

                    # Service Availability
                    availability_type=availability_type,
                    available_days=available_days,
                    start_time=start_time,
                    end_time=end_time,

                    # Cancellation Time
                    cancellation_time=cancellation_time,
                    cancellation_unit=cancellation_unit,

                    # Booking Policy
                    min_notice=min_notice,
                    cancellation_policy=cancellation_policy,

                    status=status_val if status_val in [
                        'active', 'inactive', 'unavailable'
                    ] else 'active',

                    added_by_admin=True,
                )
                if location_type in ['vendor_shop', 'both'] and service_mode != 'online':
                    for location_name in location_names:
                        ServiceLocation_db.objects.create(
                            service=service,
                            location_name=location_name
                        )
                # Save Service Photos
                for img_file in uploaded_images:
                    ServiceImage.objects.create(
                        service=service,
                        image=img_file
                    )

                # Save Service Packages
                save_service_packages(
                    service,
                    package_data
                )

            messages.success(
                request,
                f"Service '{name}' created successfully! ID: {service.service_id}"
            )

            return redirect('admin_services_list')

        except Exception as e:
            messages.error(
                request,
                f"Error creating service: {e}"
            )
            return redirect('add_service_page')

    categories = ServiceCategory_db.objects.filter(
        is_active=True
    ).order_by('name')

    days = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]

    return render(request, 'superadmin/create_service.html', {
        'categories': categories,
        'service': None,
        'is_admin_service': True,
        'packages': [],
        'days': days,
    })

# ----- Edit Service -------

@login_required(login_url='superadmin_login')
def edit_service_page(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    service = get_object_or_404(Service_db, pk=pk)

    categories = ServiceCategory_db.objects.filter(
        is_active=True
    ).order_by('name')

    if request.method == 'POST':

        # Existing Service Images
        existing_images = service.images.all()

        # Images marked for deletion
        delete_image_ids = request.POST.getlist(
            'delete_service_images'
        )

        images_to_delete = existing_images.filter(
            id__in=delete_image_ids
        )

        # Newly uploaded images
        uploaded_images = request.FILES.getlist('service_images')

        # Validate maximum 5 images
        remaining_images_count = (
            existing_images.count() - images_to_delete.count()
        )

        total_images = remaining_images_count + len(uploaded_images)

        if total_images > 5:
            messages.error(
                request,
                f'Maximum 5 service photos allowed. '
                f'You have {remaining_images_count} existing photos. '
                f'You can add only {max(0, 5 - remaining_images_count)} more.'
            )

            return redirect('edit_service_page', pk=service.pk)

        # Validate Service Packages
        package_data, package_error = get_service_packages_from_post(request)

        if package_error:
            messages.error(request, package_error)
            return redirect('edit_service_page', pk=service.pk)
        # Service Type & Location
        service_mode = request.POST.get('service_mode', service.service_mode)

        if service_mode not in ['online', 'offline', 'hybrid']:
            messages.error(request, 'Please select a valid Service Mode.')
            return redirect('edit_service_page', pk=service.pk)

        if service_mode == 'online':
            location_type = 'vendor_shop'
        else:
            location_type = request.POST.get('location_type', '')

        if service_mode != 'online' and location_type not in [
            'vendor_shop', 'customer_home', 'both'
        ]:
            messages.error(request, 'Please select a valid Service Location.')
            return redirect('edit_service_page', pk=service.pk)

        # Get Service Provider Locations
        location_names = [
            name.strip()
            for name in request.POST.getlist('service_locations')
            if name.strip()
        ]

        if service_mode == 'online':
            location_names = []

        elif location_type in ['vendor_shop', 'both'] and not location_names:
            messages.error(
                request,
                'Please add at least one Service Provider Location.'
            )
            return redirect('edit_service_page', pk=service.pk)

        # Home Service Details
        if service_mode != 'online' and location_type in ['customer_home', 'both']:

            location_scope = request.POST.get('location_scope', '')
            service_radius = request.POST.get('service_radius') or None

            if not location_scope:
                messages.error(request, 'Please select a Home Service Area Type.')
                return redirect('edit_service_page', pk=service.pk)

            if not service_radius or float(service_radius) <= 0:
                messages.error(
                    request,
                    'Please enter a valid Home Service Radius.'
                )
                return redirect('edit_service_page', pk=service.pk)

        else:
            location_scope = ''
            service_radius = None
        try:
            with transaction.atomic():

                # Basic Information
                service.name = request.POST.get(
                    'name', service.name
                ).strip()

                service.slug = request.POST.get(
                    'slug', service.slug
                ).strip() or service.slug

                service.short_description = request.POST.get(
                    'short_description', ''
                ).strip()

                service.description = request.POST.get(
                    'description', ''
                ).strip()

                service.requirements = request.POST.get(
                    'requirements', ''
                ).strip()

                # Category
                category_id = request.POST.get('category_id') or None

                if category_id:
                    service.service_category = ServiceCategory_db.objects.filter(
                        id=category_id,
                        is_active=True
                    ).first()
                else:
                    service.service_category = None
                # Pricing
                service.compare_price = request.POST.get(
                    'compare_price'
                ) or None
                # Pricing
                # service.price = request.POST.get(
                #     'price', service.price
                # )

                # service.compare_price = request.POST.get(
                #     'compare_price'
                # ) or None

                # Duration
                service.duration = int(
                    request.POST.get('duration', service.duration)
                )

                service.duration_unit = request.POST.get(
                    'duration_unit', service.duration_unit
                )

                # Tags
                service.tags = request.POST.get(
                    'tags', service.tags
                ).strip()
                # Service Delivery
                service.service_mode = service_mode
                service.location_type = location_type

                service.is_home_service = (
                    service_mode != 'online'
                    and location_type in ['customer_home', 'both']
                )

                # Service Type & Location
                service.location_scope = location_scope
                service.service_location = ', '.join(location_names)
                service.service_radius = service_radius
                # Service Delivery
                # service.location_type = request.POST.get(
                #     'location_type', service.location_type
                # )

                # Service Type & Location
                # service.service_mode = request.POST.get(
                #     'service_mode', service.service_mode
                # )

                # service.location_scope = request.POST.get(
                #     'location_scope', ''
                # )

               # Multiple Service Locations
                # location_names = [
                #     name.strip()
                #     for name in request.POST.getlist('service_locations')
                #     if name.strip()
                # ]

                # Keep the existing single-location field synchronized
                service.service_location = ', '.join(location_names)

                service.service_radius = request.POST.get(
                    'service_radius'
                ) or None

                # service.is_home_service = (
                #     service.service_mode in ['offline', 'hybrid']
                #     and request.POST.get('is_home_service') == 'True'
                # )

                # Service Availability
                service.availability_type = request.POST.get(
                    'availability_type', 'all'
                )

                service.available_days = (
                    request.POST.getlist('available_days')
                    if service.availability_type == 'custom'
                    else []
                )

                service.start_time = request.POST.get(
                    'start_time'
                ) or None

                service.end_time = request.POST.get(
                    'end_time'
                ) or None

                # Cancellation Time
                service.cancellation_time = int(
                    request.POST.get('cancellation_time') or 0
                )

                cancellation_unit = request.POST.get(
                    'cancellation_unit', 'hours'
                )

                if cancellation_unit not in ['minutes', 'hours', 'days']:
                    cancellation_unit = 'hours'

                service.cancellation_unit = cancellation_unit

                # Booking Policy
                service.min_notice = int(
                    request.POST.get('min_notice', service.min_notice)
                )

                service.cancellation_policy = request.POST.get(
                    'cancellation_policy',
                    service.cancellation_policy
                )

                # Status
                status_val = request.POST.get(
                    'status_action',
                    service.status
                )

                if status_val in [
                    'active', 'inactive', 'unavailable'
                ]:
                    service.status = status_val

                # Cover Image
                if 'cover_image' in request.FILES:
                    service.cover_image = request.FILES['cover_image']
                # Save Service Details
                service.save()

                # Update Service Locations
                ServiceLocation_db.objects.filter(service=service).delete()

                if service_mode != 'online' and location_type in ['vendor_shop', 'both']:

                    for location_name in location_names:
                        ServiceLocation_db.objects.create(
                            service=service,
                            location_name=location_name
                        )

                # Update Service Packages
                save_service_packages(
                    service,
                    package_data,
                    update=True
                )

                # Delete selected existing images
                images_to_delete.delete()

                # Save newly uploaded images
                for img_file in uploaded_images:
                    ServiceImage.objects.create(
                        service=service,
                        image=img_file
                    )

            messages.success(
                request,
                f"Service '{service.name}' updated successfully!"
            )

            if service.added_by_admin:
                return redirect('admin_services_list')
            else:
                return redirect('vendor_services_list')

        except Exception as e:
            messages.error(
                request,
                f"Error updating service: {e}"
            )
            return redirect('edit_service_page', pk=service.pk)

    # Load Existing Packages
    packages = ServicePackage.objects.filter(
        service=service
    ).prefetch_related('points')

    # Load Existing Service Locations
    service_locations = service.service_locations.all()

    days = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]

    return render(
        request,
        'superadmin/create_service.html',
        {
            'service': service,
            'service_locations': service_locations,
            'categories': categories,
            'is_admin_service': service.added_by_admin,
            'service_images': service.images.all(),
            'packages': packages,
            'days': days,
        }
    )


# ------ detele services-----------
@login_required(login_url='superadmin_login')
def delete_service(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    if request.method != 'POST':
        return redirect('admin_services_list')

    service = get_object_or_404(Service_db, pk=pk)

    name = service.name
    is_admin_service = service.added_by_admin

    service.delete()

    messages.success(request, f"Service '{name}' deleted.")

    if is_admin_service:
        return redirect('admin_services_list')
    else:
        return redirect('vendor_services_list')


# -------- service details------
@login_required(login_url='superadmin_login')
def service_detail(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    service = get_object_or_404(
        Service_db.objects.select_related(
            'service_category',
            'vendor'
        ).prefetch_related(
            'images',
            'service_locations',
            'packages__points'
        ),
        pk=pk
    )

    tags_list = [
        tag.strip()
        for tag in service.tags.split(',')
        if tag.strip()
    ] if service.tags else []

    context = {
        'service': service,
        'tags_list': tags_list,
        'service_images': service.images.all(),
        'service_locations': service.service_locations.all(),
        'packages': service.packages.all(),
    }

    return render(
        request,
        'superadmin/service_detail.html',
        context
    )

# ---------------- SERVICE BOOKINGS ----------------

from datetime import datetime, timedelta
from django.db.models import Q, Sum, Exists, OuterRef
from django.utils import timezone
from django.http import HttpResponse
import csv


def _service_bookings_list(request, is_vendor_booking):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    if is_vendor_booking:
        base_qs = ServiceBooking_db.objects.filter(
            service__added_by_admin=False
        )
        page_title = "Vendor Bookings"
        booking_url_name = "admin_vendor_bookings"
    else:
        base_qs = ServiceBooking_db.objects.filter(
            service__added_by_admin=True
        )
        page_title = "Admin Bookings"
        booking_url_name = "admin_bookings"

    bookings = base_qs.select_related(
        'customer', 'vendor', 'service'
    ).order_by('-created_at')

    # Filters
    search = request.GET.get('search', '').strip()
    service_filter = request.GET.get('service', '').strip()
    status_filter = request.GET.get('status', '').strip()
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()

    if search:
        bookings = bookings.filter(
            Q(booking_id__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(customer__phone__icontains=search) |
            Q(service_name__icontains=search)
        )

    if service_filter:
        bookings = bookings.filter(service_id=service_filter)

    if status_filter:
        bookings = bookings.filter(booking_status=status_filter)

    if date_from:
        try:
            parsed_from = datetime.strptime(date_from, '%Y-%m-%d').date()
            bookings = bookings.filter(created_at__date__gte=parsed_from)
        except ValueError:
            date_from = ''

    if date_to:
        try:
            parsed_to = datetime.strptime(date_to, '%Y-%m-%d').date()
            bookings = bookings.filter(created_at__date__lte=parsed_to)
        except ValueError:
            date_to = ''

    # KPI cards - based on all bookings in this category
    total_bookings = base_qs.count()
    confirmed_bookings = base_qs.filter(
        booking_status='confirmed'
    ).count()
    pending_bookings = base_qs.filter(
        booking_status='pending'
    ).count()
    completed_bookings = base_qs.filter(
        booking_status='completed'
    ).count()

    services = Service_db.objects.filter(
        added_by_admin=not is_vendor_booking
    ).order_by('name')

    context = {
        'bookings': bookings,
        'services': services,
        'page_title': page_title,
        'booking_url_name': booking_url_name,
        'is_vendor_booking': is_vendor_booking,

        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'pending_bookings': pending_bookings,
        'completed_bookings': completed_bookings,

        'selected_service': service_filter,
        'selected_status': status_filter,
        'search': search,
        'date_from': date_from,
        'date_to': date_to,

        'booking_statuses': ServiceBooking_db.BOOKING_STATUS_CHOICES,
    }

    # Export filtered bookings
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        filename = 'vendor_bookings.csv' if is_vendor_booking else 'admin_bookings.csv'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow([
            'Booking ID', 'Customer', 'Phone', 'Service',
            'Package', 'Amount', 'Status', 'Booking Date'
        ])

        for booking in bookings:
            writer.writerow([
                booking.booking_id,
                booking.customer.full_name if booking.customer else 'Guest',
                booking.customer.phone if booking.customer else '',
                booking.service_name,
                getattr(booking, 'package_name', ''),
                booking.total_amount,
                booking.get_booking_status_display(),
                booking.created_at.strftime('%d-%m-%Y %H:%M')
            ])

        return response
    # =================================
    # EXPORT FILTERED BOOKINGS (EXCEL)
    # =================================

    if request.GET.get('export') == '1':

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = 'Service Bookings'

        headers = [
            'Booking ID',
            'Customer Name',
            'Phone',
            'Service',
            'Package',
            'Amount',
            'Booking Status',
            'Booking Date',
        ]

        worksheet.append(headers)

        for booking in bookings:
            worksheet.append([
                booking.booking_id,

                booking.customer.full_name
                if booking.customer else 'Guest',

                booking.customer.phone
                if booking.customer else '',

                booking.service_name,

                getattr(booking, 'package_name', ''),

                float(booking.total_amount or 0),

                booking.get_booking_status_display(),

                booking.created_at.strftime('%d-%m-%Y %H:%M')
                if booking.created_at else '',
            ])

        # Header styling

        for cell in worksheet[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(
                start_color='4472C4',
                end_color='4472C4',
                fill_type='solid'
            )
            cell.alignment = Alignment(horizontal='center')

        # Column widths
        column_widths = {
            'A': 22,
            'B': 25,
            'C': 18,
            'D': 25,
            'E': 20,
            'F': 15,
            'G': 20,
            'H': 22,
        }

        for column, width in column_widths.items():
            worksheet.column_dimensions[column].width = width

        worksheet.freeze_panes = 'A2'
        worksheet.auto_filter.ref = worksheet.dimensions

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        filename = (
            'Vendor_Bookings.xlsx'
            if is_vendor_booking
            else 'Admin_Bookings.xlsx'
        )

        response['Content-Disposition'] = (
            f'attachment; filename="{filename}"'
        )

        workbook.save(response)

        return response
    return render(
        request,
        'superadmin/service_bookings.html',
        context
    )

@login_required(login_url='superadmin_login')
def admin_bookings(request):
    return _service_bookings_list(request, False)


@login_required(login_url='superadmin_login')
def vendor_bookings(request):
    return _service_bookings_list(request, True)


@login_required(login_url='superadmin_login')
def service_booking_detail(request, pk):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    booking = get_object_or_404(
        ServiceBooking_db.objects.select_related(
            'customer',
            'vendor',
            'service',
            'service__service_category',
            'vendor__plan',
            'package'
        ),
        pk=pk
    )

    is_admin_service = bool(
        booking.booking_source == 'admin'
    )

    # ----------------------------------
    # HANDLE POST REQUESTS
    # ----------------------------------
    if request.method == 'POST':

        action = request.POST.get('action', '').strip()

        # Vendor Booking: Admin cannot update
        if not is_admin_service:
            messages.error(
                request,
                'Vendor service bookings can only be updated by the vendor.'
            )
            return redirect(
                'service_booking_detail',
                pk=booking.pk
            )

        
        # ----------------------------------
        # ADD / EDIT ADDITIONAL CHARGE
        # ----------------------------------
        if action == 'update_addon':

            try:
                addon_amount = Decimal(
                    request.POST.get('addon_amount', '0').strip()
                )

                addon_reason = request.POST.get(
                    'addon_reason', ''
                ).strip()

                if addon_amount < 0:
                    raise ValueError(
                        'Additional charge cannot be negative.'
                    )

                if addon_amount > 0 and not addon_reason:
                    raise ValueError(
                        'Please enter the reason for additional charge.'
                    )

                with transaction.atomic():

                    # SAVE ADDITIONAL CHARGES
                    booking.addon_amount = addon_amount
                    booking.addon_reason = (
                        addon_reason if addon_amount > 0 else ''
                    )

                    # GET BASE AMOUNT
                    if booking.package_id:
                        base_amount = (
                            booking.package_price
                            if booking.package_price is not None
                            else booking.package.amount
                        )
                    else:
                        base_amount = booking.service_price

                    base_amount = base_amount or Decimal('0.00')

                    # GET DISCOUNT AMOUNT
                    discount_amount = (
                        booking.discount_amount or Decimal('0.00')
                    )

                    # CALCULATE FINAL PACKAGE PRICE
                    final_package_price = base_amount - discount_amount

                    # ADD ADDITIONAL CHARGES
                    booking.total_amount = (
                        final_package_price + addon_amount
                    )

                    # SAVE ALL AMOUNT DETAILS
                    booking.save(update_fields=[
                        'addon_amount',
                        'addon_reason',
                        'total_amount',
                        'updated_at'
                    ])

                    # RECALCULATE COMMISSION
                    booking.calculate_commission()


                messages.success(
                    request,
                    'Additional charge updated successfully.'
                )

            except (InvalidOperation, ValueError) as e:
                messages.error(request, str(e))

            return redirect(
                'service_booking_detail',
                pk=booking.pk
            )


        # ----------------------------------
        # UPDATE BOOKING STATUS
        # ----------------------------------
        elif action == 'update_status':

            new_status = request.POST.get(
                'booking_status', ''
            ).strip()

            description = request.POST.get(
                'description', ''
            ).strip()

            image = request.FILES.get('image')

            valid_statuses = dict(
                ServiceBooking_db.BOOKING_STATUS_CHOICES
            )

            if new_status not in valid_statuses:
                messages.error(
                    request,
                    'Please select a valid booking status.'
                )
                return redirect(
                    'service_booking_detail',
                    pk=booking.pk
                )

            if not description:
                messages.error(
                    request,
                    'Please enter update remarks.'
                )
                return redirect(
                    'service_booking_detail',
                    pk=booking.pk
                )

            old_status = booking.booking_status

            try:
                with transaction.atomic():

                    booking.booking_status = new_status
                    booking.updated_at = timezone.now()

                    booking.save(update_fields=[
                        'booking_status',
                        'updated_at'
                    ])

                    ServiceBookingProgress_db.objects.create(
                        booking=booking,
                        booking_status=new_status,
                        description=description,
                        image=image
                    )

                    ServiceBookingStatusHistory_db.objects.create(
                        booking=booking,
                        old_status=old_status,
                        new_status=new_status,
                        changed_by=request.user,
                        note=description
                    )

                messages.success(
                    request,
                    'Booking progress updated successfully.'
                )

            except Exception as e:
                messages.error(
                    request,
                    f'Unable to update booking: {str(e)}'
                )

            return redirect(
                'service_booking_detail',
                pk=booking.pk
            )

        else:
            messages.error(request, 'Invalid action.')
            return redirect(
                'service_booking_detail',
                pk=booking.pk
            )

    # ----------------------------------
    # AMOUNT DETAILS
    # ----------------------------------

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

    booking_package_final = base_amount - discount_amount

    display_total_amount = (
        booking.total_amount or Decimal('0.00')
    )

    # ----------------------------------
    # COMMISSION DETAILS
    # ----------------------------------

    display_commission_rate = booking.commission_rate or Decimal('0.00')

    display_admin_commission = booking.admin_commission or Decimal('0.00')

    display_vendor_amount = booking.vendor_amount or Decimal('0.00')

    # ----------------------------------
    # OTHER DETAILS
    # ----------------------------------

    progress_updates = booking.progress_updates.all().order_by(
        '-created_at'
    )

    context = {
        'booking': booking,
        'progress_updates': progress_updates,
        'booking_statuses': ServiceBooking_db.BOOKING_STATUS_CHOICES,
        'is_admin_service': is_admin_service,

        'display_total_amount': display_total_amount,

        'display_commission_rate': display_commission_rate,
        'display_admin_commission': display_admin_commission,
        'display_vendor_amount': display_vendor_amount,
        'booking_package_final' :booking_package_final,
    }

    return render(
        request,
        'superadmin/service_booking_detail.html',
        context
    )


# @login_required(login_url='superadmin_login')
# def service_booking_detail(request, pk):

#     if not (request.user.is_superuser or request.user.is_staff):
    #     return redirect('superadmin_login')

    # booking = get_object_or_404(
    #     ServiceBooking_db.objects.select_related(
    #         'customer',
    #         'vendor',
    #         'service',
    #         'service__service_category'
    #     ),
    #     pk=pk
    # )

    # # UPDATE BOOKING STATUS
    # if request.method == 'POST':

    #     new_status = request.POST.get('booking_status', '').strip()
    #     description = request.POST.get('description', '').strip()
    #     image = request.FILES.get('image')

    #     valid_statuses = dict(ServiceBooking_db.BOOKING_STATUS_CHOICES)

    #     if new_status not in valid_statuses:
    #         messages.error(request, 'Please select a valid booking status.')
    #         return redirect('service_booking_detail', pk=booking.pk)

    #     if not description:
    #         messages.error(request, 'Please enter update remarks.')
    #         return redirect('service_booking_detail', pk=booking.pk)

    #     old_status = booking.booking_status

    #     try:
    #         with transaction.atomic():

    #             # Update main booking status
    #             booking.booking_status = new_status
    #             booking.updated_at = timezone.now()
    #             booking.save(update_fields=[
    #                 'booking_status',
    #                 'updated_at'
    #             ])

    #             # Save progress update and optional image
    #             progress = ServiceBookingProgress_db.objects.create(
    #                 booking=booking,
    #                 booking_status=new_status,
    #                 description=description,
    #                 image=image
    #             )

    #             # Save status history
    #             ServiceBookingStatusHistory_db.objects.create(
    #                 booking=booking,
    #                 old_status=old_status,
    #                 new_status=new_status,
    #                 changed_by=request.user,
    #                 note=description
    #             )

    #         messages.success(request, 'Booking progress updated successfully.')

    #     except Exception as e:
    #         messages.error(request, f'Unable to update booking: {str(e)}')

    #     return redirect('service_booking_detail', pk=booking.pk)

    # progress_updates = booking.progress_updates.all().order_by('-created_at')

    # context = {
    #     'booking': booking,
    #     'progress_updates': progress_updates,
    #     'booking_statuses': ServiceBooking_db.BOOKING_STATUS_CHOICES,
    # }

    # return render(
    #     request,
    #     'superadmin/service_booking_detail.html',
    #     context
    # )

# ------------------ SERVICE CATEGORIES ------------------

@login_required(login_url='superadmin_login')
def service_category(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')

    categories = ServiceCategory_db.objects.prefetch_related('services').all()

    if search:
        categories = categories.filter(name__icontains=search)

    if status_filter == 'active':
        categories = categories.filter(is_active=True)

    elif status_filter == 'inactive':
        categories = categories.filter(is_active=False)

    context = {
        'page_title': 'Service Categories',
        'categories': categories,
        'search': search,
        'status_filter': status_filter,
        'total_categories': ServiceCategory_db.objects.count(),
        'active_count': ServiceCategory_db.objects.filter(is_active=True).count(),
        'inactive_count': ServiceCategory_db.objects.filter(is_active=False).count(),
        'total_services': Service_db.objects.count(),
    }

    return render(request, 'superadmin/service_category.html', context)


@login_required(login_url='superadmin_login')
def service_category_add(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '')
        order = request.POST.get('order', 0)
        is_active = request.POST.get('is_active', 'true') == 'true'
        icon = request.FILES.get('icon')

        if not name:
            messages.error(request, "Category name is required.")
            return redirect('service_category')

        cat = ServiceCategory_db(
            name=name,
            description=description,
            order=order,
            is_active=is_active,
        )

        if icon:
            cat.icon = icon

        cat.save()

        messages.success(request, f"Category '{name}' created successfully.")

    return redirect('service_category')


@login_required(login_url='superadmin_login')
def service_category_edit(request, category_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    cat = get_object_or_404(ServiceCategory_db, id=category_id)

    if request.method == 'POST':

        cat.name = request.POST.get('name', '').strip()
        cat.description = request.POST.get('description', '')
        cat.order = request.POST.get('order') or 0
        cat.is_active = request.POST.get('is_active') == 'true'

        # Remove existing icon if requested
        if request.POST.get('remove_icon') == 'true':
            if cat.icon:
                cat.icon.delete(save=False)
                cat.icon = None

        # Upload new icon / replace old icon
        new_icon = request.FILES.get('icon')

        if new_icon:
            if cat.icon:
                cat.icon.delete(save=False)

            cat.icon = new_icon

        # Regenerate slug
        cat.slug = ''

        cat.save()

        messages.success(
            request,
            f"Category '{cat.name}' updated successfully."
        )

    return redirect('service_category')


@login_required(login_url='superadmin_login')
def service_category_delete(request, category_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    if request.method != 'POST':
        return redirect('service_category')

    cat = get_object_or_404(ServiceCategory_db, id=category_id)

    name = cat.name
    cat.delete()

    messages.success(request, f"Category '{name}' deleted.")

    return redirect('service_category')


# ------------Banner--------

@login_required(login_url='superadmin_login')
def admin_banner(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    banners = Banner_db.objects.filter(
        vendor__isnull=True
    ).prefetch_related(
        'products',
        'services'
    )

    # Get all banners for statistics
    all_banners = list(banners.order_by('-created_at'))

    active_banners = sum(
        1 for banner in all_banners
        if banner.display_status == 'Active'
    )

    upcoming_banners = sum(
        1 for banner in all_banners
        if banner.display_status == 'Scheduled'
    )

    expired_banners = sum(
        1 for banner in all_banners
        if banner.display_status == 'Expired'
    )

    # Search
    search = request.GET.get('search', '').strip()

    if search:
        all_banners = [
            banner for banner in all_banners
            if search.lower() in banner.title.lower()
        ]

    # Status Filter
    status = request.GET.get('status', '')

    if status in ['active', 'scheduled', 'expired']:

        status_map = {
            'active': 'Active',
            'scheduled': 'Scheduled',
            'expired': 'Expired',
        }

        selected_status = status_map[status]

        all_banners = [
            banner for banner in all_banners
            if banner.display_status == selected_status
        ]

    # Sort
    sort = request.GET.get('sort', '-created_at')

    if sort == 'created_at':
        all_banners.sort(key=lambda x: x.created_at)

    elif sort == 'title':
        all_banners.sort(key=lambda x: x.title.lower())

    elif sort == '-title':
        all_banners.sort(
            key=lambda x: x.title.lower(),
            reverse=True
        )

    else:
        sort = '-created_at'
        all_banners.sort(
            key=lambda x: x.created_at,
            reverse=True
        )

    context = {
        'banners': all_banners,
        'total_banners': len(all_banners),

        'active_banners': active_banners,
        'upcoming_banners': upcoming_banners,
        'expired_banners': expired_banners,

        'search': search,
        'selected_status': status,
        'selected_sort': sort,
    }

    return render(
        request,
        'superadmin/admin_banner.html',
        context
    )


@login_required(login_url='superadmin_login')
def admin_banner_add(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    # Only Admin-created products and services
    products = Product.objects.filter(
        added_by_admin=True
    ).order_by('-created_at')

    services = Service_db.objects.filter(
        added_by_admin=True
    ).order_by('-created_at')

    if request.method == 'POST':
        try:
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

            # Basic validation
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

            # Image validation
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

            # Priority validation
            if banner_type == 'priority':
                valid_positions = [str(position) for position, label in Banner_db.POSITION_CHOICES]

                if order_id not in valid_positions:
                    raise ValueError("Please select a valid display position.")

                if priority not in ['high', 'medium', 'low']:
                    raise ValueError("Please select a valid priority level.")

            # Product / Service selection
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

            # Create Admin Banner
            banner = Banner_db(
                vendor=None,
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
                status='approved',
                payment_status='not_required',
            )

            banner.full_clean()
            banner.save()

            if selection_type == 'products':
                banner.products.set(selected_products)
            else:
                banner.services.add(selected_service)

            messages.success(
                request,
                "Banner added successfully.",
                extra_tags="banner"
            )

            return redirect('admin_banner_detail', banner_id=banner.id)

        except (ValueError, InvalidOperation, ValidationError) as e:
            messages.error(
                request,
                str(e),
                extra_tags="banner"
            )

    return render(
        request,
        'superadmin/admin_banner_add.html',
        {
            'products': products,
            'services': services,
            'position_choices': Banner_db.POSITION_CHOICES,
            'priority_choices': Banner_db.PRIORITY_CHOICES,
        }
    )

@login_required(login_url='superadmin_login')
def admin_banner_detail(request, banner_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    banner = get_object_or_404(
        Banner_db.objects.select_related(
            'vendor'
        ).prefetch_related(
            'products',
            'services'
        ),
        id=banner_id
    )

    today = timezone.localdate()

    return render(
        request,
        'superadmin/admin_banner_detail.html',
        {
            'banner': banner,
            'today': today,
        }
    )


@login_required(login_url='superadmin_login')
def admin_banner_edit(request, banner_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    banner = get_object_or_404(
        Banner_db,
        id=banner_id,
        vendor__isnull=True
    )

    if request.method == 'POST':

        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')

        has_error = False

        # BASIC VALIDATION
        if not title:
            messages.error(
                request,
                "Please enter banner title.",
                extra_tags="banner"
            )
            has_error = True

        elif not description:
            messages.error(
                request,
                "Please enter banner description.",
                extra_tags="banner"
            )
            has_error = True

        # IMAGE VALIDATION
        if image:

            if image.size > 5 * 1024 * 1024:
                messages.error(
                    request,
                    "Image size must not exceed 5 MB.",
                    extra_tags="banner"
                )
                has_error = True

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
                has_error = True

            else:
                try:
                    img = Image.open(image)

                    if img.size != (1950, 750):
                        messages.error(
                            request,
                            "Image dimensions must be exactly 1950 × 750 pixels.",
                            extra_tags="banner"
                        )
                        has_error = True
                    else:
                        banner.image = image

                except Exception:
                    messages.error(
                        request,
                        "Invalid image file.",
                        extra_tags="banner"
                    )
                    has_error = True

                finally:
                    image.seek(0)

        # SAVE
        if not has_error:

            banner.title = title
            banner.description = description

            # Admin banner approval status remains unchanged

            banner.save(update_fields=[
                'title',
                'description',
                'image',
                'updated_at'
            ])

            messages.success(
                request,
                "Banner updated successfully.",
                extra_tags="banner"
            )

            return redirect('admin_banner')

    return render(
        request,
        'superadmin/admin_banner_edit.html',
        {
            'banner': banner
        }
    )


@login_required(login_url='superadmin_login')
@require_POST
def admin_banner_delete(request, banner_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    banner = get_object_or_404(
        Banner_db,
        id=banner_id,
        vendor__isnull=True
    )

    # Delete banner image from media folder
    if banner.image:
        banner.image.delete(save=False)

    banner.delete()

    messages.success(
        request,
        "Banner deleted successfully.",
        extra_tags="banner"
    )

    return redirect('admin_banner')

@login_required(login_url='superadmin_login')
def admin_banner_resubmit(request, banner_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    banner = get_object_or_404(
        Banner_db,
        id=banner_id,
        vendor__isnull=True
    )

    today = timezone.localdate()
    # Only expired banners can be resubmitted
    if banner.end_date >= timezone.localdate():
        messages.error(request, "Only expired banners can be resubmitted.")
        return redirect('admin_banner')

    products = Product.objects.filter(
        added_by_admin=True
    ).order_by('-created_at')

    services = Service_db.objects.filter(
        added_by_admin=True
    ).order_by('-created_at')

    if request.method == 'POST':
        try:
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()

            offer_type = request.POST.get('offer_type')
            offer_amount = Decimal(request.POST.get('offer_amount') or '0')

            banner_type = request.POST.get('banner_type')
            priority = (
                request.POST.get('priority')
                if banner_type == 'priority'
                else 'medium'
            )

            order_id = (
                request.POST.get('order_id')
                if banner_type == 'priority'
                else None
            )

            start_date = parse_date(request.POST.get('start_date', ''))
            end_date = parse_date(request.POST.get('end_date', ''))

            selection_type = request.POST.get('selection_type')
            image = request.FILES.get('image')

            # Basic validation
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
            if end_date < timezone.localdate():
                raise ValueError("Invalid expiry date.")
            
            if banner_type not in ['normal', 'priority']:
                raise ValueError("Please select a valid banner type.")

            # Image validation (only when new image uploaded)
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

            # Priority validation
            if banner_type == 'priority':

                valid_positions = [
                    str(position)
                    for position, label in Banner_db.POSITION_CHOICES
                ]

                if order_id not in valid_positions:
                    raise ValueError("Please select a valid display position.")

                if priority not in ['high', 'medium', 'low']:
                    raise ValueError("Please select a valid priority level.")

            # Product / Service selection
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

            # Update existing banner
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

            # Admin banner does not require approval/payment
            banner.status = 'approved'
            banner.payment_status = 'not_required'

            banner.full_clean()
            banner.save()

            # Update selected products/services
            if selection_type == 'products':
                banner.products.set(selected_products)
                banner.services.clear()
            else:
                banner.products.clear()
                banner.services.set([selected_service])

            messages.success(
                request,
                "Banner resubmitted successfully.",
                extra_tags="banner"
            )

            return redirect('admin_banner_detail', banner_id=banner.id)

        except (ValueError, InvalidOperation, ValidationError) as e:
            messages.error(
                request,
                str(e),
                extra_tags="banner"
            )

    # GET and invalid POST form data
    context = {
        'banner': banner,
        'products': products,
        'services': services,
        'position_choices': Banner_db.POSITION_CHOICES,
        'priority_choices': Banner_db.PRIORITY_CHOICES,
        'selected_product_ids': list(
            banner.products.values_list('id', flat=True)
        ),
        'selected_service_id': banner.services.values_list(
            'id', flat=True
        ).first(),
        'selection_type': (
            'products' if banner.products.exists() else 'services'
        ),
        'is_resubmit': True,
        'today' : today
    }

    return render(
        request,
        'superadmin/admin_banner_resubmit.html',
        context
    )
@login_required(login_url='superadmin_login')
def admin_vendor_banners(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    today = timezone.localdate()

    banners = Banner_db.objects.filter(
        vendor__isnull=False
    ).select_related(
        'vendor'
    ).prefetch_related(
        'products',
        'services'
    )

    # STATISTICS
    all_vendor_banners = Banner_db.objects.filter(
        vendor__isnull=False
    )

    total_banners = all_vendor_banners.count()

    pending_banners = all_vendor_banners.filter(
        status='pending',
        end_date__gte=today
    ).count()

    approved_banners = all_vendor_banners.filter(
        status='approved',
        end_date__gte=today
    ).count()

    rejected_banners = all_vendor_banners.filter(
        status='rejected',
        end_date__gte=today
    ).count()

    expired_banners = all_vendor_banners.filter(
        end_date__lt=today
    ).count()

    # SEARCH
    search = request.GET.get('search', '').strip()

    if search:
        banners = banners.filter(
            Q(title__icontains=search) |
            Q(vendor__legal_name__icontains=search)
        )

    # STATUS FILTER
    status = request.GET.get('status', '')

    if status == 'expired':
        banners = banners.filter(end_date__lt=today)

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
        banners = banners.filter(
            status='rejected',
            end_date__gte=today
        )

    # SORT
    sort = request.GET.get('sort', '-created_at')

    allowed_sorts = [
        '-created_at',
        'created_at',
        'title',
        '-title',
    ]

    if sort not in allowed_sorts:
        sort = '-created_at'

    banners = banners.order_by(sort)

    context = {
        'banners': banners,

        'total_banners': banners.count(),

        'pending_banners': pending_banners,
        'approved_banners': approved_banners,
        'rejected_banners': rejected_banners,
        'expired_banners': expired_banners,

        'search': search,
        'selected_status': status,
        'selected_sort': sort,
    }

    return render(
        request,
        'superadmin/admin_vendor_banners.html',
        context
    )

@login_required(login_url='superadmin_login')
def admin_vendor_banner_detail(request, banner_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    today = timezone.localdate()

    banner = get_object_or_404(
        Banner_db.objects.select_related(
            'vendor'
        ).prefetch_related(
            'products',
            'services'
        ),
        id=banner_id,
        vendor__isnull=False
    )

    context = {
        'banner': banner,
        'products': banner.products.all(),
        'services': banner.services.all(),
        'today': today,
    }

    return render(
        request,
        'superadmin/admin_banner_detail.html',
        context
    )

@login_required(login_url='superadmin_login')
@require_POST
def admin_vendor_banner_approve(request, banner_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    banner = get_object_or_404(
        Banner_db,
        id=banner_id,
        vendor__isnull=False,
        status='pending'
    )

    action = request.POST.get('action')

    # APPROVE
    if action == 'approve':

        today = timezone.localdate()

        # Expiry validation only for approval
        if banner.end_date < today:
            messages.error(
                request,
                "This banner request has expired. Approval is not allowed."
            )
            return redirect(
                'admin_banner_detail',
                banner_id=banner.id
            )

        if banner.banner_type == 'priority':

            try:
                amount = Decimal(
                    request.POST.get('admin_payment_amount', '')
                )

                if not amount.is_finite() or amount <= 0:
                    raise InvalidOperation

            except (InvalidOperation, ValueError):
                messages.error(
                    request,
                    "Please enter a valid payment amount."
                )
                return redirect(
                    'admin_banner_detail',
                    banner_id=banner.id
                )

            banner.admin_payment_amount = amount
            banner.payment_status = 'pending'

        else:
            banner.admin_payment_amount = None
            banner.payment_status = 'not_required'

        banner.status = 'approved'

        messages.success(
            request,
            "Banner request approved successfully."
        )

    # REJECT
    elif action == 'reject':

        banner.status = 'rejected'

        messages.success(
            request,
            "Banner request rejected successfully."
        )

    else:
        messages.error(request, "Invalid action.")
        return redirect(
            'admin_banner_detail',
            banner_id=banner.id
        )

    banner.save()

    return redirect(
        'admin_banner_detail',
        banner_id=banner.id
    )


# ---------Quotations------------


@login_required(login_url='superadmin_login')
def admin_quotations(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    quotations = Quotation_db.objects.filter(
        vendor__isnull=True
    ).exclude(
        status='complete'
    ).select_related(
        'customer', 'product', 'vendor'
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
        quotations = quotations.filter(product_id=product_filter)

    # CUSTOMER FILTER
    customer_filter = request.GET.get('customer', '')

    if customer_filter:
        quotations = quotations.filter(customer_id=customer_filter)

    # STATUS FILTER
    status_filter = request.GET.get('status', '')

    if status_filter:
        quotations = quotations.filter(status=status_filter)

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

    # FILTER DROPDOWN DATA
    all_quotations = Quotation_db.objects.filter(
        vendor__isnull=True
    )

    products = Product.objects.filter(
        id__in=all_quotations.values_list('product_id', flat=True).distinct()
    )

    customers = Customer_db.objects.filter(
        id__in=all_quotations.values_list('customer_id', flat=True).distinct()
    )

    # COUNTS
    total_count = all_quotations.count()
    pending_count = all_quotations.filter(status='pending').count()
    processing_count = all_quotations.filter(status='processing').count()
    completed_count = all_quotations.filter(status='complete').count()

    return render(request, 'superadmin/quotations.html', {
        'quotations': quotations,
        'search': search,
        'product_filter': product_filter,
        'customer_filter': customer_filter,
        'status_filter': status_filter,
        'sort': sort,
        'products': products,
        'customers': customers,
        'total_count': total_count,
        'pending_count': pending_count,
        'processing_count': processing_count,
        'completed_count': completed_count,
    })



@login_required(login_url='superadmin_login')
def admin_vendor_quotations(request):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    quotations = Quotation_db.objects.filter(
        vendor__isnull=False
    ).exclude(
        status='complete'
    ).select_related(
        'customer', 'product', 'vendor'
    )

    # SEARCH
    search = request.GET.get('search', '').strip()

    if search:
        quotations = quotations.filter(
            Q(quotation_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(product__name__icontains=search) |
            Q(vendor__vendor_name__icontains=search)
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

    # FILTER DROPDOWN DATA
    all_quotations = Quotation_db.objects.filter(
        vendor__isnull=False
    )

    products = Product.objects.filter(
        id__in=all_quotations.values_list(
            'product_id', flat=True
        ).distinct()
    )

    customers = Customer_db.objects.filter(
        id__in=all_quotations.values_list(
            'customer_id', flat=True
        ).distinct()
    )

    # SUMMARY COUNTS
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
        'superadmin/vendor_quotations.html',
        {
            'quotations': quotations,
            'search': search,
            'sort': sort,

            'product_filter': product_filter,
            'customer_filter': customer_filter,
            'status_filter': status_filter,

            'products': products,
            'customers': customers,

            'total_count': total_count,
            'pending_count': pending_count,
            'processing_count': processing_count,
            'completed_count': completed_count,
        }
    )

@login_required(login_url='superadmin_login')
def admin_quotation_detail(request, quotation_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    quotation = get_object_or_404(
        Quotation_db.objects.select_related(
            'customer',
            'product',
            'vendor'
        ),
        id=quotation_id
    )

    return render(
        request,
        'superadmin/quotation_detail.html',
        {
            'quotation': quotation,
        }
    )

@login_required(login_url='superadmin_login')
@require_POST
def admin_quotation_status_update(request, quotation_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    quotation = get_object_or_404(
        Quotation_db,
        id=quotation_id,
        vendor__isnull=True
    )

    new_status = request.POST.get('status')

    allowed_transitions = {
        'pending': ['processing'],
        'processing': ['payment'],
        'payment': ['failed', 'proceed'],
    }

    current_status = quotation.status

    if new_status not in allowed_transitions.get(current_status, []):
        messages.error(request, "Invalid quotation status update.")
        return redirect(
            'admin_quotation_detail',
            quotation_id=quotation.id
        )

    quotation.status = new_status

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
        'admin_quotation_detail',
        quotation_id=quotation.id
    )

@login_required(login_url='superadmin_login')
@require_POST
def admin_quotation_convert_to_order(request, quotation_id):

    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    with transaction.atomic():

        quotation = get_object_or_404(
            Quotation_db.objects.select_for_update(),
            id=quotation_id,
            vendor__isnull=True
        )

        # Already converted check
        if quotation.order:
            messages.info(
                request,
                "This quotation is already converted to an order."
            )
            return redirect(
                'admin_quotation_detail',
                quotation_id=quotation.id
            )

        # Validation
        if quotation.status != 'proceed':
            messages.error(
                request,
                "Only Proceed quotations can be converted."
            )
            return redirect(
                'admin_quotation_detail',
                quotation_id=quotation.id
            )

        if quotation.payment_status != 'paid':
            messages.error(
                request,
                "Payment must be completed before conversion."
            )
            return redirect(
                'admin_quotation_detail',
                quotation_id=quotation.id
            )

        if not quotation.customer or not quotation.product:
            messages.error(
                request,
                "Customer or product details are missing."
            )
            return redirect(
                'admin_quotation_detail',
                quotation_id=quotation.id
            )

        customer = quotation.customer
        product = quotation.product

        # Create Order
        order = Order_db.objects.create(
            order_type='admin',
            vendor=None,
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
            vendor=None,

            product_name=product.name,
            product_sku=product.sku,
            product_image=(
                product.cover_image.url
                if product.cover_image else ''
            ),

            unit_price=quotation.unit_price,
            quantity=quotation.quantity,
            discount_amount=0,
            tax_amount=0,
            line_total=quotation.total_amount,
        )

        # Update Quotation
        quotation.order = order
        quotation.status = 'complete'

        quotation.save(
            update_fields=['order', 'status', 'updated_at']
        )

    messages.success(
        request,
        "Quotation successfully converted to order."
    )

    return redirect('order_detail', id=order.id)

@login_required(login_url='superadmin_login')
def vendor_payouts(request, vendor_id):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    from decimal import Decimal
    from datetime import date
    import calendar
    from django.db.models import Sum
    from django.utils import timezone

    vendor = get_object_or_404(Vendor_db.objects.select_related('plan'), id=vendor_id)
    wallet, _ = VendorWallet.objects.get_or_create(vendor=vendor)

    zero = Decimal('0.00')
    monthly = {}

    def get_month(year, month):
        key = (year, month)
        if key not in monthly:
            monthly[key] = {
                'year': year,
                'month': month,
                'month_name': calendar.month_name[month],
                'total_sales': zero,
                'admin_commission': zero,
                'vendor_earnings': zero,
                'banner_charges': zero,
                'total_paid': zero,
                'final_payable': zero,
                'transaction_count': 0,
                'payout_count': 0,
                'is_released': False,
            }
        return monthly[key]

    # PRODUCT ORDERS
    orders = Order_db.objects.filter(
        vendor=vendor,
        order_type='vendor',
        payment_status='paid',
        order_status='delivered'
    ).values('created_at', 'total_amount', 'admin_commission', 'vendor_amount')

    for order in orders:
        delivered = timezone.localtime(order['created_at']).date()
        card = get_month(delivered.year, delivered.month)
        card['total_sales'] += order['total_amount'] or zero
        card['admin_commission'] += order['admin_commission'] or zero
        card['vendor_earnings'] += order['vendor_amount'] or zero
        card['transaction_count'] += 1

    # SERVICE BOOKINGS
    bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        booking_source='vendor',
        booking_status='completed',
        payment_status='paid',
        completed_at__isnull=False
    ).values('completed_at', 'total_amount', 'admin_commission', 'vendor_amount')

    for booking in bookings:
        completed = timezone.localtime(booking['completed_at']).date()
        card = get_month(completed.year, completed.month)
        card['total_sales'] += booking['total_amount'] or zero
        card['admin_commission'] += booking['admin_commission'] or zero
        card['vendor_earnings'] += booking['vendor_amount'] or zero
        card['transaction_count'] += 1

    # BANNER CHARGES (created_at month)
    banners = Banner_db.objects.filter(
        vendor=vendor,
        status='approved',
        payment_status__in=['pending', 'paid'],
        admin_payment_amount__gt=0,
        created_at__isnull=False
    ).values('created_at', 'admin_payment_amount')

    for banner in banners:
        created = timezone.localtime(banner['created_at']).date()
        card = get_month(created.year, created.month)
        card['banner_charges'] += banner['admin_payment_amount'] or zero

    # PAYOUT HISTORY
    payouts = wallet.payouts.all().values('paid_at', 'amount')

    for payout in payouts:
        paid_date = timezone.localtime(payout['paid_at']).date()
        card = get_month(paid_date.year, paid_date.month)
        card['total_paid'] += payout['amount'] or zero
        card['payout_count'] += 1

    # FINAL PAYABLE
    for card in monthly.values():
        card['final_payable'] = (
            card['vendor_earnings']
            - card['banner_charges']
            - card['total_paid']
        )
        card['is_released'] = card['payout_count'] > 0

    years = sorted({year for year, month in monthly.keys()}, reverse=True)
    current_year = timezone.localdate().year

    try:
        selected_year = int(request.GET.get('year', current_year))
        if selected_year < 2000 or selected_year > 2100:
            raise ValueError
    except (ValueError, TypeError):
        selected_year = current_year

    year_cards = [
        card for (year, month), card in sorted(monthly.items(), reverse=True)
        if year == selected_year
    ]

    context = {
        'vendor': vendor,
        'wallet': wallet,
        'year_cards': year_cards,
        'years': years,
        'selected_year': selected_year,
    }

    return render(request, 'superadmin/vendor_payouts.html', context)



@login_required(login_url='superadmin_login')
def vendor_payout_month_detail(request, vendor_id, year, month):
    if not (request.user.is_superuser or request.user.is_staff):
        return redirect('superadmin_login')

    from decimal import Decimal
    from datetime import date, datetime, time
    from calendar import month_name
    from django.db.models import Sum, Q
    from django.utils import timezone

    if month < 1 or month > 12 or year < 2000 or year > 2100:
        messages.error(request, 'Invalid settlement month.')
        return redirect('vendor_payouts', vendor_id=vendor_id)

    vendor = get_object_or_404(Vendor_db, id=vendor_id)
    wallet, _ = VendorWallet.objects.get_or_create(vendor=vendor)

    month_start = date(year, month, 1)
    next_month = date(
        year + (month == 12),
        1 if month == 12 else month + 1,
        1
    )

    start_dt = timezone.make_aware(
        datetime.combine(month_start, time.min)
    )
    end_dt = timezone.make_aware(
        datetime.combine(next_month, time.min)
    )

    zero = Decimal('0.00')

    # PRODUCT ORDERS
    orders = Order_db.objects.filter(
        vendor=vendor,
        order_type='vendor',
        payment_status='paid',
        order_status='delivered',
        created_at__gte=start_dt,
        created_at__lt=end_dt
    ).order_by('-created_at')

    # SERVICE BOOKINGS
    bookings = ServiceBooking_db.objects.filter(
        vendor=vendor,
        booking_source='vendor',
        booking_status='completed',
        payment_status='paid',
        completed_at__gte=start_dt,
        completed_at__lt=end_dt
    ).order_by('-completed_at')

    product_data = orders.aggregate(
        sales=Sum('total_amount'),
        commission=Sum('admin_commission'),
        earnings=Sum('vendor_amount')
    )

    service_data = bookings.aggregate(
        sales=Sum('total_amount'),
        commission=Sum('admin_commission'),
        earnings=Sum('vendor_amount')
    )

    total_sales = (
        (product_data['sales'] or zero) +
        (service_data['sales'] or zero)
    )

    total_commission = (
        (product_data['commission'] or zero) +
        (service_data['commission'] or zero)
    )

    vendor_earnings = (
        (product_data['earnings'] or zero) +
        (service_data['earnings'] or zero)
    )

    # BANNER CHARGES
    banners = Banner_db.objects.filter(
        vendor=vendor,
        status='approved',
        payment_status__in=['pending', 'paid'],
        admin_payment_amount__gt=0,
        created_at__gte=start_dt,
        created_at__lt=end_dt
    ).order_by('-created_at')

    banner_charges = banners.aggregate(
        total=Sum('admin_payment_amount')
    )['total'] or zero

    # MONTHLY PAYOUT HISTORY
    payouts = wallet.payouts.filter(
        Q(settlement_year=year, settlement_month=month) |
        Q(
            settlement_year__isnull=True,
            settlement_month__isnull=True,
            paid_at__gte=start_dt,
            paid_at__lt=end_dt
        )
    ).select_related('paid_by').order_by('-paid_at')

    total_paid = payouts.aggregate(
        total=Sum('amount')
    )['total'] or zero

    final_payable = vendor_earnings - banner_charges - total_paid
    available_payout = max(final_payable, zero)

    context = {
        'vendor': vendor,
        'wallet': wallet,
        'year': year,
        'month': month,
        'month_name': month_name[month],
        'orders': orders,
        'bookings': bookings,
        'banners': banners,
        'payouts': payouts,
        'total_sales': total_sales,
        'total_commission': total_commission,
        'vendor_earnings': vendor_earnings,
        'banner_charges': banner_charges,
        'total_paid': total_paid,
        'final_payable': final_payable,
        'available_payout': available_payout,
        'payment_methods': PayoutHistory.METHOD_CHOICES,
        'is_released': payouts.exists(),
    }

    return render(
        request,
        'superadmin/vendor_payout_month_detail.html',
        context
    )