from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponse
from .models import (
    UserProfile, FoodItem, CartItem, Order, OrderItem, Rating, 
    Notification, SystemSettings, AuditLog, Banner, Review
)
from .forms import (
    UserRegistrationForm, UserProfileUpdateForm, UserAccountForm, 
    AdminUserForm, AdminProfileForm, FoodItemForm, RatingForm,
    PaymentVerificationForm, SystemSettingsForm, NotificationForm,
    SearchForm, OrderFilterForm
)
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Count, Q, Avg
from django.utils import timezone
from datetime import datetime, timedelta
import json
import csv
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from decimal import Decimal

# ✅ Helper function to check if user is admin
LOW_STOCK_THRESHOLD = 10
def is_admin(user):
    return user.is_superuser or user.is_staff

# ✅ Helper function to log admin actions
def log_admin_action(user, action, description, ip_address=None):
    AuditLog.objects.create(
        user=user,
        action=action,
        description=description,
        ip_address=ip_address
    )

# ✅ Helper function to create notification
def create_notification(user, title, message, notification_type, is_broadcast=False):
    Notification.objects.create(
        user=user if not is_broadcast else None,
        title=title,
        message=message,
        notification_type=notification_type,
        is_broadcast=is_broadcast
    )

# Home Page
@never_cache
def home(request):
    from datetime import datetime, timedelta
    from django.db.models import Count, Sum
    
    # Redirect admins away from user home to admin dashboard
    if request.user.is_authenticated and is_admin(request.user):
        return redirect('admin_dashboard')
    
    context = {}
    
    if request.user.is_authenticated:
        # Get user-specific data for personalized home page
        from .models import Order, CartItem, Notification, FoodItem, OrderItem
        
        # Get current time and date
        now = datetime.now()
        hour = now.hour
        
        # Determine time of day greeting
        if 0 <= hour < 5:
            time_of_day = "Late Night"
            greeting = "Burning the midnight oil"
        elif 5 <= hour < 12:
            time_of_day = "Morning"
            greeting = "Good Morning"
        elif 12 <= hour < 17:
            time_of_day = "Afternoon"
            greeting = "Good Afternoon"
        elif 17 <= hour < 21:
            time_of_day = "Evening"
            greeting = "Good Evening"
        else:
            time_of_day = "Night"
            greeting = "Good Evening"
        
        # Get recent orders (last 3)
        recent_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:3]
        
        # Get cart items count
        cart_items_count = CartItem.objects.filter(user=request.user).count()
        cart_total = sum(item.subtotal() for item in CartItem.objects.filter(user=request.user))
        
        # Get recent notifications (last 5)
        recent_notifications = Notification.objects.filter(user=request.user, is_read=False).order_by('-created_at')[:5]
        
        # Get user statistics
        total_orders = Order.objects.filter(user=request.user).count()
        completed_orders = Order.objects.filter(user=request.user, status='completed').count()
        
        # Get featured items for "Popular This Week" section
        featured_items = FoodItem.objects.filter(is_available=True, is_featured=True).order_by('-created_at')[:6]
        
        # Get today's special items (only if marked as special)
        special_items = FoodItem.objects.filter(is_available=True, is_special=True).order_by('-created_at')[:1]
        todays_special_item = special_items.first() if special_items else None
        
        # If no special items, pick the first available item as a fallback
        if not todays_special_item:
            fallback_items = FoodItem.objects.filter(is_available=True).order_by('-created_at')[:1]
            todays_special_item = fallback_items.first() if fallback_items else None
        
        # Debug logging (remove after fixing)
        print(f"Special items count: {special_items.count()}")
        print(f"Fallback items count: {fallback_items.count() if 'fallback_items' in locals() else 0}")
        print(f"Today's special item: {todays_special_item.name if todays_special_item else 'None'}")
        
        # Get most selling items this week (for second banner - hero banner)
        week_ago = now - timedelta(days=7)
        most_selling_items = FoodItem.objects.filter(
            is_available=True,
            orderitem__order__created_at__gte=week_ago,
            orderitem__order__status__in=['pending', 'preparing', 'ready', 'completed']
        ).annotate(
            total_quantity=Sum('orderitem__quantity')
        ).order_by('-total_quantity')[:6]
        
        # Get active banners (keeping for custom admin-created banners)
        active_banners = Banner.objects.filter(is_active=True).order_by('display_order')
        hero_banner = active_banners.filter(banner_type='hero').first()
        todays_special_banner = active_banners.filter(banner_type='special').first()
        
        # Debug logging for banners (remove after fixing)
        print(f"Active banners count: {active_banners.count()}")
        print(f"Hero banner: {hero_banner.title if hero_banner else 'None'}")
        print(f"Today's special banner: {todays_special_banner.title if todays_special_banner else 'None'}")
        if todays_special_banner:
            print(f"Banner type: {todays_special_banner.banner_type}, Is active: {todays_special_banner.is_active}")
        
        # Get user's favorite items (based on order history)
        user_favorite_categories = Order.objects.filter(
            user=request.user, 
            status='completed'
        ).values_list('items__food_item__category', flat=True).distinct()[:3]
        
        # Get recent reviews for home page display
        recent_reviews = Review.objects.filter(
            status='published',
            is_public=True
        ).select_related('user', 'food_item').order_by('-created_at')[:3]
        
        context.update({
            'time_of_day': time_of_day,
            'greeting': greeting,
            'current_date': now.date(),
            'current_time': now.time(),
            'recent_orders': recent_orders,
            'cart_items_count': cart_items_count,
            'cart_total': cart_total,
            'recent_notifications': recent_notifications,
            'total_orders': total_orders,
            'completed_orders': completed_orders,
            'featured_items': featured_items,
            'todays_special_item': todays_special_item,
            'most_selling_items': most_selling_items,
            'hero_banner': hero_banner,
            'todays_special_banner': todays_special_banner,
            'user_favorite_categories': user_favorite_categories,
            'recent_reviews': recent_reviews,
        })
    
    return render(request, 'canteen/home.html', context)

# Simple Session-based Login Page
def login_view(request):
    """Simple session-based login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            # Send admins to admin dashboard
            if user.is_staff or user.is_superuser:
                return redirect('admin_dashboard')
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'canteen/login.html')

# Simple Session-based Signup Page
def signup_view(request):
    """Simple session-based signup"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email', '')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'canteen/signup.html')
        
        user = User.objects.create_user(username=username, password=password, email=email)
        login(request, user)
        messages.success(request, f'Account created successfully! Welcome, {user.username}!')
        return redirect('dashboard')
    
    return render(request, 'canteen/signup.html')

# Simple Session-based Logout
@never_cache
def logout_view(request):
    """Simple session-based logout"""
    # Check if user was admin before logging out
    was_admin = request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser)
    
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    
    response = redirect('admin_login' if was_admin else 'home')
    # Prevent caching of logout page
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response

