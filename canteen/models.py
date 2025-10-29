from django.db import models
from django.db.models import Avg
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db.models.signals import pre_save
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, timedelta
import uuid
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    admission_number = models.CharField(max_length=20, unique=True)
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(blank=True, null=True)
    username_updated = models.BooleanField(default=False)  # Track if user updated username

    def __str__(self):
        return f"{self.user.username} - {self.admission_number}"


# Auto-create a profile for every new user
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        # Ensure a unique admission number for new users
        # Uses the user's id to generate a deterministic unique value
        generated_admission_number = f"ADM{instance.id:06d}"
        # Create profile only if it doesn't already exist (defensive)
        UserProfile.objects.get_or_create(
            user=instance,
            defaults={
                'admission_number': generated_admission_number,
            }
        )


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    # If a profile exists, ensure it is saved after user updates
    try:
        instance.userprofile.save()
    except UserProfile.DoesNotExist:
        # In rare cases (e.g., legacy users), create it now
        generated_admission_number = f"ADM{instance.id:06d}"
        UserProfile.objects.create(user=instance, admission_number=generated_admission_number)

# ✅ 2. Enhanced Food Item Model
class FoodItem(models.Model):
    CATEGORY_CHOICES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
        ('snacks', 'Snacks'),
        ('beverages', 'Beverages'),
        ('desserts', 'Desserts'),
    ]
    
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    image = models.ImageField(upload_to='food_images/', blank=True, null=True)
    stock = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True, null=True)
    is_available = models.BooleanField(default=True)
    is_special = models.BooleanField(default=False)  # Daily specials
    is_featured = models.BooleanField(default=False)  # Featured items
    is_combo = models.BooleanField(default=False)   # Combo meals
    preparation_time = models.PositiveIntegerField(default=15)  # Minutes
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_ratings = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    def __str__(self):
        return self.name

    def is_out_of_stock(self):
        return self.stock <= 0

    def get_low_stock_warning(self):
        return self.stock <= 5 and self.stock > 0

    def get_average_rating(self):
        """Get average rating for this food item from reviews"""
        reviews = Review.objects.filter(food_item=self, status='published')
        if reviews.exists():
            return reviews.aggregate(avg_rating=models.Avg('rating'))['avg_rating']
        return None

    def get_review_count(self):
        """Get total number of reviews for this food item"""
        return Review.objects.filter(food_item=self, status='published').count()

# ✅ 3. Cart Item Model
class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    banner = models.ForeignKey('Banner', on_delete=models.SET_NULL, blank=True, null=True)  # Track which banner this came from
    discount_price = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)  # Store banner discount price
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.food_item.name} x {self.quantity}"
    
    def get_price(self):
        """Get the price to use (discount if from banner, otherwise regular)"""
        if self.discount_price:
            return self.discount_price
        return self.food_item.price
    
    def subtotal(self):
        return self.get_price() * self.quantity
    
    def has_discount(self):
        """Check if this item has a banner discount"""
        return self.discount_price is not None and self.discount_price < self.food_item.price
    
    def savings(self):
        """Calculate savings from banner discount"""
        if self.has_discount():
            return (self.food_item.price - self.discount_price) * self.quantity
        return 0

    def is_available(self):
        """Check if item is available in requested quantity"""
        return self.food_item.stock >= self.quantity and self.food_item.is_available

