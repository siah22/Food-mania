from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.conf import settings
from django.db.models import Sum
from .models import UserProfile, Category, Product, Order, OrderItem, OrderStatusUpdate
import json
from decimal import Decimal
from functools import wraps


def admin_required(f):
    @wraps(f)
    def wrap(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        try:
            if request.user.profile.is_admin:
                return f(request, *args, **kwargs)
        except UserProfile.DoesNotExist:
            pass
        messages.error(request, "Access denied.")
        return redirect('home')
    return wrap


def staff_required(f):
    @wraps(f)
    def wrap(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        try:
            p = request.user.profile
            if p.is_admin or p.is_staff_member:
                return f(request, *args, **kwargs)
        except UserProfile.DoesNotExist:
            pass
        messages.error(request, "Access denied.")
        return redirect('home')
    return wrap


def home(request):
    categories = Category.objects.prefetch_related('products').all()
    if request.user.is_authenticated:
        try:
            role = request.user.profile.role
            if role == 'admin':
                return redirect('admin_dashboard')
            elif role in ['kitchen', 'delivery']:
                return redirect('staff_dashboard')
        except UserProfile.DoesNotExist:
            pass
    return render(request, 'home.html', {'categories': categories})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        if password != password2:
            messages.error(request, "Passwords do not match.")
            return render(request, 'register.html')
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken.")
            return render(request, 'register.html')
        user = User.objects.create_user(
            username=username, email=email, password=password,
            first_name=first_name, last_name=last_name
        )
        UserProfile.objects.update_or_create(
            user=user,
            defaults={'role': 'customer', 'phone': phone}
        )
        login(request, user)
        messages.success(request, f"Welcome, {first_name}! You can now order.")
        return redirect('home')
    return render(request, 'register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    next_url = request.GET.get('next', 'home')
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            try:
                role = user.profile.role
                if role == 'admin':
                    return redirect('admin_dashboard')
                elif role in ['kitchen', 'delivery']:
                    return redirect('staff_dashboard')
            except UserProfile.DoesNotExist:
                pass
            return redirect(request.POST.get('next', 'home'))
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, 'login.html', {'next': next_url})


def logout_view(request):
    logout(request)
    # FIX: the cart lives in the browser's localStorage, not the database,
    # so it survives logout. Flag the redirect so base.html's script wipes
    # it — otherwise the next person on this browser (or the same user
    # logging back in later) sees someone else's leftover cart on the
    # landing page before ever signing in.
    return redirect(f"{reverse('home')}?logged_out=1")


@login_required
def checkout(request):
    try:
        if request.user.profile.role != 'customer':
            return redirect('home')
    except UserProfile.DoesNotExist:
        pass

    DODOMA_AREAS = [
        "Makulu", "Kikuyu", "Nzuguni", "Ipagala", "Chamwino",
        "Nkuhungu", "Miyuji", "Vinogelo", "Kikombo", "Ilazo",
        "Msalato", "Chidachi", "Mvumi", "Chinangali", "Haneti",
        "Matumbulu", "Ntyuka", "Mkonze", "Kilimani", "Mandela",
    ]

   # FIXED
    delivery_fees = settings.DELIVERY_FEES
    default_fee = settings.DEFAULT_DELIVERY_FEE
    ctx = {
    'areas': DODOMA_AREAS,
    'delivery_fees': json.dumps(delivery_fees),   # ← serialize to valid JSON string
    'default_fee': default_fee,
    }
    if request.method == 'POST':
        cart_json = request.POST.get('cart_data', '{}')
        delivery_address = request.POST.get('delivery_address', '').strip()
        delivery_area = request.POST.get('delivery_area', '').strip()
        notes = request.POST.get('notes', '').strip()

        try:
            cart = json.loads(cart_json)
        except Exception:
            cart = {}

        if not cart:
            messages.error(request, "Your cart is empty. Please add items first.")
            return render(request, 'checkout.html', ctx)

        if not delivery_address or not delivery_area:
            messages.error(request, "Please provide your delivery address and area.")
            return render(request, 'checkout.html', ctx)

        import uuid as uuid_mod
        subtotal = Decimal('0')
        items_data = []
        for pid, item in cart.items():
            try:
                product = Product.objects.get(id=uuid_mod.UUID(str(pid)), is_available=True)
                qty = int(item['qty']) if isinstance(item, dict) else int(item)
                if qty <= 0:
                    continue
                line = product.price * qty
                subtotal += line
                items_data.append((product, qty, product.price))
            except (Product.DoesNotExist, ValueError, Exception):
                continue

        if not items_data:
            messages.error(request, "None of the items in your cart are available.")
            return render(request, 'checkout.html', ctx)

        fee = Decimal(str(delivery_fees.get(delivery_area, default_fee)))
        total = subtotal + fee

        order = Order.objects.create(
            customer=request.user,
            delivery_address=delivery_address,
            delivery_area=delivery_area,
            subtotal_amount=subtotal,
            delivery_fee=fee,
            total_amount=total,
            notes=notes,
            status='pending',
        )
        order.calculate_delivery_time(settings.RESTAURANT_LAT, settings.RESTAURANT_LNG)

        for product, qty, price in items_data:
            OrderItem.objects.create(order=order, product=product, quantity=qty, unit_price=price)

        OrderStatusUpdate.objects.create(
            order=order, status='pending',
            message='Order placed successfully. Waiting for confirmation.',
            created_by=request.user
        )

        messages.success(request, f"Order #{order.short_id} placed! Estimated delivery: {order.estimated_minutes} minutes.")
        return redirect('order_detail', pk=order.pk)

    return render(request, 'checkout.html', ctx)


@login_required
def customer_dashboard(request):
    try:
        if request.user.profile.role != 'customer':
            return redirect('home')
    except UserProfile.DoesNotExist:
        pass
    active_orders = Order.objects.filter(
        customer=request.user
    ).exclude(status__in=['delivered', 'cancelled']).order_by('-created_at')
    past_orders = Order.objects.filter(
        customer=request.user, status__in=['delivered', 'cancelled']
    ).order_by('-created_at')[:10]
    return render(request, 'customer_dashboard.html', {
        'active_orders': active_orders,
        'past_orders': past_orders,
    })


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.user.profile.role == 'customer' and order.customer != request.user:
        messages.error(request, "Access denied.")
        return redirect('customer_dashboard')
    updates = order.updates.order_by('created_at')
    return render(request, 'order_detail.html', {'order': order, 'updates': updates})


@login_required
def cancel_order(request, pk):
    order = get_object_or_404(Order, pk=pk, customer=request.user)
    if order.can_be_cancelled_by_customer:
        order.status = 'cancelled'
        order.cancelled_at = timezone.now()
        order.save()
        OrderStatusUpdate.objects.create(
            order=order, status='cancelled',
            message='Order cancelled by customer — delivery timeline exceeded.',
            created_by=request.user
        )
        messages.success(request, f"Order #{order.short_id} has been cancelled.")
    else:
        messages.error(request, "This order cannot be cancelled at this time.")
    return redirect('customer_dashboard')


@staff_required
def kitchen_cancel_order(request, pk):
    # FIX: kitchen staff previously had no way to back out of an order
    # they had already accepted/started preparing if an emergency came up
    # (ran out of an ingredient, equipment failure, etc).
    order = get_object_or_404(Order, pk=pk)
    if not order.can_be_cancelled_by_kitchen:
        messages.error(request, "This order can no longer be cancelled from the kitchen.")
        return redirect('staff_dashboard')
    reason = request.POST.get('reason', '').strip()
    order.status = 'cancelled'
    order.cancelled_at = timezone.now()
    order.save()
    OrderStatusUpdate.objects.create(
        order=order, status='cancelled',
        message=f"Cancelled by kitchen staff ({request.user.get_full_name() or request.user.username})"
                + (f": {reason}" if reason else " — emergency in the kitchen."),
        created_by=request.user
    )
    messages.success(request, f"Order #{order.short_id} cancelled.")
    return redirect('staff_dashboard')


@staff_required
def staff_dashboard(request):
    profile = request.user.profile
    if profile.is_delivery:
        my_orders = Order.objects.filter(
            delivery_staff=request.user
        ).exclude(status__in=['delivered', 'cancelled']).order_by('-created_at')
        # FIX: riders should only see meals the kitchen has actually
        # finished (status='ready'), not ones still being cooked.
        available_orders = Order.objects.filter(
            status='ready', delivery_staff=None
        ).order_by('created_at')
        return render(request, 'staff_delivery.html', {
            'my_orders': my_orders,
            'available_orders': available_orders,
        })
    else:
        pending_orders = Order.objects.filter(
            status__in=['pending', 'confirmed']
        ).order_by('created_at')
        preparing_orders = Order.objects.filter(status='preparing').order_by('created_at')
        # FIX: kitchen needs a place to mark a meal as finished, and to see
        # what's already finished and waiting on a rider.
        ready_orders = Order.objects.filter(status='ready').order_by('created_at')
        return render(request, 'staff_kitchen.html', {
            'pending_orders': pending_orders,
            'preparing_orders': preparing_orders,
            'ready_orders': ready_orders,
        })


@staff_required
def accept_delivery(request, pk):
    # FIX: riders pick up meals that are actually ready, not ones still preparing.
    order = get_object_or_404(Order, pk=pk, status='ready', delivery_staff=None)
    order.delivery_staff = request.user
    order.status = 'out_for_delivery'
    order.save()
    OrderStatusUpdate.objects.create(
        order=order, status='out_for_delivery',
        message=f'Order picked up by {request.user.get_full_name() or request.user.username}.',
        created_by=request.user
    )
    messages.success(request, f"Order #{order.short_id} assigned to you.")
    return redirect('staff_dashboard')


@staff_required
def cancel_delivery_assignment(request, pk):
    # FIX: delivery staff previously had no way to back out of a duty they'd
    # already accepted if an emergency came up. This drops the order back
    # into the 'ready' pool so another rider can pick it up.
    order = get_object_or_404(Order, pk=pk, delivery_staff=request.user)
    if not order.can_be_cancelled_by_delivery:
        messages.error(request, "This delivery can no longer be released.")
        return redirect('staff_dashboard')
    reason = request.POST.get('reason', '').strip()
    order.delivery_staff = None
    order.status = 'ready'
    order.save()
    OrderStatusUpdate.objects.create(
        order=order, status='ready',
        message=f"Delivery assignment released by {request.user.get_full_name() or request.user.username}"
                + (f": {reason}" if reason else " — emergency, returned to pickup pool.") ,
        created_by=request.user
    )
    messages.success(request, f"Order #{order.short_id} released back to the pickup pool.")
    return redirect('staff_dashboard')


@staff_required
def confirm_delivery(request, pk):
    order = get_object_or_404(Order, pk=pk, delivery_staff=request.user)
    if request.method == 'POST':
        amount_paid = request.POST.get('amount_paid', '')
        try:
            amount = Decimal(amount_paid)
        except Exception:
            messages.error(request, "Please enter a valid amount.")
            return redirect('staff_dashboard')
        order.status = 'delivered'
        order.amount_paid = amount
        order.delivered_at = timezone.now()
        order.save()
        OrderStatusUpdate.objects.create(
            order=order, status='delivered',
            message=f'Delivered. Amount collected: TSh {amount:,.0f}.',
            created_by=request.user
        )
        messages.success(request, f"Order #{order.short_id} marked as delivered.")
    return redirect('staff_dashboard')


@staff_required
def mark_preparing(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.status in ['pending', 'confirmed']:
        order.status = 'preparing'
        if not order.confirmed_at:
            order.confirmed_at = timezone.now()
        order.save()
        OrderStatusUpdate.objects.create(
            order=order, status='preparing',
            message='Order is being prepared in the kitchen.',
            created_by=request.user
        )
    return redirect('staff_dashboard')


@staff_required
def mark_ready(request, pk):
    # FIX: kitchen staff could accept/start an order but had no way to
    # signal that the meal was actually finished and ready for a rider.
    order = get_object_or_404(Order, pk=pk, status='preparing')
    order.status = 'ready'
    order.ready_at = timezone.now()
    order.save()
    OrderStatusUpdate.objects.create(
        order=order, status='ready',
        message=f"Meal ready — waiting for a delivery rider to pick it up.",
        created_by=request.user
    )
    messages.success(request, f"Order #{order.short_id} marked as ready for pickup.")
    return redirect('staff_dashboard')


@admin_required
def admin_dashboard(request):
    total_orders = Order.objects.count()
    active_orders = Order.objects.exclude(
        status__in=['delivered', 'cancelled']
    ).select_related('customer', 'delivery_staff').order_by('-created_at')
    
    delivered_orders = Order.objects.filter(status='delivered')
    delivered_today = delivered_orders.filter(
        delivered_at__date=timezone.now().date()
    )
    
    # Revenue calculations
    revenue_today = delivered_today.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
    total_revenue = delivered_orders.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
    total_delivery_fees = delivered_orders.aggregate(total=Sum('delivery_fee'))['total'] or Decimal('0')
    total_food_sales = delivered_orders.aggregate(total=Sum('subtotal_amount'))['total'] or Decimal('0')
    
    all_staff = UserProfile.objects.filter(
        role__in=['kitchen', 'delivery', 'admin']
    ).select_related('user')
    
    recent_orders = Order.objects.select_related('customer', 'delivery_staff').order_by('-created_at')[:20]
    
    return render(request, 'admin_dashboard.html', {
        'total_orders': total_orders,
        'active_orders': active_orders,
        'delivered_today': delivered_today.count(),
        'revenue_today': revenue_today,
        'total_revenue': total_revenue,
        'total_delivery_fees': total_delivery_fees,
        'total_food_sales': total_food_sales,
        'all_staff': all_staff,
        'recent_orders': recent_orders,
    })


@admin_required
def manage_users(request):
    all_users = UserProfile.objects.select_related('user').order_by('role', 'user__username')
    return render(request, 'manage_users.html', {'all_users': all_users})


@admin_required
def add_staff(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        role = request.POST.get('role', 'kitchen')

        if role not in ['kitchen', 'delivery', 'admin']:
            messages.error(request, "Invalid role.")
            return redirect('manage_users')

        if User.objects.filter(username=username).exists():
            messages.error(request, f"Username '{username}' already exists.")
            return redirect('manage_users')

        user = User.objects.create_user(
            username=username, email=email, password=password,
            first_name=first_name, last_name=last_name
        )
        UserProfile.objects.update_or_create(
            user=user,
            defaults={'role': role, 'phone': phone}
        )
        messages.success(request, f"{role.title()} '{username}' added successfully.")
    return redirect('manage_users')


@admin_required
def delete_user(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)
    if profile.user == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect('manage_users')
    username = profile.user.username
    profile.user.delete()
    messages.success(request, f"User '{username}' deleted.")
    return redirect('manage_users')


@admin_required
def manage_products(request):
    categories = Category.objects.prefetch_related('products').all()
    return render(request, 'manage_products.html', {'categories': categories})


@admin_required
def add_product(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        category_id = request.POST.get('category', '')
        description = request.POST.get('description', '').strip()
        price = request.POST.get('price', '')
        image = request.FILES.get('image')
        try:
            category = Category.objects.get(pk=category_id)
            Product.objects.create(
                name=name, category=category,
                description=description, price=Decimal(price),
                image=image
            )
            messages.success(request, f"Product '{name}' added.")
        except Exception as e:
            messages.error(request, f"Error: {e}")
    return redirect('manage_products')


@admin_required
def add_category(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        icon = request.POST.get('icon', '🍽️').strip()
        description = request.POST.get('description', '').strip()
        Category.objects.create(name=name, icon=icon, description=description)
        messages.success(request, f"Category '{name}' added.")
    return redirect('manage_products')


@admin_required
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    messages.success(request, f"Product '{name}' deleted.")
    return redirect('manage_products')


@admin_required
def toggle_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.is_available = not product.is_available
    product.save()
    return redirect('manage_products')


@admin_required
def admin_orders(request):
    status_filter = request.GET.get('status', '')
    orders = Order.objects.select_related('customer', 'delivery_staff').order_by('-created_at')
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(request, 'admin_orders.html', {
        'orders': orders,
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    })


def order_status_api(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'forbidden'}, status=403)
    return JsonResponse({
        'status': order.status,
        'minutes_remaining': order.minutes_remaining,
        'is_overdue': order.is_overdue,
        'can_cancel': order.can_be_cancelled_by_customer,
        'deadline': order.deadline.isoformat(),
    })


@admin_required
def upload_product_image(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST' and request.FILES.get('image'):
        if product.image:
            product.image.delete(save=False)
        product.image = request.FILES['image']
        product.save()
        messages.success(request, f"Image updated for '{product.name}'.")
    return redirect('manage_products')


@login_required
def profile_view(request):
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.save()
        
        profile.phone = phone
        profile.address = address
        profile.save()
        
        messages.success(request, "Your profile has been updated successfully.")
        return redirect('profile_view')
        
    return render(request, 'profile.html', {
        'profile': profile,
    })