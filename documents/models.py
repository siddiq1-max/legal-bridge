import os

from django.conf import settings
from django.db import models


class CaseDocument(models.Model):
    """Uploaded legal document attached to a specific LegalCase."""

    class Category(models.TextChoices):
        EVIDENCE = 'Evidence', 'Evidence'
        CONTRACT = 'Contract', 'Contract / Agreement'
        PLEADING = 'Pleading', 'Pleading / Petition'
        COURT_ORDER = 'Court Order', 'Court Order / Judgment'
        ID_PROOF = 'ID Proof', 'Identification Proof'
        CORRESPONDENCE = 'Correspondence', 'Legal Correspondence'
        OTHER = 'Other', 'Other'

    case = models.ForeignKey(
        'cases.LegalCase',
        on_delete=models.CASCADE,
        related_name='documents',
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_documents',
    )
    title = models.CharField(max_length=255)
    category = models.CharField(
        max_length=40,
        choices=Category.choices,
        default=Category.OTHER,
        db_index=True,
    )
    file = models.FileField(upload_to='case_documents/%Y/%m/')
    file_size = models.PositiveBigIntegerField(default=0)
    file_extension = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)
    extracted_text = models.TextField(blank=True)
    ai_summary = models.TextField(blank=True)
    ai_key_info = models.JSONField(default=dict, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'case_documents'
        ordering = ['-uploaded_at']

    def save(self, *args, **kwargs):
        if self.file:
            try:
                self.file_size = self.file.size
            except Exception:
                pass
            _, ext = os.path.splitext(self.file.name)
            self.file_extension = ext.lower()
        super().save(*args, **kwargs)

    @property
    def filename(self):
        return os.path.basename(self.file.name) if self.file else ''

    @property
    def readable_file_size(self):
        size = float(self.file_size or 0)
        for unit in ('B', 'KB', 'MB', 'GB'):
            if size < 1024.0:
                return f'{size:.1f} {unit}'
            size /= 1024.0
        return f'{size:.1f} TB'

    def __str__(self):
        return f'{self.title} ({self.case.case_id})'
