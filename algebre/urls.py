from django.urls import path
from . import views

urlpatterns = [
    path('', views.linear_algebra, name='linear_algebra'),
]
