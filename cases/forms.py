from django import forms

from config.form_mixins import BootstrapFormMixin
from .models import CaseActivity, LegalCase


class LegalCaseForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = LegalCase
        fields = (
            'title',
            'category',
            'status',
            'priority',
            'client',
            'assigned_lawyer',
            'filing_date',
            'hearing_date',
            'court_name',
            'opposing_party',
            'description',
        )
        widgets = {
            'filing_date': forms.DateInput(attrs={'type': 'date'}),
            'hearing_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and user.is_client_role and hasattr(user, 'client_profile'):
            self.fields['client'].queryset = self.fields['client'].queryset.filter(pk=user.client_profile.pk)
            self.fields['client'].initial = user.client_profile
            if not self.instance.pk:
                self.fields['status'].initial = LegalCase.Status.PENDING
                self.fields['status'].disabled = True
        self._apply_bootstrap_classes()

    def clean(self):
        cleaned = super().clean()
        filing = cleaned.get('filing_date')
        hearing = cleaned.get('hearing_date')
        if filing and hearing and hearing < filing:
            self.add_error('hearing_date', 'Hearing date cannot be earlier than the filing date.')
        return cleaned


class CaseNoteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CaseActivity
        fields = ('description',)
        widgets = {
            'description': forms.Textarea(
                attrs={'rows': 2, 'placeholder': 'Add a case update, hearing note, or internal remark...'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