# Simple Session-based Dashboard
@never_cache
@login_required
def dashboard(request):
    """Simple session-based dashboard"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to access the dashboard.')
        return redirect('login')
    
    # Get data for the dashboard
    try:
        # Optional category filter from query params
        category_filter = request.GET.get('category', '').strip()
        # Get food items (optionally filtered by category)
        base_qs = FoodItem.objects.filter(stock__gt=0, is_available=True)
        if category_filter:
            base_qs = base_qs.filter(category=category_filter)
            food_items = base_qs.order_by('-is_special', '-average_rating')[:8]  # Limit for specific categories
        else:
            food_items = base_qs.order_by('-is_special', '-average_rating')  # Show all for "All Items"
        
        # Get user's recent orders
        recent_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
        
        # Get user's notifications
        notifications = Notification.objects.filter(user=request.user, is_read=False).order_by('-created_at')[:3]
        
        # Get cart items count
        cart_items_count = CartItem.objects.filter(user=request.user).count()
        
        context = {
            'food_items': food_items,
            'recent_orders': recent_orders,
            'notifications': notifications,
            'cart_items_count': cart_items_count,
            'available_items_count': food_items.count(),
            'recent_orders_count': recent_orders.count(),
            'notifications_count': notifications.count(),
            'selected_category': category_filter,
        }
        
    except Exception as e:
        # If there's an error, provide empty data
        context = {
            'food_items': [],
            'recent_orders': [],
            'notifications': [],
            'cart_items_count': 0,
            'available_items_count': 0,
            'recent_orders_count': 0,
            'notifications_count': 0,
        }
    
    return render(request, 'canteen/dashboard.html', context)

# User Orders (My Orders)
@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'canteen/orders.html', {'orders': orders})


# User Notifications
@login_required
def my_notifications(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'canteen/notifications.html', {'notifications': notifications})

# JWT-based Admin Dashboard
@never_cache
@login_required
def admin_dashboard(request):
    """Custom Admin Dashboard with comprehensive data"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Get current date
    today = timezone.now().date()
    
    # Calculate statistics
    today_revenue = Order.objects.filter(
        created_at__date=today,
        status__in=['completed', 'delivered']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    pending_orders = Order.objects.filter(status='pending').count()
    
    low_stock_items = FoodItem.objects.filter(stock__lte=LOW_STOCK_THRESHOLD, is_available=True)
    
    total_users = UserProfile.objects.count()
    
    # Weekly and monthly revenue
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    
    weekly_revenue = Order.objects.filter(
        created_at__date__gte=week_start,
        status__in=['completed', 'delivered']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    monthly_revenue = Order.objects.filter(
        created_at__date__gte=month_start,
        status__in=['completed', 'delivered']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    total_orders = Order.objects.count()
    
    # Recent orders
    recent_orders = Order.objects.select_related('user', 'user__userprofile').order_by('-created_at')[:10]
    
    # Top selling items
    top_selling_items = OrderItem.objects.values('food_item__name').annotate(
        total_quantity=Sum('quantity')
    ).order_by('-total_quantity')[:4]
    
    context = {
        'today_revenue': today_revenue,
        'pending_orders': pending_orders,
        'low_stock_items': low_stock_items,
        'total_users': total_users,
        'weekly_revenue': weekly_revenue,
        'monthly_revenue': monthly_revenue,
        'total_orders': total_orders,
        'recent_orders': recent_orders,
        'top_selling_items': top_selling_items,
    }
    
    return render(request, 'canteen/admin_dashboard.html', context)

# JWT-based Food Management
@login_required
def admin_food_management(request):
    """Custom Admin Food Management with CRUD operations"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Handle form submission for actions from the table (delete/toggle)
    if request.method == 'POST':
        action = request.POST.get('action')
        item_id = request.POST.get('item_id')
        if action in ['delete', 'toggle_availability', 'toggle_special', 'toggle_featured'] and item_id:
            try:
                food_item = FoodItem.objects.get(id=item_id)
                if action == 'delete':
                    food_name = food_item.name
                    food_item.delete()
                    messages.success(request, f'Food item "{food_name}" deleted successfully!')
                elif action == 'toggle_availability':
                    food_item.is_available = not food_item.is_available
                    food_item.save(update_fields=['is_available'])
                    messages.success(request, f'Availability toggled for "{food_item.name}".')
                elif action == 'toggle_special':
                    food_item.is_special = not food_item.is_special
                    food_item.save(update_fields=['is_special'])
                    status = "marked as Today's Special" if food_item.is_special else "removed from Today's Special"
                    messages.success(request, f'"{food_item.name}" {status}.')
                elif action == 'toggle_featured':
                    food_item.is_featured = not food_item.is_featured
                    food_item.save(update_fields=['is_featured'])
                    status = "marked as Featured" if food_item.is_featured else "removed from Featured"
                    messages.success(request, f'"{food_item.name}" {status}.')
                return redirect('admin_food_management')
            except FoodItem.DoesNotExist:
                messages.error(request, 'Food item not found.')
    
    # Get all food items with search and filter
    food_items = FoodItem.objects.all().order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        food_items = food_items.filter(
            Q(name__icontains=search_query) |
            Q(category__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Category filter
    category_filter = request.GET.get('category', '')
    if category_filter:
        food_items = food_items.filter(category=category_filter)
    
    # Availability filter (matches template "availability")
    availability_filter = request.GET.get('availability', '')
    if availability_filter == 'available':
        food_items = food_items.filter(is_available=True)
    elif availability_filter == 'unavailable':
        food_items = food_items.filter(is_available=False)

    # Stock filter (in_stock, low_stock, out_of_stock)
    stock_filter = request.GET.get('stock', '')
    if stock_filter == 'in_stock':
        food_items = food_items.filter(stock__gt=LOW_STOCK_THRESHOLD)
    elif stock_filter == 'low_stock':
        food_items = food_items.filter(stock__gt=0, stock__lte=LOW_STOCK_THRESHOLD)
    elif stock_filter == 'out_of_stock':
        food_items = food_items.filter(stock__lte=0)
    
    # Get unique categories for filter dropdown
    categories = FoodItem.objects.values_list('category', flat=True).distinct()
    
    # Get category choices for template
    category_choices = FoodItem.CATEGORY_CHOICES
    
    context = {
        'food_items': food_items,
        'categories': category_choices,
        'search_query': search_query,
        'category_filter': category_filter,
        'availability_filter': availability_filter,
        'stock_filter': stock_filter,
        'form': FoodItemForm(),
    }
    
    return render(request, 'canteen/admin_food_management.html', context)

# Add Food Item
@login_required
def admin_add_food_item(request):
    """Add new food item"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = FoodItemForm(request.POST, request.FILES)
        if form.is_valid():
            food_item = form.save()
            
            # Log admin action
            log_admin_action(
                user=request.user,
                action='food_create',
                description=f'Food item "{food_item.name}" created'
            )
            
            messages.success(request, f'Food item "{food_item.name}" added successfully!')
            return redirect('admin_food_management')
        else:
            # Ensure optional preparation_time default if missing
            if 'preparation_time' in form.errors and not request.POST.get('preparation_time'):
                data = request.POST.copy()
                data['preparation_time'] = 15
                form = FoodItemForm(data, request.FILES)
                if form.is_valid():
                    food_item = form.save()
                    log_admin_action(
                        user=request.user,
                        action='food_create',
                        description=f'Food item "{food_item.name}" created'
                    )
                    messages.success(request, f'Food item "{food_item.name}" added successfully!')
                    return redirect('admin_food_management')
            # Surface first form error
            err = next(iter(form.errors.values()))[0] if form.errors else 'Please correct the errors below.'
            messages.error(request, err)
    else:
        form = FoodItemForm()
    
    context = {
        'form': form,
        'action': 'Add',
        'categories': FoodItem.CATEGORY_CHOICES,  # Add this line
    }
    return render(request, 'canteen/admin_add_food_item.html', context)

# Edit Food Item
@login_required
def admin_edit_food_item(request, item_id):
    """Edit existing food item"""
    try:
        food_item = FoodItem.objects.get(id=item_id)
        
        if request.method == 'POST':
            form = FoodItemForm(request.POST, request.FILES, instance=food_item)
            if form.is_valid():
                form.save()
                
                # Log admin action
                log_admin_action(
                    user=request.user,
                    action='food_update',
                    description=f'Food item "{food_item.name}" updated'
                )
                
                messages.success(request, f'Food item "{food_item.name}" updated successfully!')
                return redirect('admin_food_management')
        else:
            form = FoodItemForm(instance=food_item)
        
        context = {
            'form': form,
            'food_item': food_item,
            'action': 'Edit',
            'categories': FoodItem.CATEGORY_CHOICES,
        }
        return render(request, 'canteen/admin_edit_food_item.html', context)
        
    except FoodItem.DoesNotExist:
        messages.error(request, 'Food item not found.')
        return redirect('admin_food_management')

# Session-based Cart View
def view_cart(request):
    """View user's cart"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to view your cart.')
        return redirect('login')
    
    cart_items = CartItem.objects.filter(user=request.user)
    subtotal = sum(item.subtotal() for item in cart_items)
    tax = subtotal * Decimal('0.05')  # 5% tax
    total = subtotal + tax
    
    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'tax': tax,
        'total': total,
    }
    
    return render(request, 'canteen/cart.html', context)

# Session-based Add to Cart
def add_to_cart(request, item_id):
    """Add item to cart"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to add items to cart.')
        return redirect('login')
    
    try:
        food_item = FoodItem.objects.get(id=item_id)
        
        # Check if item is available
        if not food_item.is_available or food_item.stock <= 0:
            messages.error(request, f'{food_item.name} is currently unavailable.')
            return redirect('dashboard')
        
        # Get banner info if coming from banner
        banner_id = request.GET.get('banner')
        discount_price = None
        banner_obj = None
        
        if banner_id:
            try:
                banner_obj = Banner.objects.get(id=banner_id, is_active=True)
                # Use banner's discounted price if available
                if banner_obj.discounted_price:
                    discount_price = banner_obj.discounted_price
            except Banner.DoesNotExist:
                pass
        
        # Check if item already in cart
        cart_item, created = CartItem.objects.get_or_create(
            user=request.user,
            food_item=food_item,
            defaults={
                'quantity': 1,
                'banner': banner_obj,
                'discount_price': discount_price
            }
        )
        
        if not created:
            # Item already in cart, increase quantity
            if cart_item.quantity < food_item.stock:
                cart_item.quantity += 1
                # Update discount if coming from banner with better price
                if discount_price and (not cart_item.discount_price or discount_price < cart_item.discount_price):
                    cart_item.discount_price = discount_price
                    cart_item.banner = banner_obj
                cart_item.save()
                messages.success(request, f'{food_item.name} quantity increased.')
            else:
                messages.warning(request, f'Maximum available quantity of {food_item.name} already in cart.')
        else:
            if discount_price:
                messages.success(request, f'{food_item.name} added to cart with special discount!')
            else:
                messages.success(request, f'{food_item.name} added to cart.')
        
        return redirect('view_cart')
        
    except FoodItem.DoesNotExist:
        messages.error(request, 'Food item not found.')
        return redirect('dashboard')

# Session-based Increase Quantity
def increase_quantity(request, item_id):
    """Increase quantity of cart item"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to modify your cart.')
        return redirect('login')
    
    try:
        cart_item = CartItem.objects.get(id=item_id, user=request.user)
        
        # Check if we can increase quantity
        if cart_item.quantity < cart_item.food_item.stock:
            cart_item.quantity += 1
            cart_item.save()
            messages.success(request, f'{cart_item.food_item.name} quantity increased.')
        else:
            messages.warning(request, f'Maximum available quantity of {cart_item.food_item.name} already in cart.')
        
        return redirect('view_cart')
        
    except CartItem.DoesNotExist:
        messages.error(request, 'Cart item not found.')
        return redirect('view_cart')

# Session-based Decrease Quantity
def decrease_quantity(request, item_id):
    """Decrease quantity of cart item"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to modify your cart.')
        return redirect('login')
    
    try:
        cart_item = CartItem.objects.get(id=item_id, user=request.user)
        
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
            messages.success(request, f'{cart_item.food_item.name} quantity decreased.')
        else:
            # Remove item if quantity becomes 0
            cart_item.delete()
            messages.success(request, f'{cart_item.food_item.name} removed from cart.')
        
        return redirect('view_cart')
        
    except CartItem.DoesNotExist:
        messages.error(request, 'Cart item not found.')
        return redirect('view_cart')

# Session-based Remove from Cart
def remove_from_cart(request, item_id):
    """Remove item from cart"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to modify your cart.')
        return redirect('login')
    
    try:
        cart_item = CartItem.objects.get(id=item_id, user=request.user)
        item_name = cart_item.food_item.name
        cart_item.delete()
        messages.success(request, f'{item_name} removed from cart.')
        
        return redirect('view_cart')
        
    except CartItem.DoesNotExist:
        messages.error(request, 'Cart item not found.')
        return redirect('view_cart')

# Session-based Clear Cart
def clear_cart(request):
    """Clear all items from cart"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to modify your cart.')
        return redirect('login')
    
    CartItem.objects.filter(user=request.user).delete()
    messages.success(request, 'Cart cleared successfully.')
    
    return redirect('view_cart')

# Session-based Place Order
def place_order(request):
    """Place order with payment method selection"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to place an order.')
        return redirect('login')
    
    cart_items = CartItem.objects.filter(user=request.user)
    if not cart_items.exists():
        messages.warning(request, 'Your cart is empty.')
        return redirect('view_cart')
    
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        note = request.POST.get('note', '')
        
        if not payment_method:
            messages.error(request, 'Please select a payment method.')
            return redirect('place_order')
        
        try:
            # Calculate totals
            subtotal = sum(item.subtotal() for item in cart_items)
            tax = subtotal * Decimal('0.05')  # 5% tax
            total = subtotal + tax
            
            # Create order (without estimated_ready_time initially)
            order = Order.objects.create(
                user=request.user,
                total=total,
                payment_method=payment_method,
                note=note
            )
            
            # Create order items
            for cart_item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    food_item=cart_item.food_item,
                    quantity=cart_item.quantity,
                    price=cart_item.get_price()  # Use discount price if available
                )
                
                # Update stock
                food_item = cart_item.food_item
                food_item.stock -= cart_item.quantity
                food_item.save()
            
            # Calculate and set dynamic estimated ready time
            order.estimated_ready_time = order.calculate_estimated_ready_time()
            order.save()
            
            # Clear cart
            cart_items.delete()
            
            # Create notification
            create_notification(
                user=request.user,
                title='Order Placed Successfully',
                message=f'Your order #{order.id} has been placed successfully. Total: ₹{total}',
                notification_type='order_status'
            )
            
            # Log admin action
            log_admin_action(
                user=request.user,
                action='order_create',
                description=f'Order #{order.id} created with {payment_method} payment'
            )
            
            messages.success(request, f'Order #{order.id} placed successfully!')
            
            # Redirect based on payment method
            if payment_method == 'qr_code':
                return redirect('payment_qr', order_id=order.id)
            else:  # cod
                return redirect('order_confirmation', order_id=order.id)
                
        except Exception as e:
            messages.error(request, f'Error placing order: {str(e)}')
            return redirect('view_cart')
    
    # Calculate totals for display
    subtotal = sum(item.subtotal() for item in cart_items)
    tax = subtotal * Decimal('0.05')
    total = subtotal + tax
    
    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'tax': tax,
        'total': total,
    }
    
    return render(request, 'canteen/checkout.html', context)

# Session-based Payment QR
def payment_qr(request, order_id):
    """Display QR code for payment and handle payment verification"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to view payment.')
        return redirect('login')
    
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        
        if order.payment_status == 'paid':
            messages.info(request, 'Payment already completed.')
            return redirect('order_confirmation', order_id=order.id)
        
        if request.method == 'POST':
            action = request.POST.get('action')
            # Handle payment verification
            if action == 'verify_payment' or 'verify_payment' in request.POST:
                # Simulate payment verification
                order.payment_status = 'paid'
                order.payment_verified = True
                order.payment_verification_time = timezone.now()
                order.status = 'confirmed'
                order.save()
                
                # Create notification
                create_notification(
                    user=request.user,
                    title='Payment Verified',
                    message=f'Payment for order #{order.id} has been verified successfully.',
                    notification_type='payment'
                )
                
                # Log admin action
                log_admin_action(
                    user=request.user,
                    action='payment_verified',
                    description=f'Payment verified for order #{order.id}'
                )
                
                messages.success(request, 'Payment verified successfully!')
                return redirect('order_confirmation', order_id=order.id)
            
            # Handle payment cancellation
            if action == 'cancel_payment' or 'cancel_payment' in request.POST:
                try:
                    with transaction.atomic():
                        # Restore stock for each order item
                        order_items = OrderItem.objects.select_related('food_item').filter(order=order)
                        for order_item in order_items:
                            food_item = order_item.food_item
                            food_item.stock = F('stock') + order_item.quantity
                            food_item.save(update_fields=['stock'])
                        
                        # Mark order as cancelled and unpaid
                        order.status = 'cancelled'
                        order.payment_status = 'unpaid'
                        order.payment_verified = False
                        order.save(update_fields=['status', 'payment_status', 'payment_verified'])
                        
                        # Optionally delete the order to keep things tidy for demo
                        order.delete()
                except Exception as ex:
                    messages.error(request, f'Failed to cancel payment: {str(ex)}')
                    return redirect('payment_qr', order_id=order.id)
                
                # Notify user
                create_notification(
                    user=request.user,
                    title='Payment Cancelled',
                    message=f'Payment for your recent order has been cancelled and items restored to stock.',
                    notification_type='payment'
                )
                
                # Log admin action
                log_admin_action(
                    user=request.user,
                    action='payment_cancelled',
                    description=f'Payment cancelled for order #{order.id}'
                )
                
                messages.success(request, 'Payment cancelled. Your order was removed and stock restored.')
                return redirect('dashboard')
        
        # Generate QR code data (simplified for demo)
        qr_data = {
            'order_id': order.id,
            'amount': float(order.total),
            'merchant': 'Joyal Jose',
            'upi_id': 'joyaljosejp@oksbi'
        }
        
        # Create QR code URL (using a simple QR code service)
        qr_url = f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=upi://pay?pa=joyaljosejp@oksbi&pn=Joyal%20Jose&am={float(order.total)}&tn=Order{order.id}"
        
        context = {
            'order': order,
            'qr_url': qr_url,
            'qr_data': qr_data,
        }
        
        return render(request, 'canteen/payment_qr.html', context)
        
    except Order.DoesNotExist:
        messages.error(request, 'Order not found.')
        return redirect('dashboard')

# Session-based Order Confirmation
def order_confirmation(request, order_id):
    """Display order confirmation details"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to view order confirmation.')
        return redirect('login')
    
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        order_items = OrderItem.objects.filter(order=order).select_related('food_item')
        
        context = {
            'order': order,
            'order_items': order_items,
        }
        
        return render(request, 'canteen/order_confirmation.html', context)
        
    except Order.DoesNotExist:
        messages.error(request, 'Order not found.')
        return redirect('dashboard')

# Session-based Order Tracking
def order_tracking(request, order_id):
    """Display order tracking information"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to view order tracking.')
        return redirect('login')
    
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        order_items = OrderItem.objects.filter(order=order).select_related('food_item')
        
        # Calculate estimated time remaining
        time_remaining = None
        if order.estimated_ready_time:
            time_diff = order.estimated_ready_time - timezone.now()
            if time_diff.total_seconds() > 0:
                minutes = int(time_diff.total_seconds() / 60)
                time_remaining = f"{minutes} minutes"
        
        context = {
            'order': order,
            'order_items': order_items,
            'time_remaining': time_remaining,
        }
        
        return render(request, 'canteen/order_tracking.html', context)
        
    except Order.DoesNotExist:
        messages.error(request, 'Order not found.')
        return redirect('dashboard')

# JWT-based Profile View
@login_required
def profile_view(request):
    user = request.user
    # Ensure profile exists (signals should create it, but be defensive)
    try:
        profile = user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=user, admission_number=f"ADM{user.id:06d}")

    if request.method == 'POST':
        user_form = UserAccountForm(request.POST, instance=user)
        profile_form = UserProfileUpdateForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        user_form = UserAccountForm(instance=user)
        profile_form = UserProfileUpdateForm(instance=profile)

    # Get order statistics
    user_orders = Order.objects.filter(user=user)
    total_orders = user_orders.count()
    completed_orders = user_orders.filter(status='completed').count()
    pending_orders = user_orders.filter(status='pending').count()
    # Calculate total spent from all orders (excluding cancelled ones)
    total_spent = user_orders.exclude(status='cancelled').aggregate(total=Sum('total'))['total'] or 0

    return render(request, 'canteen/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'total_spent': total_spent,
    })

# JWT-based Rate Food Item
def rate_food_item(request, food_item_id):
    return render(request, 'canteen/profile.html')

# JWT-based Order Management
@login_required
def admin_manage_orders(request):
    """Custom Admin Order Management with comprehensive order operations"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Handle order status updates
    if request.method == 'POST':
        if 'update_status' in request.POST:
            order_id = request.POST.get('order_id')
            new_status = request.POST.get('new_status')
            try:
                order = Order.objects.get(id=order_id)
                old_status = order.status
                order.status = new_status
                order.save()
                
                # Create notification for user
                create_notification(
                    user=order.user,
                    title=f'Order #{order.id} Status Updated',
                    message=f'Your order status has been updated to {new_status.title()}.',
                    notification_type='order_status'
                )
                
                # Log admin action
                log_admin_action(
                    user=request.user,
                    action='order_update',
                    description=f'Order #{order.id} status changed from {old_status} to {new_status}'
                )
                
                messages.success(request, f'Order #{order.id} status updated to {new_status.title()}')
                return redirect('admin_manage_orders')
            except Order.DoesNotExist:
                messages.error(request, 'Order not found.')
    
    # Get all orders with search and filter
    orders = Order.objects.select_related('user', 'user__userprofile').all().order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        orders = orders.filter(
            Q(id__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__userprofile__admission_number__icontains=search_query)
        )
    
    # Status filter
    status_filter = request.GET.get('status', '')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Date filter
    date_filter = request.GET.get('date', '')
    if date_filter == 'today':
        orders = orders.filter(created_at__date=timezone.now().date())
    elif date_filter == 'week':
        week_start = timezone.now().date() - timedelta(days=timezone.now().date().weekday())
        orders = orders.filter(created_at__date__gte=week_start)
    elif date_filter == 'month':
        month_start = timezone.now().date().replace(day=1)
        orders = orders.filter(created_at__date__gte=month_start)
    
    # Amount filter
    amount_filter = request.GET.get('amount', '')
    if amount_filter == 'low':
        orders = orders.filter(total__lt=100)
    elif amount_filter == 'medium':
        orders = orders.filter(total__gte=100, total__lt=500)
    elif amount_filter == 'high':
        orders = orders.filter(total__gte=500)
    
    # Get order statistics
    total_orders_count = orders.count()
    pending_orders_count = orders.filter(status='pending').count()
    completed_orders_count = orders.filter(status__in=['confirmed', 'delivered']).count()
    total_revenue = orders.filter(status__in=['confirmed', 'delivered']).aggregate(total=Sum('total'))['total'] or 0
    
    context = {
        'orders': orders,
        'search_query': search_query,
        'status_filter': status_filter,
        'date_filter': date_filter,
        'amount_filter': amount_filter,
        'total_orders_count': total_orders_count,
        'pending_orders_count': pending_orders_count,
        'completed_orders_count': completed_orders_count,
        'total_revenue': total_revenue,
        'status_choices': Order.STATUS_CHOICES,
    }
    
    return render(request, 'canteen/admin_orders.html', context)

# JWT-based Admin Update Order Status
@login_required
def admin_update_order_status(request, order_id):
    """Update order status from admin panel"""
    try:
        order = Order.objects.get(id=order_id)
        
        if request.method == 'POST':
            new_status = request.POST.get('status')
            note = request.POST.get('note', '')
            
            if new_status and new_status in dict(Order.STATUS_CHOICES):
                old_status = order.status
                order.status = new_status
                if note:
                    order.note = note
                order.save()
                
                # Create notification for user
                create_notification(
                    user=order.user,
                    title=f'Order #{order.id} Status Updated',
                    message=f'Your order status has been updated to {new_status.title()}.',
                    notification_type='order_status'
                )
                
                # Log admin action
                log_admin_action(
                    user=request.user,
                    action='order_update',
                    description=f'Order #{order.id} status changed from {old_status} to {new_status}'
                )
                
                messages.success(request, f'Order #{order.id} status updated to {new_status.title()}')
                return redirect('admin_manage_orders')
            else:
                messages.error(request, 'Invalid status provided.')
        
        return redirect('admin_manage_orders')
        
    except Order.DoesNotExist:
        messages.error(request, 'Order not found.')
        return redirect('admin_manage_orders')

# JWT-based User Management
@login_required
def admin_user_management(request):
    """Custom Admin User Management with comprehensive user operations"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Handle form submissions
    if request.method == 'POST':
        if 'add_user' in request.POST:
            username = request.POST.get('username')
            email = request.POST.get('email')
            password = request.POST.get('password')
            admission_number = request.POST.get('admission_number')
            
            # Check if username already exists
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists.')
                return redirect('admin_user_management')
            
            # Check if admission number already exists
            if UserProfile.objects.filter(admission_number=admission_number).exists():
                messages.error(request, 'Admission number already exists.')
                return redirect('admin_user_management')
            
            try:
                with transaction.atomic():
                    # Create user
                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        password=password
                    )
                    
                    # Ensure profile exists (created by signal) and set admission number
                    profile = user.userprofile
                    profile.admission_number = admission_number
                    profile.save()
                    
                    messages.success(request, f'User "{user.username}" created successfully!')
                    return redirect('admin_user_management')
            except Exception as e:
                messages.error(request, f'Error creating user: {str(e)}')
                return redirect('admin_user_management')
        elif 'edit_user' in request.POST:
            user_id = request.POST.get('user_id')
            try:
                user = User.objects.get(id=user_id)
                user_form = AdminUserForm(request.POST, instance=user)
                profile_form = AdminProfileForm(request.POST, instance=user.userprofile)
                if user_form.is_valid() and profile_form.is_valid():
                    user_form.save()
                    profile_form.save()
                    messages.success(request, f'User "{user.username}" updated successfully!')
                    return redirect('admin_user_management')
            except User.DoesNotExist:
                messages.error(request, 'User not found.')
        elif 'delete_user' in request.POST:
            user_id = request.POST.get('user_id')
            try:
                user = User.objects.get(id=user_id)
                username = user.username
                user.delete()
                messages.success(request, f'User "{username}" deleted successfully!')
                return redirect('admin_user_management')
            except User.DoesNotExist:
                messages.error(request, 'User not found.')
        elif 'toggle_status' in request.POST:
            user_id = request.POST.get('user_id')
            try:
                user = User.objects.get(id=user_id)
                user.is_active = not user.is_active
                user.save()
                status = 'activated' if user.is_active else 'deactivated'
                messages.success(request, f'User "{user.username}" {status} successfully!')
                return redirect('admin_user_management')
            except User.DoesNotExist:
                messages.error(request, 'User not found.')
    
    # Get all users with search and filter
    users = User.objects.select_related('userprofile').all().order_by('-date_joined')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(userprofile__admission_number__icontains=search_query)
        )
    
    # Status filter
    status_filter = request.GET.get('status', '')
    if status_filter == 'active':
        users = users.filter(is_active=True)
    elif status_filter == 'inactive':
        users = users.filter(is_active=False)
    
    # Role filter
    role_filter = request.GET.get('role', '')
    if role_filter == 'admin':
        users = users.filter(is_staff=True)
    elif role_filter == 'user':
        users = users.filter(is_staff=False)
    
    context = {
        'users': users,
        'search_query': search_query,
        'status_filter': status_filter,
        'role_filter': role_filter,
    }
    
    return render(request, 'canteen/admin_user_management.html', context)

