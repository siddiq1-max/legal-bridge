from django.db.models import Q

from .models import LegalCase


def get_accessible_cases(user):
    """Return LegalCase queryset scoped to the user's role."""
    qs = LegalCase.objects.select_related('client__user', 'assigned_lawyer__user', 'created_by')
    if user.is_admin_role:
        return qs
    if user.is_lawyer_role and hasattr(user, 'lawyer_profile'):
        return qs.filter(Q(assigned_lawyer=user.lawyer_profile) | Q(created_by=user)).distinct()
    if user.is_client_role and hasattr(user, 'client_profile'):
        return qs.filter(client=user.client_profile)
    return qs.none()


def can_edit_case(user, legal_case):
    if user.is_admin_role:
        return True
    if user.is_lawyer_role and hasattr(user, 'lawyer_profile'):
        return (
            legal_case.assigned_lawyer_id == user.lawyer_profile.id
            or legal_case.created_by_id == user.id
        )
    return False
