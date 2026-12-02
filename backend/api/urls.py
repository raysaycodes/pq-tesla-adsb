from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health),
    path("schemes", views.schemes),
    path("results", views.results_index),
    path("results/<str:experiment>", views.results_detail),
    path("runs", views.runs),
]
