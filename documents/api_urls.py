from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import CaseDocumentViewSet

router = DefaultRouter()
router.register('', CaseDocumentViewSet, basename='api-documents')

urlpatterns = [
    path('', include(router.urls)),
]
