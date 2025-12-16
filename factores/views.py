import csv
from decimal import Decimal, InvalidOperation
from io import TextIOWrapper

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from auditoria.services import registrar_log_auditoria
from usuarios.models import Corredor

from .models import (
    CalificacionTributaria,
    ConfiguracionValidacion,
    ErrorValidacion,
    FactorTributario,
)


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

    vista_previa: list[Decimal] | None = None
    suma_factores_preview: Decimal | None = None
    factores_texto = ""
    nombre_archivo_manual = ""

    if request.method == "POST":
        # Modo entrada manual (ID corredor, nombre archivo, factores)
        accion = request.POST.get("accion")
        if accion in {"vista_previa", "carga_masiva_texto"}:
            factores_texto = (request.POST.get("factores_texto") or "").strip()
            nombre_archivo_manual = (
                request.POST.get("nombre_archivo") or "factores_manual.csv"
            ).strip()

            if not factores_texto:
                messages.error(
                    request,
                    "Debes ingresar al menos un factor separado por comas.",
                )
            else:
                try:
                    partes = [p.strip() for p in factores_texto.split(",") if p.strip()]
                    valores = [Decimal(p) for p in partes]
                    vista_previa = valores
                    suma_factores_preview = sum(valores, Decimal("0"))

                    try:
                        limite = (
                            ConfiguracionValidacion.get_config().limite_suma_factores
                        )
                    except Exception:
                        limite = Decimal("1.00000000")

                    if accion == "vista_previa":
                        # Solo mostramos la vista previa, sin crear registros.
                        if suma_factores_preview > limite:
                            messages.warning(
                                request,
                                f"La suma de factores ({suma_factores_preview}) "
                                f"excede el límite configurado ({limite}).",
                            )
                    elif accion == "carga_masiva_texto":
                        # Creamos la calificación y factores igual que con CSV.
                        calificacion = CalificacionTributaria.objects.create(
                            corredor=corredor,
                            nombre_archivo=nombre_archivo_manual,
                            formato_archivo=CalificacionTributaria.FORMATO_CSV,
                            tamano_archivo=len(valores),
                            suma_factores=Decimal("0"),
                            estado=CalificacionTributaria.ESTADO_PENDIENTE,
                        )

                        suma_factores = Decimal("0")
                        for idx, valor in enumerate(valores, start=1):
                            FactorTributario.objects.create(
                                corredor=corredor,
                                calificacion=calificacion,
                                posicion=str(idx),
                                valor=valor,
                            )
                            suma_factores += valor

                        calificacion.suma_factores = suma_factores
                        if suma_factores > limite:
                            calificacion.estado = CalificacionTributaria.ESTADO_RECHAZADA
                            messages.error(
                                request,
                                f"La suma de los factores ({suma_factores}) excede "
                                f"el límite permitido ({limite}). "
                                "La calificación ha sido RECHAZADA.",
                            )
                        else:
                            calificacion.estado = (
                                CalificacionTributaria.ESTADO_VALIDADA
                            )
                            messages.success(
                                request,
                                "Calificación creada correctamente a partir de los "
                                f"factores ingresados. Suma de factores: {suma_factores}.",
                            )

                        calificacion.save()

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

                except InvalidOperation:
                    messages.error(
                        request,
                        "Alguno de los factores no es un número decimal válido. "
                        "Ejemplo: 0.60, 0.50",
                    )

        else:
            # Modo carga de archivo CSV (comportamiento original)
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

            # Regla de validación: suma_factores <= límite configurado
            try:
                limite = ConfiguracionValidacion.get_config().limite_suma_factores
            except Exception:
                limite = Decimal("1.00000000")
            calificacion.suma_factores = suma_factores
            if suma_factores > limite:
                calificacion.estado = CalificacionTributaria.ESTADO_RECHAZADA
                messages.error(
                    request,
                    f"La suma de los factores ({suma_factores}) excede el límite permitido ({limite}). "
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

    contexto = {
        "id_corredor": getattr(corredor, "id", None),
        "factores_texto": factores_texto,
        "nombre_archivo_manual": nombre_archivo_manual,
        "vista_previa": vista_previa,
        "suma_factores_preview": suma_factores_preview,
    }
    return render(request, "factores/carga_masiva.html", contexto)


@login_required
def validar_precision(request: HttpRequest) -> HttpResponse:
    """
    Vista para validar manualmente una lista de factores (separados por coma)
    y mostrar si la suma es válida (<= 1.00000000).
    """

    factores_texto = ""
    suma_factores: Decimal | None = None
    es_valido: bool | None = None
    mensaje_resultado = ""

    if request.method == "POST":
        factores_texto = (request.POST.get("factores") or "").strip()
        if not factores_texto:
            messages.error(request, "Debes ingresar al menos un factor.")
        else:
            try:
                partes = [p.strip() for p in factores_texto.split(",") if p.strip()]
                valores = [Decimal(p) for p in partes]
                suma_factores = sum(valores, Decimal("0"))
                try:
                    limite = ConfiguracionValidacion.get_config().limite_suma_factores
                except Exception:
                    limite = Decimal("1.00000000")

                if suma_factores <= limite:
                    es_valido = True
                    mensaje_resultado = "La suma de factores es válida (≤ 1.00000000)."
                    messages.success(
                        request,
                        f"La suma de factores es válida ({suma_factores} ≤ {limite}).",
                    )
                else:
                    es_valido = False
                    mensaje_resultado = "La suma de factores NO es válida (supera el límite configurado)."
                    messages.error(
                        request,
                        f"La suma de factores ({suma_factores}) excede el límite permitido ({limite}).",
                    )
            except InvalidOperation:
                es_valido = False
                mensaje_resultado = "Alguno de los factores no es un número decimal válido."
                messages.error(
                    request,
                    "Alguno de los factores no es un número decimal válido. "
                    "Ejemplo: 0.20, 0.30, 0.50",
                )

    contexto = {
        "factores_texto": factores_texto,
        "suma_factores": suma_factores,
        "es_valido": es_valido,
        "mensaje_resultado": mensaje_resultado,
    }
    return render(request, "factores/validar_precision.html", contexto)
