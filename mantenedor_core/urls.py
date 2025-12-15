"""
URL configuration for mantenedor_core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.shortcuts import redirect, render
from django.urls import include, path


def raiz(request):
    """
    Vista raíz del sistema.
    - Si el usuario NO está autenticado, redirige al login.
    - Si ya está autenticado, muestra el contenedor principal (home).
    """

    if not request.user.is_authenticated:
        return redirect("usuarios:login")
    return render(request, "home.html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", raiz, name="home"),
    path("usuarios/", include("usuarios.urls")),
    path("factores/", include("factores.urls")),
    path("auditoria/", include("auditoria.urls")),
]
