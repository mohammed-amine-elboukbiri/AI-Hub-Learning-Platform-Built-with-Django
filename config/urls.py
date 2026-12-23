"""
URL configuration for AI Hub platform.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('comptes/', include('comptes.urls')),
    path('', include('core.urls')),
    path('stats/', include('statistiques.urls')),
    path('analysis/', include('analysis.urls')),
    path('viz/', include('visualization.urls')),
    path('algebra/', include('algebre.urls')),
]
