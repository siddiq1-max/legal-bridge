from django.urls import path

from . import views

app_name = 'lawyers'

urlpatterns = [
    path('', views.lawyer_list, name='lawyer_list'),
    path('create/', views.lawyer_create, name='lawyer_create'),
    path('<int:pk>/', views.lawyer_detail, name='lawyer_detail'),
    path('<int:pk>/edit/', views.lawyer_update, name='lawyer_update'),
    path('<int:pk>/delete/', views.lawyer_delete, name='lawyer_delete'),
    path('<int:pk>/assign-case/', views.assign_case_to_lawyer, name='assign_case'),
]
