from django.conf import settings
from django.db import models


class Appointment(models.Model):
    """Scheduled legal consultation, hearing, or meeting between lawyer and client."""

    class AppointmentType(models.TextChoices):
        CONSULTATION = 'CONSULTATION', 'Initial Consultation'
        COURT_HEARING = 'COURT_HEARING', 'Court Hearing Prep'
        CASE_REVIEW = 'CASE_REVIEW', 'Case Review'
        MEDIATION = 'MEDIATION', 'Mediation Session'
        DOCUMENT_SIGNING = 'DOCUMENT_SIGNING', 'Document Signing'

    class Status(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    case = models.ForeignKey(
        'cases.LegalCase',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
    )
    lawyer = models.ForeignKey(
        'lawyers.LawyerProfile',
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    client = models.ForeignKey(
        'clients.ClientProfile',
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    title = models.CharField(max_length=200)
    appointment_type = models.CharField(
        max_length=30,
        choices=AppointmentType.choices,
        default=AppointmentType.CONSULTATION,
    )
    scheduled_at = models.DateTimeField(db_index=True)
    duration_minutes = models.PositiveIntegerField(default=30)
    location_or_link = models.CharField(
        max_length=255,
        blank=True,
        help_text='Office room, court location, or video meeting URL',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
        db_index=True,
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_appointments',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'appointments'
        ordering = ['scheduled_at']

    @property
    def status_badge_class(self):
        return {
            self.Status.SCHEDULED: 'info text-dark',
            self.Status.CONFIRMED: 'primary',
            self.Status.COMPLETED: 'success',
            self.Status.CANCELLED: 'danger',
        }.get(self.status, 'secondary')

    def __str__(self):
        return f'{self.title} ({self.scheduled_at:%Y-%m-%d %H:%M})'
