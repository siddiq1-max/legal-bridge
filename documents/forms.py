import os

from django import forms

from cases.services import get_accessible_cases
from config.form_mixins import BootstrapFormMixin
from .extractors import ALLOWED_UPLOAD_EXTENSIONS
from .models import CaseDocument


class CaseDocumentUploadForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CaseDocument
        fields = ('case', 'title', 'category', 'file', 'description')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['case'].queryset = get_accessible_cases(user)
        self._apply_bootstrap_classes()

    def clean_file(self):
        uploaded = self.cleaned_data.get('file')
        if not uploaded:
            return uploaded
        _, ext = os.path.splitext(uploaded.name)
        if ext.lower() not in ALLOWED_UPLOAD_EXTENSIONS:
            allowed = ', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))
            raise forms.ValidationError(f'Unsupported file type. Allowed extensions: {allowed}')
        if uploaded.size > 15 * 1024 * 1024:
            raise forms.ValidationError('File size must be 15 MB or less.')
        return uploaded
