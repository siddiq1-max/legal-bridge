from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .api_views import (
    ChangePasswordAPIView,
    LoginAPIView,
    ProfileAPIView,
    RegisterAPIView,
    UserAdminViewSet,
)

router = DefaultRouter()
router.register('users', UserAdminViewSet, basename='api-users')

urlpatterns = [
    path('register/', RegisterAPIView.as_view(), name='api-register'),
    path('login/', LoginAPIView.as_view(), name='api-login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='api-token-refresh'),
    path('profile/', ProfileAPIView.as_view(), name='api-profile'),
    path('change-password/', ChangePasswordAPIView.as_view(), name='api-change-password'),
    path('', include(router.urls)),
]
