from django.conf import settings
from django.db import models


class LawyerProfile(models.Model):
    """Professional profile for a Lawyer user."""

    class Specialization(models.TextChoices):
        GENERAL = 'General Practice', 'General Practice'
        CIVIL = 'Civil Law', 'Civil Law'
        CRIMINAL = 'Criminal Law', 'Criminal Law'
        CORPORATE = 'Corporate Law', 'Corporate Law'
        FAMILY = 'Family Law', 'Family Law'
        PROPERTY = 'Property & Real Estate', 'Property & Real Estate'
        IP = 'Intellectual Property', 'Intellectual Property'
        LABOR = 'Labor & Employment', 'Labor & Employment'
        TAX = 'Tax Law', 'Tax Law'

    class Availability(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        BUSY = 'BUSY', 'Busy'
        ON_LEAVE = 'ON_LEAVE', 'On Leave'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='lawyer_profile',
    )
    bar_registration_number = models.CharField(max_length=50, unique=True)
    specialization = models.CharField(
        max_length=100,
        choices=Specialization.choices,
        default=Specialization.GENERAL,
    )
    experience_years = models.PositiveIntegerField(default=0)
    qualification = models.CharField(max_length=200, blank=True)
    office_location = models.CharField(max_length=200, blank=True)
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    availability_status = models.CharField(
        max_length=20,
        choices=Availability.choices,
        default=Availability.AVAILABLE,
    )
    bio = models.TextField(blank=True)
    is_verified = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'lawyers'
        ordering = ['user__first_name', 'user__username']

    @property
    def full_name(self):
        return self.user.get_display_name()

    def __str__(self):
        return f'{self.full_name} ({self.specialization})'
