from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class LegalCase(models.Model):
    """Core legal case entity linking clients, lawyers, documents, and activities."""

    class Category(models.TextChoices):
        CIVIL = 'Civil', 'Civil'
        CRIMINAL = 'Criminal', 'Criminal'
        CORPORATE = 'Corporate', 'Corporate'
        FAMILY = 'Family', 'Family'
        PROPERTY = 'Property', 'Property'
        IP = 'Intellectual Property', 'Intellectual Property'
        LABOR = 'Labor & Employment', 'Labor & Employment'
        TAX = 'Tax', 'Tax'
        OTHER = 'Other', 'Other'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'

    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        URGENT = 'URGENT', 'Urgent'

    case_id = models.CharField(max_length=30, unique=True, editable=False, db_index=True)
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(
        max_length=50,
        choices=Category.choices,
        default=Category.CIVIL,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )
    client = models.ForeignKey(
        'clients.ClientProfile',
        on_delete=models.CASCADE,
        related_name='cases',
    )
    assigned_lawyer = models.ForeignKey(
        'lawyers.LawyerProfile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_cases',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_cases',
    )
    filing_date = models.DateField(default=timezone.localdate)
    hearing_date = models.DateField(null=True, blank=True)
    court_name = models.CharField(max_length=200, blank=True)
    opposing_party = models.CharField(max_length=200, blank=True)
    ai_summary = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'legal_cases'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.case_id:
            year = (self.filing_date or timezone.localdate()).year
            prefix = f'LB-{year}-'
            with transaction.atomic():
                last_case = (
                    LegalCase.objects.select_for_update()
                    .filter(case_id__startswith=prefix)
                    .order_by('-case_id')
                    .first()
                )
                if last_case:
                    try:
                        last_seq = int(last_case.case_id.split('-')[-1])
                    except (ValueError, IndexError):
                        last_seq = 0
                else:
                    last_seq = 0
                self.case_id = f'{prefix}{last_seq + 1:04d}'
        super().save(*args, **kwargs)

    @property
    def status_badge_class(self):
        return {
            self.Status.PENDING: 'warning text-dark',
            self.Status.IN_PROGRESS: 'primary',
            self.Status.COMPLETED: 'success',
        }.get(self.status, 'secondary')

    @property
    def priority_badge_class(self):
        return {
            self.Priority.LOW: 'secondary',
            self.Priority.MEDIUM: 'info text-dark',
            self.Priority.HIGH: 'warning text-dark',
            self.Priority.URGENT: 'danger',
        }.get(self.priority, 'secondary')

    def __str__(self):
        return f'{self.case_id} — {self.title}'


class CaseActivity(models.Model):
    """Audit trail of case events, assignments, status changes, and notes."""

    class ActionType(models.TextChoices):
        CREATED = 'CREATED', 'Case Created'
        UPDATED = 'UPDATED', 'Case Updated'
        STATUS_CHANGED = 'STATUS_CHANGED', 'Status Changed'
        LAWYER_ASSIGNED = 'LAWYER_ASSIGNED', 'Lawyer Assigned'
        DOCUMENT_UPLOADED = 'DOCUMENT_UPLOADED', 'Document Uploaded'
        APPOINTMENT_SCHEDULED = 'APPOINTMENT_SCHEDULED', 'Appointment Scheduled'
        AI_ANALYZED = 'AI_ANALYZED', 'AI Analysis Generated'
        NOTE_ADDED = 'NOTE_ADDED', 'Note Added'

    case = models.ForeignKey(
        LegalCase,
        on_delete=models.CASCADE,
        related_name='activities',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='case_activities',
    )
    action_type = models.CharField(
        max_length=40,
        choices=ActionType.choices,
        default=ActionType.UPDATED,
    )
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'case_activities'
        ordering = ['-created_at']
        verbose_name_plural = 'Case activities'

    def __str__(self):
        return f'{self.case.case_id} | {self.get_action_type_display()}'