# JWT-based Admin Feedback Management
@login_required
def admin_feedback_management(request):
    """Custom Admin Feedback Management"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')

    # Handle form submissions for actions from the table (delete/toggle)
    if request.method == 'POST':
        action = request.POST.get('action')
        feedback_id = request.POST.get('feedback_id')

        if action and feedback_id:
            try:
                review = Review.objects.get(id=feedback_id)

                if action == 'toggle_visibility':
                    review.is_public = not review.is_public
                    review.save(update_fields=['is_public'])
                    status = "made public" if review.is_public else "made private"
                    messages.success(request, f'Review visibility {status}.')

                elif action == 'delete':
                    review_title = f"Review by {review.user.username}"
                    review.delete()
                    messages.success(request, f'{review_title} deleted successfully.')

                elif action == 'add_response':
                    response_text = request.POST.get('response_text', '').strip()
                    if response_text:
                        success = review.add_business_response(response_text, request.user)
                        if success:
                            messages.success(request, 'Business response added successfully.')
                        else:
                            messages.error(request, 'Failed to add business response.')
                    else:
                        messages.error(request, 'Response text cannot be empty.')

                # Log admin action
                log_admin_action(
                    user=request.user,
                    action='review_moderate',
                    description=f'Review {action} performed on review ID {feedback_id}'
                )

                return redirect('admin_feedback_management')

            except Review.DoesNotExist:
                messages.error(request, 'Review not found.')

    # Get all reviews/feedback (using the new Review model instead of old Rating model)
    reviews = Review.objects.select_related('user', 'food_item').filter(status='published').order_by('-created_at')

    # Calculate statistics
    total_reviews = reviews.count()
    public_reviews_count = reviews.filter(is_public=True).count()
    this_month_reviews_count = reviews.filter(created_at__month=timezone.now().month, created_at__year=timezone.now().year).count()

    # Calculate average ratings
    avg_rating = Review.objects.filter(status='published').aggregate(avg=Avg('rating'))['avg'] or 0

    # Get rating distribution
    rating_distribution = Review.objects.filter(status='published').values('rating').annotate(count=Count('id')).order_by('rating')

    context = {
        'ratings': reviews,  # Changed from 'ratings' to 'reviews' for template compatibility
        'avg_rating': avg_rating,
        'rating_distribution': rating_distribution,
        'public_reviews_count': public_reviews_count,
        'this_month_reviews_count': this_month_reviews_count,
    }

    return render(request, 'canteen/admin_feedback_management.html', context)

# JWT-based Admin Notification Management
@login_required
def admin_notification_management(request):
    """Custom Admin Notification Management"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Handle notification creation
    if request.method == 'POST':
        if 'send_notification' in request.POST:
            form = NotificationForm(request.POST)
            if form.is_valid():
                notification = form.save(commit=False)
                notification.save()
                
                messages.success(request, 'Notification sent successfully!')
                return redirect('admin_notification_management')
    
    # Get all notifications
    notifications = Notification.objects.all().order_by('-created_at')
    
    context = {
        'notifications': notifications,
        'form': NotificationForm(),
    }
    
    return render(request, 'canteen/admin_notification_management.html', context)

