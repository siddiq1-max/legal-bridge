from django import forms
from django.utils import timezone

from cases.services import get_accessible_cases
from config.form_mixins import BootstrapFormMixin
from .models import Appointment


class AppointmentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Appointment
        fields = (
            'title',
            'appointment_type',
            'case',
            'lawyer',
            'client',
            'scheduled_at',
            'duration_minutes',
            'location_or_link',
            'status',
            'notes',
        )
        widgets = {
            'scheduled_at': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['scheduled_at'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']
        if user is not None:
            self.fields['case'].queryset = get_accessible_cases(user)
            if user.is_client_role and hasattr(user, 'client_profile'):
                self.fields['client'].queryset = self.fields['client'].queryset.filter(pk=user.client_profile.pk)
                self.fields['client'].initial = user.client_profile
            elif user.is_lawyer_role and hasattr(user, 'lawyer_profile') and not self.instance.pk:
                self.fields['lawyer'].initial = user.lawyer_profile
        self._apply_bootstrap_classes()

    def clean_scheduled_at(self):
        dt = self.cleaned_data.get('scheduled_at')
        if dt and not self.instance.pk and dt < timezone.now() - timezone.timedelta(minutes=5):
            raise forms.ValidationError('New appointments cannot be scheduled in the past.')
        return dt
