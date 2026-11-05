from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="statistiques"),
    path("importer/", views.importer, name="importer"),
    path("analyse/", views.analyse, name="analyse"),
]