# JWT-based Admin System Settings
@login_required
def admin_system_settings(request):
    """Custom Admin System Settings"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Handle settings update
    if request.method == 'POST':
        form = SystemSettingsForm(request.POST)
        if form.is_valid():
            settings = form.save()
            messages.success(request, 'System settings updated successfully!')
            return redirect('admin_system_settings')
    
    # Get current settings
    try:
        settings = SystemSettings.objects.first()
        if not settings:
            settings = SystemSettings.objects.create()
    except:
        settings = SystemSettings.objects.create()
    
    context = {
        'settings': settings,
        'form': SystemSettingsForm(instance=settings),
    }
    
    return render(request, 'canteen/admin_system_settings.html', context)

# JWT-based Admin Banner Management
@login_required
def admin_banner_management(request):
    """Manage banners for home page"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    # Handle form submissions
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add':
            try:
                banner = Banner.objects.create(
                    title=request.POST.get('title'),
                    subtitle=request.POST.get('subtitle', ''),
                    description=request.POST.get('description', ''),
                    banner_type=request.POST.get('banner_type'),
                    food_item_id=request.POST.get('food_item') if request.POST.get('food_item') else None,
                    original_price=request.POST.get('original_price') if request.POST.get('original_price') else None,
                    discounted_price=request.POST.get('discounted_price') if request.POST.get('discounted_price') else None,
                    button_text=request.POST.get('button_text', 'Order Now'),
                    button_link=request.POST.get('button_link', '/dashboard/'),
                    is_active='is_active' in request.POST
                )
                messages.success(request, f'Banner "{banner.title}" created successfully!')
            except Exception as e:
                messages.error(request, f'Error creating banner: {str(e)}')
        
        elif action == 'toggle_status':
            try:
                banner = Banner.objects.get(id=request.POST.get('banner_id'))
                banner.is_active = not banner.is_active
                banner.save()
                status = "activated" if banner.is_active else "deactivated"
                messages.success(request, f'Banner "{banner.title}" {status}.')
            except Banner.DoesNotExist:
                messages.error(request, 'Banner not found.')
        
        elif action == 'edit':
            try:
                banner = Banner.objects.get(id=request.POST.get('banner_id'))
                banner.title = request.POST.get('title')
                banner.subtitle = request.POST.get('subtitle', '')
                banner.description = request.POST.get('description', '')
                banner.banner_type = request.POST.get('banner_type')
                banner.food_item_id = request.POST.get('food_item') if request.POST.get('food_item') else None
                banner.original_price = request.POST.get('original_price') if request.POST.get('original_price') else None
                banner.discounted_price = request.POST.get('discounted_price') if request.POST.get('discounted_price') else None
                banner.button_text = request.POST.get('button_text', 'Order Now')
                banner.button_link = request.POST.get('button_link', '/dashboard/')
                banner.is_active = 'is_active' in request.POST
                banner.save()
                messages.success(request, f'Banner "{banner.title}" updated successfully!')
            except Banner.DoesNotExist:
                messages.error(request, 'Banner not found.')
        
        elif action == 'delete':
            try:
                banner = Banner.objects.get(id=request.POST.get('banner_id'))
                banner_title = banner.title
                banner.delete()
                messages.success(request, f'Banner "{banner_title}" deleted successfully!')
            except Banner.DoesNotExist:
                messages.error(request, 'Banner not found.')
        
        return redirect('admin_banner_management')
    
    # Get all banners and food items
    banners = Banner.objects.all()
    food_items = FoodItem.objects.filter(is_available=True)
    
    context = {
        'banners': banners,
        'food_items': food_items,
    }
    
    return render(request, 'canteen/admin_banner_management.html', context)

