from django.conf import settings
from django.db import models


class AIInteractionLog(models.Model):
    """Audit log of real AI API invocations across documents, cases, and searches."""

    class TaskType(models.TextChoices):
        DOCUMENT_SUMMARY = 'DOCUMENT_SUMMARY', 'Document Summarization'
        DOCUMENT_EXTRACT = 'DOCUMENT_EXTRACT', 'Key Info Extraction'
        CASE_SUMMARY = 'CASE_SUMMARY', 'Case Summarization'
        CASE_SEARCH = 'CASE_SEARCH', 'AI Case Search Assistance'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='ai_logs',
    )
    task_type = models.CharField(max_length=30, choices=TaskType.choices)
    case = models.ForeignKey(
        'cases.LegalCase',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_logs',
    )
    document = models.ForeignKey(
        'documents.CaseDocument',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_logs',
    )
    query_text = models.TextField(blank=True)
    response_text = models.TextField()
    provider = models.CharField(max_length=40, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ai_interaction_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_task_type_display()} ({self.created_at:%Y-%m-%d %H:%M})'
