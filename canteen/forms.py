# forms.py
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import UserProfile, FoodItem, Order, Rating, SystemSettings

# ✅ User Registration Form with Admission Number
class UserRegistrationForm(UserCreationForm):
    admission_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your admission number'
        })
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm your password'
        })
    )

    class Meta:
        model = User
        fields = ['admission_number', 'password1', 'confirm_password']

    def clean_admission_number(self):
        admission_number = self.cleaned_data['admission_number']
        if UserProfile.objects.filter(admission_number=admission_number).exists():
            raise forms.ValidationError("This admission number is already registered.")
        return admission_number

    def clean_confirm_password(self):
        password1 = self.cleaned_data.get('password1')
        confirm_password = self.cleaned_data.get('confirm_password')
        if password1 and confirm_password and password1 != confirm_password:
            raise forms.ValidationError("Passwords do not match.")
        return confirm_password

# ✅ User Profile Update Form
class UserProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['admission_number', 'profile_pic', 'phone_number']
        widgets = {
            'admission_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your admission number'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your phone number'
            }),
            'profile_pic': forms.FileInput(attrs={
                'class': 'form-control'
            })
        }

# ✅ User Account Form (for username updates)
class UserAccountForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your username'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your email'
            })
        }

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.exclude(pk=self.instance.pk).filter(username=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

# ✅ Admin User Form
class AdminUserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

# ✅ Admin Profile Form
class AdminProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['admission_number', 'phone_number', 'is_active']
        widgets = {
            'admission_number': forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

# ✅ Food Item Form
class FoodItemForm(forms.ModelForm):
    # Make preparation_time optional with a sensible default
    preparation_time = forms.IntegerField(
        required=False,
        initial=15,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Preparation time in minutes (optional)'
        })
    )
    class Meta:
        model = FoodItem
        fields = ['name', 'price', 'category', 'description', 'stock', 'is_available', 'is_special', 'is_featured', 'is_combo', 'preparation_time', 'image']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter food item name'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter price',
                'step': '0.01'
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter description'
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter stock quantity'
            }),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_special': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_combo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'image': forms.FileInput(attrs={'class': 'form-control'})
        }

# ✅ Order Status Update Form
class OrderStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'})
        }

# ✅ Rating and Review Form
class RatingForm(forms.ModelForm):
    class Meta:
        model = Rating
        fields = ['rating', 'review']
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-select'}),
            'review': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Share your experience (optional)'
            })
        }

# ✅ Payment Verification Form
class PaymentVerificationForm(forms.Form):
    transaction_id = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter transaction ID'
        })
    )
    amount = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter amount paid',
            'step': '0.01'
        })
    )

# ✅ System Settings Form
class SystemSettingsForm(forms.ModelForm):
    class Meta:
        model = SystemSettings
        fields = ['canteen_name', 'opening_time', 'closing_time', 'order_cutoff_time', 'maintenance_mode', 'maintenance_message', 'low_stock_threshold', 'enable_live_tracking', 'qr_payment_enabled', 'cod_enabled']
        widgets = {
            'canteen_name': forms.TextInput(attrs={'class': 'form-control'}),
            'opening_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'closing_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'order_cutoff_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'maintenance_message': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'low_stock_threshold': forms.NumberInput(attrs={'class': 'form-control'}),
            'maintenance_mode': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'enable_live_tracking': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'qr_payment_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'cod_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

# ✅ Notification Form
class NotificationForm(forms.Form):
    NOTIFICATION_TYPES = [
        ('announcement', 'Announcement'),
        ('order_status', 'Order Status Update'),
        ('stock_alert', 'Stock Alert'),
        ('system', 'System Notification'),
    ]

    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter notification title'
        })
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Enter notification message'
        })
    )
    notification_type = forms.ChoiceField(
        choices=NOTIFICATION_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    is_broadcast = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

# ✅ Search Form
class SearchForm(forms.Form):
    query = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search food items...'
        })
    )
    category = forms.ChoiceField(
        choices=[('', 'All Categories')] + FoodItem.CATEGORY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    sort_by = forms.ChoiceField(
        choices=[
            ('name', 'Name'),
            ('price_low', 'Price: Low to High'),
            ('price_high', 'Price: High to Low'),
            ('rating', 'Rating'),
            ('newest', 'Newest')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

# ✅ Order Filter Form
class OrderFilterForm(forms.Form):
    STATUS_CHOICES = [('', 'All Status')] + Order.STATUS_CHOICES
    PAYMENT_CHOICES = [('', 'All Payments')] + Order.PAYMENT_STATUS_CHOICES

    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    payment_status = forms.ChoiceField(
        choices=PAYMENT_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
