from django.conf import settings
from django.db import models


class ClientProfile(models.Model):
    """Profile record for a Client user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='client_profile',
    )
    company_name = models.CharField(max_length=150, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    occupation = models.CharField(max_length=120, blank=True)
    id_proof_number = models.CharField(max_length=60, blank=True)
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'clients'
        ordering = ['user__first_name', 'user__username']

    @property
    def full_name(self):
        return self.user.get_display_name()

    def __str__(self):
        if self.company_name:
            return f'{self.full_name} — {self.company_name}'
        return self.full_name
