from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    FoodItem, Order, OrderItem, UserProfile, CartItem, 
    Rating, Notification, Analytics, SystemSettings, AuditLog,
    PromoCode, Review, Banner
)

# ✅ Inline OrderItem display inside Order page
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ('food_item', 'quantity', 'price', 'subtotal')
    extra = 0

    def subtotal(self, obj):
        return f"₹{obj.subtotal()}"
    subtotal.short_description = 'Subtotal'

# ✅ Inline CartItem display
class CartItemInline(admin.TabularInline):
    model = CartItem
    readonly_fields = ('food_item', 'quantity', 'added_at', 'subtotal')
    extra = 0

    def subtotal(self, obj):
        return f"₹{obj.subtotal()}"
    subtotal.short_description = 'Subtotal'

# ✅ Inline Rating display
class RatingInline(admin.TabularInline):
    model = Rating
    readonly_fields = ('user', 'food_item', 'rating', 'review', 'created_at')
    extra = 0

# ✅ Custom Admin for Order
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'user', 'created_at', 'status', 'payment_status', 'total_display', 'payment_method')
    list_filter = ('status', 'payment_status', 'payment_method', 'created_at')
    search_fields = ('user__username', 'order_number', 'user__userprofile__admission_number')
    readonly_fields = ('order_number', 'created_at', 'updated_at')
    inlines = [OrderItemInline]
    list_per_page = 20
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'user', 'status', 'total')
        }),
        ('Payment Information', {
            'fields': ('payment_status', 'payment_method', 'payment_verified', 'payment_verification_time')
        }),
        ('Timing', {
            'fields': ('created_at', 'updated_at', 'estimated_ready_time', 'actual_ready_time')
        }),
        ('Additional Information', {
            'fields': ('note',)
        }),
    )

    def total_display(self, obj):
        return f"₹{obj.total}"
    total_display.short_description = 'Total'

    actions = ['mark_as_confirmed', 'mark_as_preparing', 'mark_as_ready', 'mark_as_delivered', 'mark_as_cancelled']

    def mark_as_confirmed(self, request, queryset):
        queryset.update(status='confirmed')
    mark_as_confirmed.short_description = "Mark selected orders as confirmed"

    def mark_as_preparing(self, request, queryset):
        queryset.update(status='preparing')
    mark_as_preparing.short_description = "Mark selected orders as preparing"

    def mark_as_ready(self, request, queryset):
        queryset.update(status='ready')
    mark_as_ready.short_description = "Mark selected orders as ready"

    def mark_as_delivered(self, request, queryset):
        queryset.update(status='delivered')
    mark_as_delivered.short_description = "Mark selected orders as delivered"

    def mark_as_cancelled(self, request, queryset):
        queryset.update(status='cancelled')
    mark_as_cancelled.short_description = "Mark selected orders as cancelled"