# JWT-based Admin Edit User
def admin_edit_user(request, user_id):
    """Edit user details"""
    try:
        user = User.objects.get(id=user_id)
        
        # Get or create user profile
        try:
            profile = user.userprofile
        except UserProfile.DoesNotExist:
            profile = UserProfile.objects.create(user=user, admission_number=f"USER_{user.id}")
        
        if request.method == 'POST':
            user_form = AdminUserForm(request.POST, instance=user)
            profile_form = AdminProfileForm(request.POST, instance=profile)
            
            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile_form.save()
                
                # Log admin action
                try:
                    log_admin_action(
                        user=request.user,
                        action='user_update',
                        description=f'User "{user.username}" updated'
                    )
                except:
                    pass  # Ignore logging errors for now
                
                messages.success(request, f'User "{user.username}" updated successfully!')
                return redirect('admin_user_management')
            else:
                messages.error(request, 'Please correct the errors below.')
        else:
            user_form = AdminUserForm(instance=user)
            profile_form = AdminProfileForm(instance=profile)
        
        context = {
            'user_form': user_form,
            'profile_form': profile_form,
            'user': user,
        }
        return render(request, 'canteen/admin_edit_user.html', context)
        
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('admin_user_management')

# JWT-based Admin Order Details
@login_required
def admin_order_details(request, order_id):
    """View detailed order information"""
    try:
        order = Order.objects.select_related('user', 'user__userprofile').prefetch_related('items__food_item').get(id=order_id)
        order_items = order.items.all()
        
        context = {
            'order': order,
            'order_items': order_items,
        }
        return render(request, 'canteen/admin_order_details.html', context)
        
    except Order.DoesNotExist:
        messages.error(request, 'Order not found.')
        return redirect('admin_manage_orders')

