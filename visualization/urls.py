from django.urls import path
from . import views

urlpatterns = [
    path('', views.viz_select, name='viz_select'),
    path('<int:file_id>/', views.visualization_lab, name='visualization_lab'),
]

