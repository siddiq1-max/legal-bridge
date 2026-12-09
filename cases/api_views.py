from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import IsAdminRole
from .models import CaseActivity
from .serializers import CaseActivitySerializer, LegalCaseSerializer
from .services import get_accessible_cases


class LegalCaseViewSet(viewsets.ModelViewSet):
    serializer_class = LegalCaseSerializer
    filterset_fields = ['status', 'category', 'priority', 'assigned_lawyer', 'client']
    search_fields = ['case_id', 'title', 'description', 'court_name', 'opposing_party']
    ordering_fields = ['created_at', 'filing_date', 'hearing_date', 'priority']

    def get_queryset(self):
        return get_accessible_cases(self.request.user)

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAdminRole()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        user = self.request.user
        extra = {'created_by': user}
        if user.is_client_role and hasattr(user, 'client_profile'):
            extra['client'] = user.client_profile
        legal_case = serializer.save(**extra)
        CaseActivity.objects.create(
            case=legal_case,
            user=user,
            action_type=CaseActivity.ActionType.CREATED,
            description=f'Case {legal_case.case_id} created via REST API.',
        )

    def perform_update(self, serializer):
        old_status = self.get_object().status
        updated = serializer.save()
        if updated.status != old_status:
            CaseActivity.objects.create(
                case=updated,
                user=self.request.user,
                action_type=CaseActivity.ActionType.STATUS_CHANGED,
                description=f'Status updated to {updated.get_status_display()} via API.',
            )

    @action(detail=True, methods=['get', 'post'])
    def activities(self, request, pk=None):
        legal_case = self.get_object()
        if request.method == 'GET':
            qs = legal_case.activities.select_related('user').all()
            return Response(CaseActivitySerializer(qs, many=True).data)

        description = (request.data.get('description') or '').strip()
        if not description:
            return Response({'detail': 'description is required.'}, status=status.HTTP_400_BAD_REQUEST)
        activity = CaseActivity.objects.create(
            case=legal_case,
            user=request.user,
            action_type=request.data.get('action_type', CaseActivity.ActionType.NOTE_ADDED),
            description=description,
        )
        return Response(CaseActivitySerializer(activity).data, status=status.HTTP_201_CREATED)
