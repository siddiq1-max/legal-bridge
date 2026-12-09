from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import LawyerViewSet

router = DefaultRouter()
router.register('', LawyerViewSet, basename='api-lawyers')

urlpatterns = [
    path('', include(router.urls)),
]
