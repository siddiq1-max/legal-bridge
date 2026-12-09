from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import LegalCaseViewSet

router = DefaultRouter()
router.register('', LegalCaseViewSet, basename='api-cases')

urlpatterns = [
    path('', include(router.urls)),
]
