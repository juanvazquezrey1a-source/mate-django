from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("temas/", views.catalogo_temas, name="catalogo_temas"),
    path("tema/<slug:slug>/", views.detalle_tema, name="detalle_tema"),
    path("simulador/", views.simulador, name="simulador"),
]
