from rest_framework import permissions, viewsets

from accounts.permissions import IsAdminOrLawyer, IsAdminRole
from .models import ClientProfile
from .serializers import ClientCreateSerializer, ClientProfileSerializer


class ClientViewSet(viewsets.ModelViewSet):
    search_fields = [
        'user__first_name',
        'user__last_name',
        'user__email',
        'company_name',
        'occupation',
    ]

    def get_queryset(self):
        qs = ClientProfile.objects.select_related('user').all()
        user = self.request.user
        if user.is_client_role:
            return qs.filter(user=user)
        return qs

    def get_serializer_class(self):
        if self.action == 'create':
            return ClientCreateSerializer
        return ClientProfileSerializer

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAdminRole()]
        if self.action == 'create':
            return [IsAdminOrLawyer()]
        return [permissions.IsAuthenticated()]
