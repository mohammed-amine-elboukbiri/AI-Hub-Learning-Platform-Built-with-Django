"""
URL configuration for AI Hub platform.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('stats/', include('statistiques.urls')),
    path('analysis/', include('analysis.urls')),
    path('viz/', include('visualization.urls')),
    path('algebra/', include('algebre.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
