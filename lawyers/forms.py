from django import forms
from django.contrib.auth import get_user_model

from config.form_mixins import BootstrapFormMixin
from .models import LawyerProfile

User = get_user_model()


class LawyerCreateForm(BootstrapFormMixin, forms.ModelForm):
    """Create a new Lawyer User + LawyerProfile in one form."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Initial account password'}),
        min_length=8,
    )

    class Meta:
        model = LawyerProfile
        fields = (
            'bar_registration_number',
            'specialization',
            'experience_years',
            'qualification',
            'office_location',
            'hourly_rate',
            'availability_status',
            'bio',
            'is_verified',
        )
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email


class LawyerUpdateForm(BootstrapFormMixin, forms.ModelForm):
    """Update an existing Lawyer's user info and professional profile."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)

    class Meta:
        model = LawyerProfile
        fields = (
            'bar_registration_number',
            'specialization',
            'experience_years',
            'qualification',
            'office_location',
            'hourly_rate',
            'availability_status',
            'bio',
            'is_verified',
        )
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user_id:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email
            self.fields['phone'].initial = self.instance.user.phone
            self.fields['address'].initial = self.instance.user.address
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.user_id:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise forms.ValidationError('Another user already uses this email.')
        return email


class AssignCaseForm(BootstrapFormMixin, forms.Form):
    case = forms.ModelChoiceField(queryset=None, label='Select Case to Assign')

    def __init__(self, *args, **kwargs):
        from cases.models import LegalCase

        super().__init__(*args, **kwargs)
        self.fields['case'].queryset = LegalCase.objects.select_related('client__user').order_by('-created_at')
        self._apply_bootstrap_classes()
