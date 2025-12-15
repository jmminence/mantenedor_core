from django.contrib import admin

from .models import CalificacionTributaria, ErrorValidacion, FactorTributario


@admin.register(CalificacionTributaria)
class CalificacionTributariaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "corredor",
        "nombre_archivo",
        "formato_archivo",
        "suma_factores",
        "estado",
        "fecha_carga",
    )
    list_filter = ("estado", "formato_archivo", "fecha_carga")
    search_fields = ("nombre_archivo", "corredor__nombre")


@admin.register(FactorTributario)
class FactorTributarioAdmin(admin.ModelAdmin):
    list_display = ("id", "corredor", "calificacion", "posicion", "valor")
    list_filter = ("corredor",)
    search_fields = ("posicion",)


@admin.register(ErrorValidacion)
class ErrorValidacionAdmin(admin.ModelAdmin):
    list_display = ("id", "calificacion", "fila", "mensaje", "fecha_registro")
    list_filter = ("fecha_registro",)
    search_fields = ("mensaje",)
