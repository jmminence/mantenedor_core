from django import forms

from .models import Usuario, Corredor


class UsuarioCorredorForm(forms.Form):
    """
    Formulario simple para crear un nuevo usuario y, opcionalmente,
    su registro de corredor asociado.
    """

    username = forms.CharField(
        label="Usuario",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Nombre de usuario"}),
    )
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "correo@ejemplo.com"}),
    )
    first_name = forms.CharField(
        label="Nombre",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Nombre"}),
    )
    last_name = forms.CharField(
        label="Apellido",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Apellido"}),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Contraseña segura"}
        ),
    )
    rol = forms.ChoiceField(
        label="Rol",
        choices=Usuario.ROLES_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    crear_como_corredor = forms.BooleanField(
        label="Crear registro de corredor asociado",
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"]
        if Usuario.objects.filter(username=username).exists():
            raise forms.ValidationError("Ya existe un usuario con ese nombre.")
        return username

    def save(self) -> Usuario:
        data = self.cleaned_data
        usuario = Usuario.objects.create_user(
            username=data["username"],
            email=data["email"],
            password=data["password"],
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            rol=data["rol"],
        )

        if data.get("crear_como_corredor") and data["rol"] == Usuario.ROL_CORREDOR:
            Corredor.objects.create(
                usuario=usuario,
                nombre=f"{usuario.first_name} {usuario.last_name}".strip() or usuario.username,
                email=usuario.email,
            )

        return usuario


