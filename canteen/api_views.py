from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .models import UserProfile, FoodItem, CartItem, Order, OrderItem, Rating, Notification, AuditLog
from django.utils import timezone
import json

# Helper function to check if user is admin
def is_admin(user):
    return user.is_superuser or user.is_staff

# Helper function to log admin actions
def log_admin_action(user, action, description, ip_address=None):
    AuditLog.objects.create(
        user=user,
        action=action,
        description=description,
        ip_address=ip_address
    )

# Helper function to create notification
def create_notification(user, title, message, notification_type, is_broadcast=False):
    Notification.objects.create(
        user=user if not is_broadcast else None,
        title=title,
        message=message,
        notification_type=notification_type,
        is_broadcast=is_broadcast
    )

@api_view(['POST'])
@permission_classes([AllowAny])
def api_login(request):
    """Pure JWT Login API - No Django session"""
    print(f"Login API called with method: {request.method}")
    print(f"Content-Type: {request.content_type}")
    print(f"Request body: {request.body}")
    
    try:
        # Handle both JSON and form data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            # Handle form data
            data = request.POST.dict()
        
        login_input = data.get('login')
        password = data.get('password')
        
        print(f"Login input: {login_input}")
        print(f"Password provided: {'yes' if password else 'no'}")
        
        if not login_input or not password:
            print("Missing login or password")
            return Response({
                'error': 'Username/admission number and password are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Try to authenticate with admission number first
        try:
            profile = UserProfile.objects.get(admission_number=login_input)
            user = authenticate(username=profile.user.username, password=password)
            print(f"Authenticated via admission number: {user}")
        except UserProfile.DoesNotExist:
            # If not found by admission number, try username
            user = authenticate(username=login_input, password=password)
            print(f"Authenticated via username: {user}")
        
        if user and user.is_active:
            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            access_token = refresh.access_token
            
            # Update last login
            try:
                profile = UserProfile.objects.get(user=user)
                profile.last_login = timezone.now()
                profile.save()
            except UserProfile.DoesNotExist:
                pass
            
            # Log admin action
            log_admin_action(user, 'login', f'User login via JWT API: {user.username}')
            create_notification(user, 'Login Successful', f'Welcome back, {user.username}!', 'system')
            
            print("Login successful, returning tokens")
            return Response({
                'success': True,
                'message': 'Login successful',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                },
                'tokens': {
                    'access': str(access_token),
                    'refresh': str(refresh),
                }
            }, status=status.HTTP_200_OK)
        else:
            print("Authentication failed")
            return Response({
                'error': 'Invalid credentials or account is inactive'
            }, status=status.HTTP_401_UNAUTHORIZED)
            
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        return Response({
            'error': 'Invalid JSON data'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        print(f"Server error: {e}")
        return Response({
            'error': f'Server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def api_signup(request):
    """Pure JWT Signup API - No Django session"""
    print(f"Signup API called with method: {request.method}")
    print(f"Content-Type: {request.content_type}")
    print(f"Request body: {request.body}")
    
    try:
        # Handle both JSON and form data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            # Handle form data
            data = request.POST.dict()
        
        admission_number = data.get('admission_number')
        password = data.get('password')
        confirm_password = data.get('confirm_password')
        
        print(f"Admission number: {admission_number}")
        print(f"Password provided: {'yes' if password else 'no'}")
        print(f"Confirm password provided: {'yes' if confirm_password else 'no'}")
        
        if not admission_number or not password:
            print("Missing admission number or password")
            return Response({
                'error': 'Admission number and password are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if password != confirm_password:
            print("Passwords do not match")
            return Response({
                'error': 'Passwords do not match'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if admission number already exists
        if UserProfile.objects.filter(admission_number=admission_number).exists():
            print("Admission number already exists")
            return Response({
                'error': 'Admission number already registered'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if username already exists
        username = f"student_{admission_number}"
        if User.objects.filter(username=username).exists():
            print("Username already exists")
            return Response({
                'error': 'Username already exists. Please try a different admission number'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Create user and profile
            user = User.objects.create_user(username=username, password=password)
            profile = UserProfile.objects.create(user=user, admission_number=admission_number)
            
            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            access_token = refresh.access_token
            
            # Log admin action
            log_admin_action(user, 'user_create', f'New user created via JWT API: {username}')
            create_notification(user, 'Welcome!', f'Welcome to Macteen! Your account has been created successfully.', 'system')
            
            print("Signup successful, returning tokens")
            return Response({
                'success': True,
                'message': 'Account created successfully!',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'admission_number': profile.admission_number,
                },
                'tokens': {
                    'access': str(access_token),
                    'refresh': str(refresh),
                }
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            print(f"Error creating account: {e}")
            return Response({
                'error': f'Error creating account: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        return Response({
            'error': 'Invalid JSON data'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        print(f"Server error: {e}")
        return Response({
            'error': f'Server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def api_admin_login(request):
    """Admin Login API - Only for admin users"""
    print(f"Admin Login API called with method: {request.method}")
    print(f"Content-Type: {request.content_type}")
    print(f"Request body: {request.body}")
    
    try:
        # Handle both JSON and form data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            # Handle form data
            data = request.POST.dict()
        
        username = data.get('username')
        password = data.get('password')
        
        print(f"Admin username: {username}")
        print(f"Password provided: {'yes' if password else 'no'}")
        
        if not username or not password:
            print("Missing username or password")
            return Response({
                'error': 'Username and password are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Authenticate user
        user = authenticate(username=username, password=password)
        
        if user and user.is_active:
            # Check if user is admin
            if not is_admin(user):
                print("User is not admin")
                return Response({
                    'error': 'Access denied. Admin privileges required.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            access_token = refresh.access_token
            
            # Update last login
            try:
                profile = UserProfile.objects.get(user=user)
                profile.last_login = timezone.now()
                profile.save()
            except UserProfile.DoesNotExist:
                pass
            
            # Log admin action
            log_admin_action(user, 'admin_login', f'Admin login via JWT API: {user.username}')
            create_notification(user, 'Admin Login Successful', f'Welcome back, {user.username}!', 'system')
            
            print("Admin login successful, returning tokens")
            return Response({
                'success': True,
                'message': 'Admin login successful',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                },
                'tokens': {
                    'access': str(access_token),
                    'refresh': str(refresh),
                }
            }, status=status.HTTP_200_OK)
        else:
            print("Authentication failed")
            return Response({
                'error': 'Invalid credentials or account is inactive'
            }, status=status.HTTP_401_UNAUTHORIZED)
            
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        return Response({
            'error': 'Invalid JSON data'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        print(f"Server error: {e}")
        return Response({
            'error': f'Server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_logout(request):
    """JWT Logout API"""
    try:
        # Get the refresh token from request
        data = json.loads(request.body)
        refresh_token = data.get('refresh')
        
        if refresh_token:
            try:
                # Blacklist the refresh token
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass  # Token might be invalid, but we still want to logout
        
        # Log admin action
        log_admin_action(request.user, 'logout', f'User logout via JWT API: {request.user.username}')
        
        return Response({
            'success': True,
            'message': 'Logout successful'
        }, status=status.HTTP_200_OK)
        
    except json.JSONDecodeError:
        return Response({
            'error': 'Invalid JSON data'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({
            'error': f'Server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_user_profile(request):
    """Get user profile API"""
    try:
        user = request.user
        profile = UserProfile.objects.get(user=user)
        
        return Response({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'admission_number': profile.admission_number,
                'phone_number': profile.phone_number,
                'is_active': profile.is_active,
                'created_at': profile.created_at,
                'last_login': profile.last_login,
            }
        }, status=status.HTTP_200_OK)
        
    except UserProfile.DoesNotExist:
        return Response({
            'error': 'User profile not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            'error': f'Server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_dashboard_data(request):
    """Get dashboard data for authenticated user"""
    try:
        user = request.user
        
        # Get food items
        food_items = FoodItem.objects.filter(stock__gt=0, is_available=True).order_by('-is_special', '-average_rating')
        
        # Get user's recent orders
        recent_orders = Order.objects.filter(user=user).order_by('-created_at')[:5]
        
        # Get user's notifications
        notifications = Notification.objects.filter(user=user, is_read=False).order_by('-created_at')[:3]
        
        return Response({
            'success': True,
            'data': {
                'food_items': [
                    {
                        'id': item.id,
                        'name': item.name,
                        'description': item.description,
                        'price': float(item.price),
                        'image': item.image.url if item.image else None,
                        'category': item.category,
                        'is_special': item.is_special,
                        'average_rating': float(item.average_rating) if item.average_rating else 0,
                        'stock': item.stock,
                    } for item in food_items
                ],
                'recent_orders': [
                    {
                        'id': order.id,
                        'total_amount': float(order.total),
                        'status': order.status,
                        'created_at': order.created_at.isoformat(),
                    } for order in recent_orders
                ],
                'notifications': [
                    {
                        'id': notif.id,
                        'title': notif.title,
                        'message': notif.message,
                        'created_at': notif.created_at.isoformat(),
                    } for notif in notifications
                ],
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                }
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': f'Server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR) 