# ✅ 4. Enhanced Order Model with Payment
class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready for Pickup'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('qr_code', 'QR Code Payment'),
        ('cod', 'Cash on Delivery'),
    ]

    order_number = models.CharField(max_length=20, unique=True, blank=True, null=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    total = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    payment_verified = models.BooleanField(default=False)
    payment_verification_time = models.DateTimeField(blank=True, null=True)
    estimated_ready_time = models.DateTimeField(blank=True, null=True)
    actual_ready_time = models.DateTimeField(blank=True, null=True)
    note = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Order #{self.order_number} by {self.user.username}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self.generate_order_number()
        super().save(*args, **kwargs)

    def generate_order_number(self):
        """Generate unique order number"""
        timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
        unique_id = str(uuid.uuid4())[:8]
        return f"ORD{timestamp}{unique_id}"

    def get_status_color(self):
        status_colors = {
            'pending': 'warning',
            'confirmed': 'info',
            'preparing': 'primary',
            'ready': 'success',
            'delivered': 'success',
            'cancelled': 'danger',
        }
        return status_colors.get(self.status, 'secondary')

    def update_stock(self):
        """Update stock when order is confirmed"""
        for item in self.items.all():
            food_item = item.food_item
            food_item.stock -= item.quantity
            if food_item.stock <= 0:
                food_item.is_available = False
            food_item.save()

    def generate_qr_code(self):
        """Generate QR code for payment (placeholder for now)"""
        # This would integrate with a QR code generation service
        return f"upi://pay?pa=macteen@upi&pn=Macteen&am={self.total}&tn=Order{self.order_number}"

    def calculate_estimated_ready_time(self):
        """
        Calculate dynamic estimated ready time based on:
        - Item preparation times
        - Order quantity (complexity factor)
        - Current kitchen load (pending orders)
        """
        from django.db.models import Count, Q
        
        # Base time: longest preparation time among items
        max_prep_time = 0
        total_items = 0
        
        for item in self.items.all():
            prep_time = item.food_item.preparation_time
            if prep_time > max_prep_time:
                max_prep_time = prep_time
            total_items += item.quantity
        
        # If no items yet (during order creation), use default
        if max_prep_time == 0:
            max_prep_time = 15  # Default 15 minutes
        
        # Add complexity factor: +2 minutes per additional item after first 3
        complexity_time = 0
        if total_items > 3:
            complexity_time = (total_items - 3) * 2
        
        # Kitchen load factor: check pending orders
        pending_orders_count = Order.objects.filter(
            Q(status='pending') | Q(status='confirmed') | Q(status='preparing'),
            created_at__gte=timezone.now() - timedelta(hours=1)
        ).exclude(id=self.id).count()
        
        # Add 5 minutes per pending order (up to max 20 minutes)
        kitchen_load_time = min(pending_orders_count * 5, 20)
        
        # Calculate total estimated time
        total_minutes = max_prep_time + complexity_time + kitchen_load_time
        
        # Ensure minimum 10 minutes, maximum 90 minutes
        total_minutes = max(10, min(total_minutes, 90))
        
        return timezone.now() + timedelta(minutes=total_minutes)


# Track previous status/payment before saving an Order
@receiver(pre_save, sender=Order)
def capture_previous_order_state(sender, instance, **kwargs):
    if instance.pk:
        try:
            previous = Order.objects.get(pk=instance.pk)
            instance._previous_status = previous.status
            instance._previous_payment_status = previous.payment_status
        except Order.DoesNotExist:
            instance._previous_status = None
            instance._previous_payment_status = None
    else:
        instance._previous_status = None
        instance._previous_payment_status = None


def _create_unique_notification(user: User, title: str, message: str, ntype: str):
    # Avoid duplicate notifications within a short window for the same title+message
    cutoff = timezone.now() - timedelta(minutes=1)
    exists = Notification.objects.filter(
        user=user,
        title=title,
        message=message,
        notification_type=ntype,
        created_at__gte=cutoff,
    ).exists()
    if not exists:
        Notification.objects.create(
            user=user,
            title=title,
            message=message,
            notification_type=ntype,
        )


@receiver(post_save, sender=Order)
def notify_order_updates(sender, instance: Order, created, **kwargs):
    try:
        user = instance.user
    except Exception:
        return

    if created:
        _create_unique_notification(
            user,
            title=f"Order #{instance.id} Placed",
            message="Your order has been placed and is pending confirmation.",
            ntype='order_status',
        )
        return

    prev_status = getattr(instance, '_previous_status', None)
    prev_payment = getattr(instance, '_previous_payment_status', None)

    # Status changes
    if prev_status and prev_status != instance.status:
        status_messages = {
            'pending': 'is pending',
            'confirmed': 'has been confirmed',
            'preparing': 'is being prepared',
            'ready': 'is ready for pickup',
            'delivered': 'has been delivered',
            'cancelled': 'was cancelled',
        }
        human = status_messages.get(instance.status, f"status updated to {instance.status}")
        _create_unique_notification(
            user,
            title=f"Order #{instance.id} Update",
            message=f"Your order {human}.",
            ntype='order_status',
        )

    # Payment status changes
    if prev_payment and prev_payment != instance.payment_status:
        payment_messages = {
            'pending': 'Payment pending',
            'paid': 'Payment received',
            'failed': 'Payment failed',
            'refunded': 'Payment refunded',
        }
        human = payment_messages.get(instance.payment_status, f"Payment {instance.payment_status}")
        _create_unique_notification(
            user,
            title=f"Order #{instance.id} Payment",
            message=f"{human}.",
            ntype='payment',
        )

# ✅ 5. Order Item Model
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=6, decimal_places=2)  # Price at time of order

    def subtotal(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.food_item.name} x {self.quantity}"

