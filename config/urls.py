"""
Root URL configuration for Legal Bridge.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    # Web Views
    path('', include('accounts.urls')),
    path('lawyers/', include('lawyers.urls')),
    path('clients/', include('clients.urls')),
    path('cases/', include('cases.urls')),
    path('documents/', include('documents.urls')),
    path('appointments/', include('appointments.urls')),
    path('ai/', include('ai_assistant.urls')),
    # REST API Endpoints
    path('api/auth/', include('accounts.api_urls')),
    path('api/lawyers/', include('lawyers.api_urls')),
    path('api/clients/', include('clients.api_urls')),
    path('api/cases/', include('cases.api_urls')),
    path('api/documents/', include('documents.api_urls')),
    path('api/appointments/', include('appointments.api_urls')),
    path('api/ai/', include('ai_assistant.api_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
