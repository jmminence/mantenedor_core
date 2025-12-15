from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from .forms import UsuarioCorredorForm
from .models import Usuario


@login_required
def logout_view(request: HttpRequest) -> HttpResponse:
    """
    Cierra la sesión del usuario y redirige al login.
    Permitimos GET para simplificar el flujo en este entorno.
    """

    logout(request)
    return redirect("usuarios:login")


@login_required
def crear_usuario(request: HttpRequest) -> HttpResponse:
    """
    Pantalla de configuración para crear nuevos usuarios con rol.
    Solo accesible para usuarios administradores.
    """

    if not (
        request.user.is_staff
        or getattr(request.user, "rol", None) == Usuario.ROL_ADMIN
    ):
        messages.error(request, "No tienes permisos para crear usuarios.")
        return redirect("home")

    if request.method == "POST":
        form = UsuarioCorredorForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            messages.success(
                request,
                f"Usuario '{usuario.username}' creado correctamente con rol {usuario.rol}.",
            )
            return redirect("usuarios:crear_usuario")
    else:
        form = UsuarioCorredorForm()

    return render(
        request,
        "usuarios/crear_usuario.html",
        {"form": form},
    )