# ✅ 6. Rating and Review Model
class Rating(models.Model):
    RATING_CHOICES = [
        (1, '1 Star'),
        (2, '2 Stars'),
        (3, '3 Stars'),
        (4, '4 Stars'),
        (5, '5 Stars'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE, related_name='ratings')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, null=True, blank=True)
    rating = models.IntegerField(choices=RATING_CHOICES)
    review = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'food_item', 'order']

    def __str__(self):
        return f"{self.user.username} rated {self.food_item.name} {self.rating} stars"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update food item rating
        self.food_item.update_rating(self.rating)

# ✅ 7. Notification Model
class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('order_status', 'Order Status Update'),
        ('payment', 'Payment Notification'),
        ('stock_alert', 'Stock Alert'),
        ('announcement', 'Announcement'),
        ('system', 'System Notification'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    is_broadcast = models.BooleanField(default=False)  # For announcements to all users

    def __str__(self):
        return f"{self.title} - {self.user.username if self.user else 'Broadcast'}"

# ✅ 8. Analytics Model
class Analytics(models.Model):
    date = models.DateField(unique=True)
    total_orders = models.IntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_users = models.IntegerField(default=0)
    peak_hour = models.CharField(max_length=10, blank=True, null=True)
    most_ordered_item = models.ForeignKey(FoodItem, on_delete=models.SET_NULL, null=True, blank=True)
    qr_payments = models.IntegerField(default=0)
    cod_orders = models.IntegerField(default=0)

    class Meta:
        verbose_name_plural = "Analytics"

    def __str__(self):
        return f"Analytics for {self.date}"

# ✅ 9. System Settings Model
class SystemSettings(models.Model):
    canteen_name = models.CharField(max_length=100, default="College Canteen")
    opening_time = models.TimeField(default='08:00')
    closing_time = models.TimeField(default='22:00')
    order_cutoff_time = models.TimeField(default='21:00')
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(blank=True, null=True)
    low_stock_threshold = models.IntegerField(default=5)
    enable_live_tracking = models.BooleanField(default=True)
    qr_payment_enabled = models.BooleanField(default=True)
    cod_enabled = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "System Settings"

    def __str__(self):
        return f"System Settings - {self.canteen_name}"

# ✅ 10. Audit Log Model
class AuditLog(models.Model):
    ACTION_TYPES = [
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('order_create', 'Order Created'),
        ('order_update', 'Order Updated'),
        ('payment_verified', 'Payment Verified'),
        ('food_create', 'Food Item Created'),
        ('food_update', 'Food Item Updated'),
        ('food_delete', 'Food Item Deleted'),
        ('user_create', 'User Created'),
        ('user_update', 'User Updated'),
        ('stock_update', 'Stock Updated'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=ACTION_TYPES)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.action} by {self.user.username if self.user else 'System'} at {self.created_at}"

# ✅ Helper Functions
def get_today_revenue():
    today = timezone.now().date()
    return Order.objects.filter(
        created_at__date=today,
        payment_status='paid'
    ).aggregate(total=models.Sum('total'))['total'] or 0

def get_weekly_revenue():
    week_ago = timezone.now().date() - timedelta(days=7)
    return Order.objects.filter(
        created_at__date__gte=week_ago,
        payment_status='paid'
    ).aggregate(total=models.Sum('total'))['total'] or 0

def get_monthly_revenue():
    month_ago = timezone.now().date() - timedelta(days=30)
    return Order.objects.filter(
        created_at__date__gte=month_ago,
        payment_status='paid'
    ).aggregate(total=models.Sum('total'))['total'] or 0

def get_top_selling_items(limit=5):
    return FoodItem.objects.annotate(
        total_ordered=models.Sum('orderitem__quantity')
    ).order_by('-total_ordered')[:limit]

def get_low_stock_items():
    return FoodItem.objects.filter(stock__lte=5, stock__gt=0)

def get_out_of_stock_items():
    return FoodItem.objects.filter(stock=0)

def get_pending_cod_orders():
    return Order.objects.filter(payment_method='cod', payment_status='pending')

def get_pending_orders():
    return Order.objects.filter(status__in=['pending', 'confirmed', 'preparing'])

# ✅ 11. PromoCode Model
class PromoCode(models.Model):
    code = models.CharField(max_length=20, unique=True)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    max_uses = models.IntegerField(default=100)
    used_count = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} - {self.discount_percentage}% off"

    def is_valid(self):
        now = timezone.now()
        return (
            self.is_active and
            self.valid_from <= now <= self.valid_until and
            self.used_count < self.max_uses
        )

    def can_be_used(self):
        return self.is_valid()

    def use_code(self):
        if self.can_be_used():
            self.used_count += 1
            self.save()
            return True
        return False

