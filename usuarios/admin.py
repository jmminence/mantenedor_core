from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Corredor, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Rol en CORE", {"fields": ("rol",)}),
    )
    list_display = ("username", "email", "rol", "is_staff", "is_active")
    list_filter = ("rol", "is_staff", "is_active")


@admin.register(Corredor)
class CorredorAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "email", "usuario", "activo", "fecha_creacion")
    list_filter = ("activo",)
    search_fields = ("nombre", "email", "usuario__username")
