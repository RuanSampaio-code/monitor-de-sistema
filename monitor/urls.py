from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('processos/', views.processos, name='processos'),
    path('processo/<int:pid>/', views.detalhe_processo, name='detalhe_processo'),
    path('api/system-info/', views.system_info_api, name='system_info_api'),
    path('api/processes/', views.processes_api, name='processes_api'),
    path('api/process/<int:pid>/', views.process_detail_api, name='process_detail_api'),
]