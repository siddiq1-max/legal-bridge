from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm, UserCreationForm

from config.form_mixins import BootstrapFormMixin
from .models import User


class LoginForm(BootstrapFormMixin, forms.Form):
    """Login form supporting either username or email."""

    username = forms.CharField(
        label='Username or Email',
        widget=forms.TextInput(attrs={'placeholder': 'Enter username or email', 'autofocus': True}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter your password'}),
    )
    remember_me = forms.BooleanField(required=False, initial=True)

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        self.user_cache = None
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean(self):
        cleaned = super().clean()
        identifier = (cleaned.get('username') or '').strip()
        password = cleaned.get('password')

        if identifier and password:
            login_username = identifier
            if '@' in identifier:
                matched = User.objects.filter(email__iexact=identifier).first()
                if matched:
                    login_username = matched.username

            user = authenticate(self.request, username=login_username, password=password)
            if user is None:
                raise forms.ValidationError('Invalid username/email or password.')
            if not user.is_active:
                raise forms.ValidationError('This account has been deactivated.')
            self.user_cache = user
        return cleaned

    def get_user(self):
        return self.user_cache


class UserRegistrationForm(BootstrapFormMixin, UserCreationForm):
    """Public registration form for Clients and Lawyers."""

    PUBLIC_ROLE_CHOICES = (
        (User.Role.CLIENT, 'Client'),
        (User.Role.LAWYER, 'Lawyer'),
    )

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    role = forms.ChoiceField(choices=PUBLIC_ROLE_CHOICES, initial=User.Role.CLIENT)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'phone', 'role')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class ProfileUpdateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'address', 'profile_photo')
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another user already uses this email address.')
        return email


class AdminUserCreateForm(BootstrapFormMixin, UserCreationForm):
    """Admin form to create a user of any role."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'phone', 'role', 'is_active')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class AdminUserUpdateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'address', 'role', 'is_active')
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class StyledPasswordResetForm(BootstrapFormMixin, PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class StyledSetPasswordForm(BootstrapFormMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