@never_cache
@login_required
def admin_analytics(request):
    """Custom Admin Analytics with comprehensive reporting"""
    from django.db.models import F  # Ensure F is imported here
    
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    try:
        # Get analytics data
        today = timezone.now().date()
        
        # Revenue analytics
        daily_revenue = Order.objects.filter(
            created_at__date=today,
            status__in=['completed', 'delivered']
        ).aggregate(total=Sum('total'))['total'] or 0
        
        weekly_revenue = Order.objects.filter(
            created_at__date__gte=today - timedelta(days=7),
            status__in=['completed', 'delivered']
        ).aggregate(total=Sum('total'))['total'] or 0
        
        monthly_revenue = Order.objects.filter(
            created_at__date__gte=today.replace(day=1),
            status__in=['completed', 'delivered']
        ).aggregate(total=Sum('total'))['total'] or 0
        
        # Debug logging for revenue verification (remove after checking)
        print(f"Today's revenue: {daily_revenue}")
        print(f"Weekly revenue: {weekly_revenue}")
        print(f"Monthly revenue: {monthly_revenue}")
        
        # Verify with user data if needed
        # For example, check a sample order's total
        sample_order = Order.objects.filter(status__in=['completed', 'delivered']).first()
        if sample_order:
            print(f"Sample order ID {sample_order.id} total: {sample_order.total}")
        
        # Order analytics
        total_orders = Order.objects.count()
        completed_orders = Order.objects.filter(status__in=['completed', 'delivered']).count()
        pending_orders = Order.objects.filter(status='pending').count()
        cancelled_orders = Order.objects.filter(status='cancelled').count()
        
        # User analytics
        total_users = UserProfile.objects.count()
        active_users = UserProfile.objects.filter(is_active=True).count()
        
        # Food analytics
        total_food_items = FoodItem.objects.count()
        available_food_items = FoodItem.objects.filter(is_available=True).count()
        # Low stock (same threshold across app)
        low_stock_items = FoodItem.objects.filter(stock__gt=0, stock__lte=LOW_STOCK_THRESHOLD, is_available=True)
        
        # Top selling items (include fields used by template)
        top_selling_items = (
            OrderItem.objects.values(
                'food_item__name',
                'food_item__category',
                'food_item__stock',
            )
            .annotate(
                total_quantity=Sum('quantity'),
                total_revenue=Sum(F('quantity') * F('food_item__price')),
            )
            .order_by('-total_quantity')[:10]
        )
        
        # Recent activity
        recent_orders = Order.objects.select_related('user').order_by('-created_at')[:10]
        recent_users = UserProfile.objects.select_related('user').order_by('-created_at')[:10]
        
        context = {
            # Both keys for compatibility with template
            'daily_revenue': daily_revenue,
            'today_revenue': daily_revenue,
            'weekly_revenue': weekly_revenue,
            'monthly_revenue': monthly_revenue,
            'total_orders': total_orders,
            'completed_orders': completed_orders,
            'pending_orders': pending_orders,
            'cancelled_orders': cancelled_orders,
            'total_users': total_users,
            'active_users': active_users,
            'total_food_items': total_food_items,
            'available_food_items': available_food_items,
            'low_stock_items': low_stock_items,
            'top_selling_items': top_selling_items,
            'recent_orders': recent_orders,
            'recent_users': recent_users,
        }
        
        return render(request, 'canteen/admin_analytics.html', context)
    
    except Exception as e:
        # Catch any errors and display them
        messages.error(request, f'Error loading analytics: {str(e)}')
        return redirect('admin_dashboard')

