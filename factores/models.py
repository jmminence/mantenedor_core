from decimal import Decimal

from django.conf import settings
from django.db import models

from usuarios.models import Corredor


class CalificacionTributaria(models.Model):
    """
    Registro de una calificación tributaria asociada a la carga de un archivo.

    Aquí se centraliza la información del archivo de entrada y el resultado
    de la validación de factores.
    """

    FORMATO_CSV = "CSV"
    FORMATO_XLSX = "XLSX"

    FORMATOS_ARCHIVO = [
        (FORMATO_CSV, "CSV"),
        (FORMATO_XLSX, "Excel (XLSX)"),
    ]

    ESTADO_PENDIENTE = "PENDIENTE"
    ESTADO_VALIDADA = "VALIDADA"
    ESTADO_RECHAZADA = "RECHAZADA"

    ESTADOS_CHOICES = [
        (ESTADO_PENDIENTE, "Pendiente de validación"),
        (ESTADO_VALIDADA, "Validada"),
        (ESTADO_RECHAZADA, "Rechazada"),
    ]

    corredor = models.ForeignKey(
        Corredor,
        on_delete=models.CASCADE,
        related_name="calificaciones",
    )
    nombre_archivo = models.CharField(max_length=255)
    formato_archivo = models.CharField(
        max_length=10,
        choices=FORMATOS_ARCHIVO,
    )
    tamano_archivo = models.BigIntegerField(
        help_text="Tamaño del archivo en bytes.",
    )
    suma_factores = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        help_text="Suma de los factores tributarios del archivo.",
    )
    fecha_carga = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS_CHOICES,
        default=ESTADO_PENDIENTE,
    )
    observaciones = models.TextField(blank=True)

    class Meta:
        db_table = "calificacion_tributaria"
        ordering = ["-fecha_carga"]

    def __str__(self) -> str:
        return f"Calificación {self.id} - corredor {self.corredor_id}"


class FactorTributario(models.Model):
    """
    Factor tributario individual asociado a una calificación.

    La precisión de 8 decimales se garantiza con DecimalField.
    """

    corredor = models.ForeignKey(
        Corredor,
        on_delete=models.CASCADE,
        related_name="factores",
    )
    calificacion = models.ForeignKey(
        CalificacionTributaria,
        on_delete=models.CASCADE,
        related_name="factores",
    )
    posicion = models.CharField(max_length=100)
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        help_text="Valor del factor tributario (hasta 8 decimales).",
    )

    class Meta:
        db_table = "factor_tributario"

    def __str__(self) -> str:
        return f"Factor {self.valor} (pos {self.posicion})"


class ErrorValidacion(models.Model):
    """
    Errores detectados durante la carga/validación de una calificación.

    Permite guardar qué falló en cada fila o registro del archivo.
    """

    calificacion = models.ForeignKey(
        CalificacionTributaria,
        on_delete=models.CASCADE,
        related_name="errores_validacion",
    )
    fila = models.IntegerField(
        null=True,
        blank=True,
        help_text="Número de fila en el archivo origen (si aplica).",
    )
    mensaje = models.TextField()
    detalle = models.JSONField(null=True, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "error_validacion"

    def __str__(self) -> str:
        return f"Error en calificación {self.calificacion_id}: {self.mensaje[:50]}"


class ConfiguracionValidacion(models.Model):
    """
    Configuración global de validación de factores.

    Por ahora solo manejamos el límite máximo permitido para la suma de
    factores, pero se puede extender en el futuro.
    """

    limite_suma_factores = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        default=Decimal("1.00000000"),
        help_text="Límite máximo permitido para la suma de factores.",
    )
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "configuracion_validacion"

    def __str__(self) -> str:
        return f"Configuración validación (límite={self.limite_suma_factores})"

    @classmethod
    def get_config(cls) -> "ConfiguracionValidacion":
        """
        Devuelve la configuración única del sistema, creándola si no existe.
        """

        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={"limite_suma_factores": Decimal("1.00000000")},
        )
        return obj
