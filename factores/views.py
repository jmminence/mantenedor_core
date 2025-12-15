import csv
from decimal import Decimal
from io import TextIOWrapper

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from auditoria.services import registrar_log_auditoria
from usuarios.models import Corredor

from .models import CalificacionTributaria, ErrorValidacion, FactorTributario


@login_required
def lista_calificaciones(request: HttpRequest) -> HttpResponse:
    """
    Lista simple de calificaciones tributarias del corredor autenticado.
    """

    try:
        corredor = request.user.corredor
    except Corredor.DoesNotExist:
        messages.error(request, "Tu usuario no está asociado a un corredor.")
        return redirect("home")

    calificaciones = CalificacionTributaria.objects.filter(corredor=corredor)
    return render(
        request,
        "factores/lista_calificaciones.html",
        {"calificaciones": calificaciones},
    )


@login_required
def detalle_calificacion(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Muestra el detalle de una calificación: factores y errores de validación.
    Solo accesible para el corredor dueño de la calificación.
    """

    try:
        corredor = request.user.corredor
    except Corredor.DoesNotExist:
        messages.error(request, "Tu usuario no está asociado a un corredor.")
        return redirect("home")

    try:
        calificacion = CalificacionTributaria.objects.get(
            pk=pk,
            corredor=corredor,
        )
    except CalificacionTributaria.DoesNotExist:
        raise Http404("Calificación no encontrada o no pertenece a este corredor.")

    factores = FactorTributario.objects.filter(calificacion=calificacion)
    errores = ErrorValidacion.objects.filter(calificacion=calificacion)

    return render(
        request,
        "factores/detalle_calificacion.html",
        {
            "calificacion": calificacion,
            "factores": factores,
            "errores": errores,
        },
    )


@login_required
@transaction.atomic
def carga_masiva_factores(request: HttpRequest) -> HttpResponse:
    """
    Permite subir un archivo CSV con factores tributarios y valida que
    la suma de los valores no exceda 1.00000000.

    Formato esperado de CSV (encabezados):
    posicion,valor
    """

    try:
        corredor = request.user.corredor
    except Corredor.DoesNotExist:
        messages.error(request, "Tu usuario no está asociado a un corredor.")
        return redirect("home")

    if request.method == "POST":
        archivo = request.FILES.get("archivo")
        if not archivo:
            messages.error(request, "Debes seleccionar un archivo.")
            return redirect("factores:carga_masiva")

        nombre_archivo = archivo.name
        tamano_archivo = archivo.size

        # Por ahora asumimos CSV; luego podemos extender a XLSX.
        formato_archivo = CalificacionTributaria.FORMATO_CSV

        calificacion = CalificacionTributaria.objects.create(
            corredor=corredor,
            nombre_archivo=nombre_archivo,
            formato_archivo=formato_archivo,
            tamano_archivo=tamano_archivo,
            suma_factores=Decimal("0"),
            estado=CalificacionTributaria.ESTADO_PENDIENTE,
        )

        suma_factores = Decimal("0")
        errores = []

        # Decodificar archivo como texto y leer como CSV
        wrapper = TextIOWrapper(archivo.file, encoding="utf-8")
        lector = csv.DictReader(wrapper)

        fila_num = 1  # para mensajes (sin encabezado)
        for fila in lector:
            fila_num += 1
            posicion = fila.get("posicion")
            valor_str = fila.get("valor")

            if not posicion or not valor_str:
                errores.append(
                    ErrorValidacion(
                        calificacion=calificacion,
                        fila=fila_num,
                        mensaje="Falta 'posicion' o 'valor' en la fila.",
                        detalle={"fila": fila},
                    )
                )
                continue

            try:
                valor = Decimal(valor_str)
            except Exception:
                errores.append(
                    ErrorValidacion(
                        calificacion=calificacion,
                        fila=fila_num,
                        mensaje="Valor no es un decimal válido.",
                        detalle={"fila": fila},
                    )
                )
                continue

            FactorTributario.objects.create(
                corredor=corredor,
                calificacion=calificacion,
                posicion=posicion,
                valor=valor,
            )
            suma_factores += valor

        # Guardar errores (si los hay)
        if errores:
            ErrorValidacion.objects.bulk_create(errores)

        # Regla de validación: suma_factores <= 1.00000000
        calificacion.suma_factores = suma_factores
        if suma_factores > Decimal("1.00000000"):
            calificacion.estado = CalificacionTributaria.ESTADO_RECHAZADA
            messages.error(
                request,
                f"La suma de los factores ({suma_factores}) excede 1.00000000. "
                "La calificación ha sido RECHAZADA.",
            )
        else:
            calificacion.estado = CalificacionTributaria.ESTADO_VALIDADA
            messages.success(
                request,
                f"Calificación creada correctamente. Suma de factores: {suma_factores}.",
            )

        calificacion.save()

        # Registrar en MongoDB
        registrar_log_auditoria(
            id_corredor=corredor.id,
            usuario_email=request.user.email,
            accion="CARGA_MASIVA_FACTORES",
            tabla_afectada="calificacion_tributaria",
            id_documento=calificacion.id,
            payload_anterior=None,
            payload_nuevo={
                "suma_factores": str(suma_factores),
                "estado": calificacion.estado,
            },
            ip=request.META.get("REMOTE_ADDR"),
            dispositivo=request.META.get("HTTP_USER_AGENT"),
        )

        return redirect("factores:lista_calificaciones")

    return render(request, "factores/carga_masiva.html")