# ✅ Custom Admin for FoodItem
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'category', 'stock', 'stock_status', 'is_available', 'average_rating')
    list_filter = ('category', 'is_available', 'is_special', 'is_combo', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('average_rating', 'total_ratings', 'created_at', 'updated_at')
    list_editable = ('stock', 'is_available', 'price')
    inlines = [RatingInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'category', 'price')
        }),
        ('Stock Management', {
            'fields': ('stock', 'is_available', 'preparation_time')
        }),
        ('Special Features', {
            'fields': ('is_special', 'is_combo')
        }),
        ('Media', {
            'fields': ('image',)
        }),
        ('Rating Information', {
            'fields': ('average_rating', 'total_ratings')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def price_display(self, obj):
        return f"₹{obj.price}"
    price_display.short_description = 'Price'

    def stock_status(self, obj):
        if obj.stock == 0:
            return format_html('<span style="color: red;">❌ Out of Stock</span>')
        elif obj.stock <= 5:
            return format_html('<span style="color: orange;">⚠️ Low ({})</span>', obj.stock)
        else:
            return format_html('<span style="color: green;">✅ OK</span>')
    stock_status.short_description = 'Stock Status'

    actions = ['mark_as_available', 'mark_as_unavailable', 'reset_stock']

    def mark_as_available(self, request, queryset):
        queryset.update(is_available=True)
    mark_as_available.short_description = "Mark selected items as available"

    def mark_as_unavailable(self, request, queryset):
        queryset.update(is_available=False)
    mark_as_unavailable.short_description = "Mark selected items as unavailable"

    def reset_stock(self, request, queryset):
        queryset.update(stock=0, is_available=False)
    reset_stock.short_description = "Reset stock to 0 and mark as unavailable"

# ✅ Custom Admin for UserProfile
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'admission_number', 'profile_pic_display', 'phone_number', 'is_active', 'last_login')
    search_fields = ('user__username', 'admission_number', 'phone_number')
    list_filter = ('is_active', 'created_at')
    readonly_fields = ('admission_number', 'created_at')
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'admission_number', 'phone_number')
        }),
        ('Profile', {
            'fields': ('profile_pic',)
        }),
        ('Status', {
            'fields': ('is_active', 'last_login')
        }),
        ('System', {
            'fields': ('username_updated', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def profile_pic_display(self, obj):
        if obj.profile_pic:
            return format_html('<span style="color: green;">✅ Has Profile Pic</span>')
        return format_html('<span style="color: red;">❌ No Profile Pic</span>')
    profile_pic_display.short_description = 'Profile Picture'

    actions = ['activate_users', 'deactivate_users']

    def activate_users(self, request, queryset):
        queryset.update(is_active=True)
    activate_users.short_description = "Activate selected users"

    def deactivate_users(self, request, queryset):
        queryset.update(is_active=False)
    deactivate_users.short_description = "Deactivate selected users"

# ✅ Custom Admin for CartItem
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'food_item', 'quantity', 'subtotal_display', 'added_at')
    list_filter = ('added_at', 'food_item__category')
    search_fields = ('user__username', 'food_item__name')
    readonly_fields = ('added_at',)

    def subtotal_display(self, obj):
        return f"₹{obj.subtotal()}"
    subtotal_display.short_description = 'Subtotal'

# ✅ Custom Admin for Rating
class RatingAdmin(admin.ModelAdmin):
    list_display = ('user', 'food_item', 'rating_stars', 'created_at')
    list_filter = ('rating', 'created_at', 'food_item__category')
    search_fields = ('user__username', 'food_item__name', 'review')
    readonly_fields = ('created_at',)

    def rating_stars(self, obj):
        return '⭐' * obj.rating
    rating_stars.short_description = 'Rating'

# ✅ Custom Admin for Notification
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'notification_type', 'user', 'is_read', 'is_broadcast', 'created_at')
    list_filter = ('notification_type', 'is_read', 'is_broadcast', 'created_at')
    search_fields = ('title', 'message', 'user__username')
    readonly_fields = ('created_at',)

    actions = ['mark_as_read', 'mark_as_unread']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = "Mark selected notifications as read"

    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
    mark_as_unread.short_description = "Mark selected notifications as unread"

# ✅ Custom Admin for Analytics
class AnalyticsAdmin(admin.ModelAdmin):
    list_display = ('date', 'total_orders', 'total_revenue_display', 'total_users', 'peak_hour')
    list_filter = ('date',)
    readonly_fields = ('date',)
    date_hierarchy = 'date'

    def total_revenue_display(self, obj):
        return f"₹{obj.total_revenue}"
    total_revenue_display.short_description = 'Total Revenue'

# ✅ Custom Admin for SystemSettings
class SystemSettingsAdmin(admin.ModelAdmin):
    list_display = ('canteen_name', 'opening_time', 'closing_time', 'maintenance_mode')
    readonly_fields = ('id',)

    def has_add_permission(self, request):
        # Only allow one system settings instance
        return not SystemSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        # Don't allow deletion of system settings
        return False

# ✅ Custom Admin for AuditLog
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'user', 'ip_address', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('description', 'user__username', 'ip_address')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        # Don't allow manual creation of audit logs
        return False

    def has_change_permission(self, request, obj=None):
        # Don't allow editing of audit logs
        return False

# ✅ Custom Admin for PromoCode
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_percentage', 'valid_from', 'valid_until', 'used_count', 'max_uses', 'is_active', 'status')
    list_filter = ('is_active', 'valid_from', 'valid_until')
    search_fields = ('code',)
    readonly_fields = ('used_count', 'created_at')
    
    fieldsets = (
        ('Code Information', {
            'fields': ('code', 'discount_percentage')
        }),
        ('Validity', {
            'fields': ('valid_from', 'valid_until', 'max_uses')
        }),
        ('Status', {
            'fields': ('is_active', 'used_count')
        }),
        ('System', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

    def status(self, obj):
        if obj.is_valid():
            return format_html('<span style="color: green;">✅ Valid</span>')
        else:
            return format_html('<span style="color: red;">❌ Invalid</span>')
    status.short_description = 'Status'

    actions = ['activate_codes', 'deactivate_codes', 'reset_usage']

    def activate_codes(self, request, queryset):
        queryset.update(is_active=True)
    activate_codes.short_description = "Activate selected promo codes"

    def deactivate_codes(self, request, queryset):
        queryset.update(is_active=False)
    deactivate_codes.short_description = "Deactivate selected promo codes"

    def reset_usage(self, request, queryset):
        queryset.update(used_count=0)
    reset_usage.short_description = "Reset usage count for selected codes"

# ✅ Custom Admin for Review (formerly Feedback)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'food_item', 'order', 'rating_stars', 'is_public', 'status', 'created_at')
    list_filter = ('rating', 'is_public', 'status', 'created_at', 'food_item__category')
    search_fields = ('user__username', 'comment', 'food_item__name', 'title')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Review Information', {
            'fields': ('user', 'food_item', 'order', 'rating', 'title')
        }),
        ('Content', {
            'fields': ('comment', 'is_public', 'is_anonymous')
        }),
        ('Experience Details', {
            'fields': ('would_recommend', 'value_for_money', 'service_rating', 'visit_date'),
            'classes': ('collapse',)
        }),
        ('Google-Style Features', {
            'fields': ('helpful_votes', 'business_response', 'response_date'),
            'classes': ('collapse',)
        }),
        ('Status & Moderation', {
            'fields': ('status',)
        }),
        ('System', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def rating_stars(self, obj):
        return '⭐' * obj.rating
    rating_stars.short_description = 'Rating'

    actions = ['make_public', 'make_private', 'publish_reviews', 'flag_reviews']

    def make_public(self, request, queryset):
        queryset.update(is_public=True)
    make_public.short_description = "Make selected reviews public"

    def make_private(self, request, queryset):
        queryset.update(is_public=False)
    make_private.short_description = "Make selected reviews private"

    def publish_reviews(self, request, queryset):
        queryset.update(status='published')
    publish_reviews.short_description = "Publish selected reviews"

    def flag_reviews(self, request, queryset):
        queryset.update(status='flagged')
    flag_reviews.short_description = "Flag selected reviews for review"

# ✅ Register all models
admin.site.register(FoodItem, FoodItemAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(OrderItem)
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(CartItem, CartItemAdmin)
admin.site.register(Rating, RatingAdmin)
admin.site.register(Notification, NotificationAdmin)
admin.site.register(Analytics, AnalyticsAdmin)
admin.site.register(SystemSettings, SystemSettingsAdmin)
admin.site.register(AuditLog, AuditLogAdmin)
admin.site.register(PromoCode, PromoCodeAdmin)
admin.site.register(Review, ReviewAdmin)
admin.site.register(Banner)

# ✅ Customize admin site
admin.site.site_header = "Canteen Management System"
admin.site.site_title = "Canteen Admin"
admin.site.index_title = "Welcome to Canteen Management System"
