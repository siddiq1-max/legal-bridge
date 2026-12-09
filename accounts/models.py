from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model supporting Admin, Lawyer, and Client roles."""

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        LAWYER = 'LAWYER', 'Lawyer'
        CLIENT = 'CLIENT', 'Client'

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
        db_index=True,
    )
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    profile_photo = models.ImageField(
        upload_to='profiles/',
        blank=True,
        null=True,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users'
        ordering = ['-date_joined']

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_lawyer_role(self):
        return self.role == self.Role.LAWYER

    @property
    def is_client_role(self):
        return self.role == self.Role.CLIENT

    def get_display_name(self):
        full = self.get_full_name().strip()
        return full if full else self.username

    def __str__(self):
        return f'{self.get_display_name()} ({self.get_role_display()})'