# ✅ 12. Google-Style Review Model
class Review(models.Model):
    RATING_CHOICES = [
        (1, '1 Star'),
        (2, '2 Stars'),
        (3, '3 Stars'),
        (4, '4 Stars'),
        (5, '5 Stars'),
    ]

    REVIEW_STATUS_CHOICES = [
        ('published', 'Published'),
        ('pending', 'Pending Review'),
        ('flagged', 'Flagged'),
        ('removed', 'Removed'),
    ]

    # Core review information
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE, blank=True, null=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, blank=True, null=True)

    # Review content
    rating = models.IntegerField(choices=RATING_CHOICES)
    title = models.CharField(max_length=200, blank=True, null=True, help_text="Optional review title")
    comment = models.TextField(help_text="Detailed review text")

    # Review metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status = models.CharField(max_length=20, choices=REVIEW_STATUS_CHOICES, default='published')

    # Visibility and privacy
    is_public = models.BooleanField(default=True, help_text="Make review visible to other users")
    is_anonymous = models.BooleanField(default=False, help_text="Hide user name from public view")

    # Google-style features
    helpful_votes = models.PositiveIntegerField(default=0, help_text="Number of users who found this helpful")
    business_response = models.TextField(blank=True, null=True, help_text="Official response from canteen management")
    response_date = models.DateTimeField(blank=True, null=True)

    # User experience details
    visit_date = models.DateField(blank=True, null=True, help_text="When did you visit/eat here?")
    would_recommend = models.BooleanField(default=True, help_text="Would you recommend this to others?")
    value_for_money = models.IntegerField(blank=True, null=True, help_text="1-5 rating for value for money")
    service_rating = models.IntegerField(blank=True, null=True, help_text="1-5 rating for service quality")

    # Location and context (for future expansion)
    location = models.CharField(max_length=200, blank=True, null=True, help_text="Specific location/branch")

    # Media attachments (for future photo uploads)
    photos = models.JSONField(default=list, blank=True, help_text="List of photo URLs")

    def __str__(self):
        food_name = self.food_item.name if self.food_item else "General Review"
        return f"Review by {self.user.username} - {food_name} ({self.rating} stars)"

    def get_display_name(self):
        """Return display name based on anonymity setting"""
        if self.is_anonymous:
            return "Anonymous User"
        return self.user.get_full_name() or self.user.username

    def get_user_avatar(self):
        """Return user avatar URL (placeholder for future profile photos)"""
        # This could be expanded to use actual profile photos
        return f"https://ui-avatars.com/api/?name={self.user.username}&background=D32F2F&color=fff&size=128"

    def get_time_ago(self):
        """Return human-readable time since review was posted"""
        from django.utils.timesince import timesince
        return timesince(self.created_at)

    def can_user_edit(self, user):
        """Check if user can edit this review"""
        return user == self.user and self.status in ['published', 'pending']

    def can_business_respond(self, user):
        """Check if user can respond as business owner"""
        return user.is_staff or user.is_superuser

    def add_helpful_vote(self):
        """Increment helpful votes count"""
        self.helpful_votes += 1
        self.save(update_fields=['helpful_votes'])

    def remove_helpful_vote(self):
        """Decrement helpful votes count"""
        if self.helpful_votes > 0:
            self.helpful_votes -= 1
            self.save(update_fields=['helpful_votes'])

    def add_business_response(self, response_text, responding_user):
        """Add official business response"""
        if self.can_business_respond(responding_user):
            self.business_response = response_text
            self.response_date = timezone.now()
            self.save(update_fields=['business_response', 'response_date'])
            return True
        return False

    def get_average_rating(self):
        """Get average rating for the associated food item"""
        if self.food_item:
            reviews = Review.objects.filter(food_item=self.food_item, status='published')
            if reviews.exists():
                return reviews.aggregate(avg_rating=models.Avg('rating'))['avg_rating']
        return None

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['food_item', 'status']),
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['status', 'is_public']),
        ]

