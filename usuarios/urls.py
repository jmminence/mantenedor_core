from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "usuarios"

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="usuarios/login.html",
        ),
        name="login",
    ),
    path("logout/", views.logout_view, name="logout"),
    path(
        "configuracion/",
        views.configuracion_sistema,
        name="configuracion_sistema",
    ),
    path("configuracion/usuarios/nuevo/", views.crear_usuario, name="crear_usuario"),
]


