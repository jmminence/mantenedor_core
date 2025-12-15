from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """
    Usuario del sistema CORE.

    Usamos un usuario personalizado para poder manejar roles
    (corredor, analista, admin) y extender en el futuro si es necesario.
    """

    ROL_CORREDOR = "CORREDOR"
    ROL_ANALISTA = "ANALISTA"
    ROL_ADMIN = "ADMIN"

    ROLES_CHOICES = [
        (ROL_CORREDOR, "Corredor"),
        (ROL_ANALISTA, "Analista tributario"),
        (ROL_ADMIN, "Administrador"),
    ]

    rol = models.CharField(
        max_length=20,
        choices=ROLES_CHOICES,
        default=ROL_CORREDOR,
        help_text="Rol funcional dentro del mantenedor CORE.",
    )

    def __str__(self) -> str:
        return f"{self.username} ({self.rol})"


class Corredor(models.Model):
    """
    Representa a un corredor dentro del sistema.

    Se asocia 1 a 1 con un usuario del tipo corredor, pero dejamos la tabla
    separada para respetar el modelo entidad-relación que nos diste.
    """

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="corredor",
    )
    nombre = models.CharField(max_length=255)
    email = models.EmailField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "corredor"

    def __str__(self) -> str:
        return self.nombre
