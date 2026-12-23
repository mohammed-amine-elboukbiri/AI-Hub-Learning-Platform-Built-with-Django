from django.urls import path
from . import views, inferential_views

urlpatterns = [
    path('', views.descriptive_stats, name='descriptive_stats'),
    path('<int:file_id>/', views.descriptive_file, name='descriptive_file'),
    path('inferential/', inferential_views.inferential_stats, name='inferential_stats'),
    # Keep legacy URLs working
    path('importer/', views.importer, name='importer'),
    path('analyse/', views.analyse, name='analyse'),
]
