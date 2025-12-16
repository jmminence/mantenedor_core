from datetime import datetime, time
from typing import Any, Dict, List, Optional
import csv

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from factores.models import FactorTributario

from .services import get_auditoria_collection


def _parse_fecha(fecha_str: str | None) -> Optional[datetime]:
    if not fecha_str:
        return None
    try:
        # formato esperado: YYYY-MM-DD
        fecha = datetime.strptime(fecha_str, "%Y-%m-%d")
        return fecha
    except ValueError:
        return None


@login_required
def lista_logs(request: HttpRequest) -> HttpResponse:
    """
    Lista de logs de auditoría de carga masiva con filtros por:
    - id_corredor
    - fecha (opcional)

    Muestra columnas similares al sistema original:
    Acción, ID Corredor, ID Calificación, Factores.
    """

    coleccion = get_auditoria_collection()

    id_corredor_texto = request.GET.get("id_corredor", "").strip()
    fecha_texto = request.GET.get("fecha", "").strip()

    consulta: Dict[str, Any] = {}

    # Solo registros de carga masiva de factores
    consulta["accion"] = "CARGA_MASIVA_FACTORES"

    # Filtro por id_corredor
    if id_corredor_texto:
        try:
            consulta["id_corredor"] = int(id_corredor_texto)
        except ValueError:
            # Si no es entero, simplemente no filtramos por id_corredor
            pass

    # Filtro por fecha única (opcional)
    fecha = _parse_fecha(fecha_texto)
    if fecha:
        consulta["fecha"] = {
            "$gte": datetime.combine(fecha.date(), time.min),
            "$lte": datetime.combine(fecha.date(), time.max),
        }

    cursor = (
        coleccion.find(consulta)
        .sort("fecha", -1)  # descendente
        .limit(500)
    )

    logs: List[Dict[str, Any]] = list(cursor)

    # Obtener factores asociados a cada calificación (id_documento)
    cal_ids = [log.get("id_documento") for log in logs if log.get("id_documento")]
    factores_map: Dict[int, List[str]] = {}
    if cal_ids:
        qs = (
            FactorTributario.objects.filter(calificacion_id__in=cal_ids)
            .order_by("posicion")
            .values("calificacion_id", "valor")
        )
        for item in qs:
            cal_id = item["calificacion_id"]
            factores_map.setdefault(cal_id, []).append(str(item["valor"]))

    for log in logs:
        cal_id = log.get("id_documento")
        valores = factores_map.get(cal_id, [])
        log["factores_str"] = f"[{','.join(valores)}]" if valores else ""

    # Exportar a CSV si se solicita
    if request.GET.get("exportar") == "1":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=auditoria_carga_masiva.csv"
        writer = csv.writer(response)
        writer.writerow(["Accion", "ID Corredor", "ID Calificacion", "Factores"])
        for log in logs:
            writer.writerow(
                [
                    log.get("accion", ""),
                    log.get("id_corredor", ""),
                    log.get("id_documento", ""),
                    log.get("factores_str", ""),
                ]
            )
        return response

    contexto = {
        "logs": logs,
        "id_corredor": id_corredor_texto,
        "fecha": fecha_texto,
    }

    return render(request, "auditoria/lista_logs.html", contexto)