# Admin Get Stats
@login_required
def admin_get_stats(request):
    """Get statistics for AJAX requests"""
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        today = timezone.now().date()
        
        # Get today's stats
        today_orders = Order.objects.filter(created_at__date=today).count()
        today_revenue = Order.objects.filter(
            created_at__date=today,
            status__in=['completed', 'delivered']
        ).aggregate(total=Sum('total'))['total'] or 0
        
        # Get pending orders
        pending_orders = Order.objects.filter(status='pending').count()
        
        return JsonResponse({
            'today_orders': today_orders,
            'today_revenue': float(today_revenue),
            'pending_orders': pending_orders,
        })
    
    return redirect('admin_analytics')

# Admin Export Data
@login_required
def admin_export_data(request):
    """Export data to CSV"""
    export_type = request.GET.get('type', 'orders')
    
    if export_type == 'orders':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="orders.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Order ID', 'Customer', 'Total', 'Status', 'Payment Status', 'Date'])
        
        orders = Order.objects.select_related('user').all()
        for order in orders:
            writer.writerow([
                order.id,
                order.user.username,
                order.total,
                order.status,
                order.payment_status,
                order.created_at.strftime('%Y-%m-%d %H:%M')
            ])
        
        return response
    
    elif export_type == 'users':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="users.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Username', 'Email', 'Admission Number', 'Status', 'Joined Date'])
        
        users = User.objects.select_related('userprofile').all()
        for user in users:
            writer.writerow([
                user.username,
                user.email,
                user.userprofile.admission_number if hasattr(user, 'userprofile') else '',
                'Active' if user.is_active else 'Inactive',
                user.date_joined.strftime('%Y-%m-%d')
            ])
        
        return response
    
    return redirect('admin_analytics')

