from django.urls import path

from . import views

app_name = 'ai_assistant'

urlpatterns = [
    path('', views.ai_hub, name='ai_hub'),
    path('cases/<int:pk>/summarize/', views.summarize_case_view, name='summarize_case'),
    path('documents/<int:pk>/summarize/', views.summarize_document_view, name='summarize_document'),
    path('documents/<int:pk>/extract/', views.extract_document_info_view, name='extract_document_info'),
]
