from django.urls import path
from . import views

urlpatterns = [
    # Uploaded files are private: they are only served to their owner.
    path('media/<path:path>', views.media, name='media'),
    path('', views.dashboard, name='dashboard'),
    path('files/', views.file_list, name='file_list'),
    path('files/upload/', views.file_upload, name='file_upload'),
    path('files/<int:file_id>/', views.file_detail, name='file_detail'),
    path('files/<int:file_id>/delete/', views.file_delete, name='file_delete'),
    path('history/', views.history, name='history'),
    path('history/<int:pk>/', views.history_detail, name='history_detail'),
    path('history/<int:pk>/delete/', views.history_delete, name='history_delete'),
    path('export/<str:export_type>/<int:pk>/', views.export_results, name='export_results'),
]

