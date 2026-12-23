from django.urls import path
from . import views

urlpatterns = [
    # File selector pages
    path('trends/', views.trend_select, name='trend_select'),
    path('trends/<int:file_id>/', views.trend_analysis, name='trend_analysis'),
    path('combinatorics/', views.combinatorics, name='combinatorics'),
    path('pandas/', views.pandas_select, name='pandas_select'),
    path('pandas/<int:file_id>/', views.pandas_lab, name='pandas_lab'),
    path('scipy/', views.scipy_select, name='scipy_select'),
    path('scipy/<int:file_id>/', views.scipy_lab, name='scipy_lab'),
]

