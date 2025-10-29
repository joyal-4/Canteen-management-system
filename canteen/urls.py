from django.urls import path
from . import views
from . import api_views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('my-notifications/', views.my_notifications, name='my_notifications'),
    
    # JWT API URLs
    path('api/auth/login/', api_views.api_login, name='api_login'),
    path('api/auth/admin-login/', api_views.api_admin_login, name='api_admin_login'),
    path('api/auth/signup/', api_views.api_signup, name='api_signup'),
    path('api/auth/logout/', api_views.api_logout, name='api_logout'),
    path('api/auth/profile/', api_views.api_user_profile, name='api_user_profile'),
    path('api/dashboard/data/', api_views.api_dashboard_data, name='api_dashboard_data'),
    
    # Cart and Order URLs
    path('cart/', views.view_cart, name='view_cart'),
    path('add-to-cart/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/increase/<int:item_id>/', views.increase_quantity, name='increase_quantity'),
    path('cart/decrease/<int:item_id>/', views.decrease_quantity, name='decrease_quantity'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/clear/', views.clear_cart, name='clear_cart'),
    path('checkout/', views.place_order, name='place_order'),
    
    # Order URLs
    path('payment-qr/<int:order_id>/', views.payment_qr, name='payment_qr'),
    path('order-confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    path('order-tracking/<int:order_id>/', views.order_tracking, name='order_tracking'),
    
    # Profile URLs
    path('profile/', views.profile_view, name='profile'),
    path('feedback/', views.feedback_form, name='feedback_form'),
    path('feedback/food/<int:food_item_id>/', views.feedback_form, name='feedback_food'),
    path('reviews/', views.reviews_page, name='reviews_page'),
    path('rate-food/<int:food_item_id>/', views.rate_food_item, name='rate_food_item'),
    path('password_change/', auth_views.PasswordChangeView.as_view(template_name='canteen/password_change.html'), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(template_name='canteen/password_change_done.html'), name='password_change_done'),
    
    # Admin URLs - Dashboard & Analytics
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-analytics/', views.admin_analytics, name='admin_analytics'),
    path('admin-get-stats/', views.admin_get_stats, name='admin_get_stats'),
    
    # Admin URLs - Food Management
    path('admin-food-management/', views.admin_food_management, name='admin_food_management'),
    path('admin-add-food-item/', views.admin_add_food_item, name='admin_add_food_item'),
    path('admin-edit-food-item/<int:item_id>/', views.admin_edit_food_item, name='admin_edit_food_item'),
    
    # Admin URLs - Order Management
    path('admin-orders/', views.admin_manage_orders, name='admin_manage_orders'),
    path('admin-update-order/<int:order_id>/', views.admin_update_order_status, name='admin_update_order_status'),
    
    # Admin URLs - User Management
    path('admin-user-management/', views.admin_user_management, name='admin_user_management'),
    
    # Admin URLs - Feedback Management
    path('admin-feedback-management/', views.admin_feedback_management, name='admin_feedback_management'),
    
    # Admin URLs - Notification Management
    path('admin-notification-management/', views.admin_notification_management, name='admin_notification_management'),
    
    # Admin URLs - System Settings
    path('admin-system-settings/', views.admin_system_settings, name='admin_system_settings'),
    path('admin-banner-management/', views.admin_banner_management, name='admin_banner_management'),
    
    # Admin URLs - User Management
    path('admin-edit-user/<int:user_id>/', views.admin_edit_user, name='admin_edit_user'),
    
    # Admin URLs - Order Management
    path('admin-order-details/<int:order_id>/', views.admin_order_details, name='admin_order_details'),
    
    # Admin URLs - Export
    path('admin-export/', views.admin_export_data, name='admin_export_data'),
    
    # Test URL
    path('test-api/', views.test_api, name='test_api'),
    path('test-admin-login/', views.test_admin_login, name='test_admin_login'),
]
