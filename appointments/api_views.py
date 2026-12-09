from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from cases.models import CaseActivity
from .models import Appointment
from .serializers import AppointmentSerializer


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'appointment_type', 'lawyer', 'client', 'case']
    search_fields = ['title', 'location_or_link', 'notes']

    def get_queryset(self):
        qs = Appointment.objects.select_related('lawyer__user', 'client__user', 'case')
        user = self.request.user
        if user.is_admin_role:
            return qs
        if user.is_lawyer_role and hasattr(user, 'lawyer_profile'):
            return qs.filter(lawyer=user.lawyer_profile)
        if user.is_client_role and hasattr(user, 'client_profile'):
            return qs.filter(client=user.client_profile)
        return qs.none()

    def perform_create(self, serializer):
        extra = {'created_by': self.request.user}
        if self.request.user.is_client_role and hasattr(self.request.user, 'client_profile'):
            extra['client'] = self.request.user.client_profile
        appt = serializer.save(**extra)
        if appt.case:
            CaseActivity.objects.create(
                case=appt.case,
                user=self.request.user,
                action_type=CaseActivity.ActionType.APPOINTMENT_SCHEDULED,
                description=f'Appointment "{appt.title}" scheduled via REST API.',
            )

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        appt = self.get_object()
        appt.status = Appointment.Status.CANCELLED
        appt.save(update_fields=['status', 'updated_at'])
        return Response({'detail': f'Appointment "{appt.title}" cancelled.'}, status=status.HTTP_200_OK)
