from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from factores.models import ConfiguracionValidacion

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


@login_required
def configuracion_sistema(request: HttpRequest) -> HttpResponse:
    """
    Pantalla de configuración del sistema:
    - Gestión de roles de usuarios existentes.
    - Configuración del límite de suma de factores.
    Solo accesible para administradores.
    """

    if not (
        request.user.is_staff
        or getattr(request.user, "rol", None) == Usuario.ROL_ADMIN
    ):
        messages.error(request, "No tienes permisos para acceder a la configuración.")
        return redirect("home")

    usuarios_lista = Usuario.objects.order_by("username")

    try:
        config = ConfiguracionValidacion.get_config()
    except Exception:
        config = None

    if request.method == "POST":
        # Actualizar roles
        if "guardar_roles" in request.POST:
            roles_validos = {valor for valor, _ in Usuario.ROLES_CHOICES}
            cambios = 0
            for usuario in usuarios_lista:
                nuevo_rol = request.POST.get(f"rol_{usuario.id}")
                if nuevo_rol and nuevo_rol in roles_validos and nuevo_rol != usuario.rol:
                    usuario.rol = nuevo_rol
                    usuario.save(update_fields=["rol"])
                    cambios += 1
            if cambios:
                messages.success(
                    request,
                    f"Se actualizaron los roles de {cambios} usuario(s).",
                )
            else:
                messages.info(request, "No hubo cambios en los roles de usuarios.")
            return redirect("usuarios:configuracion_sistema")

        # Actualizar límite de suma de factores
        if "actualizar_limite" in request.POST and config is not None:
            valor_texto = (request.POST.get("limite_suma_factores") or "").strip()
            try:
                nuevo_limite = Decimal(valor_texto)
                if nuevo_limite <= 0:
                    raise InvalidOperation
                config.limite_suma_factores = nuevo_limite
                config.save(update_fields=["limite_suma_factores"])
                messages.success(
                    request,
                    f"Límite de suma de factores actualizado a {nuevo_limite}.",
                )
            except (InvalidOperation, ValueError):
                messages.error(
                    request,
                    "El límite debe ser un número decimal mayor que 0, por ejemplo: 1.00000000.",
                )
            return redirect("usuarios:configuracion_sistema")

    contexto = {
        "usuarios_lista": usuarios_lista,
        "roles_choices": Usuario.ROLES_CHOICES,
        "config": config,
    }

    return render(request, "usuarios/configuracion_sistema.html", contexto)
