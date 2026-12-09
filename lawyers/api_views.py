from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import IsAdminRole
from cases.models import CaseActivity, LegalCase
from .models import LawyerProfile
from .serializers import LawyerCreateSerializer, LawyerProfileSerializer


class LawyerViewSet(viewsets.ModelViewSet):
    queryset = LawyerProfile.objects.select_related('user').all()
    filterset_fields = ['specialization', 'availability_status', 'is_verified']
    search_fields = [
        'user__first_name',
        'user__last_name',
        'user__email',
        'bar_registration_number',
        'office_location',
    ]

    def get_serializer_class(self):
        if self.action == 'create':
            return LawyerCreateSerializer
        return LawyerProfileSerializer

    def get_permissions(self):
        if self.action in ('create', 'destroy', 'assign_case'):
            return [IsAdminRole()]
        return [permissions.IsAuthenticated()]

    @action(detail=True, methods=['post'], url_path='assign-case')
    def assign_case(self, request, pk=None):
        lawyer = self.get_object()
        case_pk = request.data.get('case_id')
        if not case_pk:
            return Response(
                {'detail': 'case_id (numeric ID or case code) is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        case = LegalCase.objects.filter(
            pk=case_pk if str(case_pk).isdigit() else -1
        ).first() or LegalCase.objects.filter(case_id=str(case_pk)).first()

        if not case:
            return Response({'detail': 'Legal case not found.'}, status=status.HTTP_404_NOT_FOUND)

        case.assigned_lawyer = lawyer
        if case.status == LegalCase.Status.PENDING:
            case.status = LegalCase.Status.IN_PROGRESS
        case.save()

        CaseActivity.objects.create(
            case=case,
            user=request.user,
            action_type=CaseActivity.ActionType.LAWYER_ASSIGNED,
            description=f'Assigned lawyer {lawyer.full_name} via API.',
        )
        return Response({'detail': f'Case {case.case_id} assigned to {lawyer.full_name}.'})
