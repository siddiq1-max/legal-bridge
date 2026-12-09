from django.conf import settings
from django.utils import timezone


def global_ui_context(request):
    """Inject shared navigation badges and AI configuration status into templates."""
    ai_configured = bool(getattr(settings, 'AI_API_KEY', '').strip())
    upcoming_count = 0

    if request.user.is_authenticated:
        from appointments.models import Appointment

        now = timezone.now()
        qs = Appointment.objects.filter(
            scheduled_at__gte=now,
            status__in=[
                Appointment.Status.SCHEDULED,
                Appointment.Status.CONFIRMED,
            ],
        )
        if request.user.is_lawyer_role and hasattr(request.user, 'lawyer_profile'):
            qs = qs.filter(lawyer=request.user.lawyer_profile)
        elif request.user.is_client_role and hasattr(request.user, 'client_profile'):
            qs = qs.filter(client=request.user.client_profile)
        upcoming_count = qs.count()

    return {
        'ai_configured': ai_configured,
        'ai_provider': getattr(settings, 'AI_PROVIDER', 'gemini'),
        'upcoming_appointments_badge': upcoming_count,
    }
