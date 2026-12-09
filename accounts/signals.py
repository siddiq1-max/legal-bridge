from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User


@receiver(post_save, sender=User)
def ensure_role_profile(sender, instance, created, **kwargs):
    """Ensure every Lawyer or Client user has a corresponding profile record."""
    if not created:
        return

    if instance.role == User.Role.LAWYER:
        from lawyers.models import LawyerProfile

        LawyerProfile.objects.get_or_create(
            user=instance,
            defaults={
                'bar_registration_number': f'LB-BAR-{instance.id:05d}',
            },
        )
    elif instance.role == User.Role.CLIENT:
        from clients.models import ClientProfile

        ClientProfile.objects.get_or_create(user=instance)
