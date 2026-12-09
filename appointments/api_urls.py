from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import AppointmentViewSet

router = DefaultRouter()
router.register('', AppointmentViewSet, basename='api-appointments')

urlpatterns = [
    path('', include(router.urls)),
]
