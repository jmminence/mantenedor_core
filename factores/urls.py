from django.urls import path

from . import views

app_name = "factores"

urlpatterns = [
    path("", views.lista_calificaciones, name="lista_calificaciones"),
    path("carga-masiva/", views.carga_masiva_factores, name="carga_masiva"),
    path("validar-precision/", views.validar_precision, name="validar_precision"),
    path("<int:pk>/", views.detalle_calificacion, name="detalle_calificacion"),
]