# ✅ 13. Review Interaction Model (for helpful votes, etc.)
class ReviewInteraction(models.Model):
    INTERACTION_CHOICES = [
        ('helpful', 'Marked as Helpful'),
        ('not_helpful', 'Marked as Not Helpful'),
        ('report', 'Reported Review'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    review = models.ForeignKey(Review, on_delete=models.CASCADE)
    interaction_type = models.CharField(max_length=20, choices=INTERACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.interaction_type} on {self.review}"

    class Meta:
        unique_together = ['user', 'review']
        ordering = ['-created_at']

# ✅ Banner Management Model
class Banner(models.Model):
    BANNER_TYPE_CHOICES = [
        ('hero', 'Hero Banner'),
        ('special', 'Today\'s Special'),
    ]
    
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    banner_type = models.CharField(max_length=20, choices=BANNER_TYPE_CHOICES, default='hero')
    food_item = models.ForeignKey(FoodItem, on_delete=models.SET_NULL, blank=True, null=True)
    original_price = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    discounted_price = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    button_text = models.CharField(max_length=50, default='Order Now')
    button_link = models.CharField(max_length=200, default='/dashboard/')
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField(blank=True, null=True)
    end_date = models.DateTimeField(blank=True, null=True)
    display_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.get_banner_type_display()} - {self.title}"
    
    def get_savings(self):
        """Calculate savings amount"""
        if self.original_price and self.discounted_price:
            return self.original_price - self.discounted_price
        return 0
    
    class Meta:
        ordering = ['display_order', '-created_at']
