from datetime import datetime
from typing import Any, Dict, Optional

from django.conf import settings

from pymongo import MongoClient


def get_auditoria_collection():
    """
    Devuelve la colección de MongoDB donde se almacenan los logs de auditoría.
    """

    uri = settings.MONGODB_SETTINGS["URI"]
    db_name = settings.MONGODB_SETTINGS["DB_NAME"]

    client = MongoClient(uri)
    db = client[db_name]
    return db["logs_auditoria"]


def registrar_log_auditoria(
    *,
    id_corredor: Optional[int],
    usuario_email: str,
    accion: str,
    tabla_afectada: str,
    id_documento: Optional[int] = None,
    payload_anterior: Optional[Dict[str, Any]] = None,
    payload_nuevo: Optional[Dict[str, Any]] = None,
    ip: Optional[str] = None,
    dispositivo: Optional[str] = None,
) -> None:
    """
    Registra un documento de log en MongoDB según el modelo entidad-relación
    indicado (Log_auditoria).
    """

    coleccion = get_auditoria_collection()

    doc = {
        "id_corredor": id_corredor,
        "usuario_email": usuario_email,
        "fecha": datetime.utcnow(),
        "accion": accion,
        "tabla_afectada": tabla_afectada,
        "id_documento": id_documento,
        "payload_anterior": payload_anterior,
        "payload_nuevo": payload_nuevo,
        "ip": ip,
        "dispositivo": dispositivo,
    }

    coleccion.insert_one(doc)