# Simple Session-based Admin Login Page
def admin_login_view(request):
    """Simple session-based admin login"""
    # If no staff/superusers exist, create a default superuser for first-time setup
    if not User.objects.filter(Q(is_staff=True) | Q(is_superuser=True)).exists():
        try:
            User.objects.create_superuser(username='admin', email='', password='admin123')
            messages.info(request, 'Default admin created: admin / admin123')
        except Exception:
            pass
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Username and password are required.')
            return render(request, 'canteen/admin_login.html')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.is_staff or user.is_superuser:
                login(request, user)
                messages.success(request, f'Welcome to admin panel, {user.username}!')
                return redirect('admin_dashboard')
            else:
                messages.error(request, 'Access denied. Admin privileges required.')
        else:
            messages.error(request, 'Invalid credentials.')
    
    return render(request, 'canteen/admin_login.html')

def test_api(request):
    """Simple test view to check if server is responding"""
    return JsonResponse({'status': 'Server is running', 'message': 'API endpoints are accessible'})

def test_admin_login(request):
    """Simple test view to verify admin login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None and (user.is_staff or user.is_superuser):
            login(request, user)
            messages.success(request, f'Login successful for {user.username}')
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid credentials')
    
    return render(request, 'canteen/test_admin_login.html')


# ✅ User Review Form (Google-Style Reviews)
@login_required
def feedback_form(request, food_item_id=None):
    """User review form for food items using Google-style review system"""
    # Get food item if specified
    food_item = None
    if food_item_id:
        try:
            food_item = FoodItem.objects.get(id=food_item_id, is_available=True)
        except FoodItem.DoesNotExist:
            messages.error(request, 'Food item not found.')
            return redirect('dashboard')

    # Get all available food items for selection
    available_food_items = FoodItem.objects.filter(is_available=True).order_by('category', 'name')

    if request.method == 'POST':
        food_item_id_post = request.POST.get('food_item_id')
        rating = request.POST.get('rating')
        title = request.POST.get('title', '').strip()
        comment = request.POST.get('comment', '').strip()
        is_public = request.POST.get('is_public') == 'on'
        is_anonymous = request.POST.get('is_anonymous') == 'on'
        would_recommend = request.POST.get('would_recommend') == 'on'

        # Validate required fields
        if not food_item_id_post:
            messages.error(request, 'Please select a food item.')
            return redirect('feedback_form')

        if not rating:
            messages.error(request, 'Please select a rating.')
            return redirect('feedback_form')

        if not comment.strip():
            messages.error(request, 'Please write a review comment.')
            return redirect('feedback_form')

        # Get the selected food item
        try:
            selected_food_item = FoodItem.objects.get(id=food_item_id_post, is_available=True)
        except FoodItem.DoesNotExist:
            messages.error(request, 'Selected food item not found.')
            return redirect('feedback_form')

        # Check if user already submitted a review for this item
        existing_review = Review.objects.filter(
            user=request.user,
            food_item=selected_food_item
        )

        if existing_review.exists():
            messages.warning(request, 'You have already submitted a review for this item.')
            return redirect('feedback_form')

        # Create Google-style review
        Review.objects.create(
            user=request.user,
            food_item=selected_food_item,
            rating=int(rating),
            title=title if title else None,
            comment=comment,
            is_public=is_public,
            is_anonymous=is_anonymous,
            would_recommend=would_recommend,
            status='published'  # Auto-publish for now, can be changed to 'pending' for moderation
        )

        messages.success(request, 'Thank you for your review!')
        return redirect('feedback_form')

    # Get user's recent orders for context
    recent_orders = Order.objects.filter(
        user=request.user,
        status__in=['delivered', 'ready']
    ).order_by('-created_at')[:5]

    context = {
        'food_item': food_item,
        'available_food_items': available_food_items,
        'recent_orders': recent_orders,
    }

    return render(request, 'canteen/feedback_form.html', context)

# ✅ Public Reviews Display Page
@login_required
def reviews_page(request):
    """Simple page for adding and viewing user's own reviews"""
    if not request.user.is_authenticated:
        messages.error(request, 'Please login to manage your reviews.')
        return redirect('login')
    
    # Get user's own reviews
    user_reviews = Review.objects.filter(user=request.user).select_related('food_item').order_by('-created_at')
    
    if request.method == 'POST':
        food_item_id = request.POST.get('food_item_id')
        rating = request.POST.get('rating')
        title = request.POST.get('title', '').strip()
        comment = request.POST.get('comment', '').strip()
        would_recommend = request.POST.get('would_recommend') == 'on'
        
        if not food_item_id or not rating or not comment.strip():
            messages.error(request, 'Please fill in all required fields.')
            return redirect('reviews_page')
        
        try:
            food_item = FoodItem.objects.get(id=food_item_id, is_available=True)
        except FoodItem.DoesNotExist:
            messages.error(request, 'Food item not found.')
            return redirect('reviews_page')
        
        if Review.objects.filter(user=request.user, food_item=food_item).exists():
            messages.warning(request, 'You have already reviewed this item.')
            return redirect('reviews_page')
        
        Review.objects.create(
            user=request.user,
            food_item=food_item,
            rating=int(rating),
            title=title if title else None,
            comment=comment,
            is_public=False,  # Always private for user/admin only
            is_anonymous=False,  # Not anonymous since only user sees their own
            would_recommend=would_recommend,
            status='published'
        )
        
        messages.success(request, 'Review added successfully!')
        return redirect('reviews_page')
    
    food_items = FoodItem.objects.filter(is_available=True).order_by('name')
    return render(request, 'canteen/reviews.html', {
        'food_items': food_items,
        'user_reviews': user_reviews
    })
