from django.urls import path

from .api_views import (
    AICaseSearchAPIView,
    AIExtractDocumentInfoAPIView,
    AIStatusAPIView,
    AISummarizeCaseAPIView,
    AISummarizeDocumentAPIView,
)

urlpatterns = [
    path('status/', AIStatusAPIView.as_view(), name='api-ai-status'),
    path('summarize-document/', AISummarizeDocumentAPIView.as_view(), name='api-ai-summarize-doc'),
    path('extract-info/', AIExtractDocumentInfoAPIView.as_view(), name='api-ai-extract-info'),
    path('summarize-case/', AISummarizeCaseAPIView.as_view(), name='api-ai-summarize-case'),
    path('search-assist/', AICaseSearchAPIView.as_view(), name='api-ai-search-assist'),
]
