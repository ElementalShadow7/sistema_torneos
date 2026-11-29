from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

# Importa los modelos utilizados por los formularios de jugadores
from .models import Jugador, Rol, Usuario


# Define el formulario utilizado para registrar nuevos jugadores
class RegistroJugadorForm(forms.ModelForm):

    # Campo para el nombre de usuario
    username = forms.CharField(
        label="Usuario",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "autocomplete": "username",
                "placeholder": "Nombre de usuario",
            }
        ),
    )

    # Campo para el correo electrónico del usuario
    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "autocomplete": "email",
                "placeholder": "correo@ejemplo.com",
            }
        ),
    )

    # Campo para ingresar la contraseña
    password1 = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "autocomplete": "new-password",
                "placeholder": "Contraseña",
            }
        ),
    )

    # Campo para confirmar la contraseña
    password2 = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "autocomplete": "new-password",
                "placeholder": "Repite la contraseña",
            }
        ),
    )

    # Configura el modelo y los campos propios del jugador
    class Meta:
        model = Jugador

        # Define los campos del perfil que se incluyen en el formulario
        fields = [
            "alias",
            "pais",
        ]

        # Personaliza las etiquetas mostradas al usuario
        labels = {
            "alias": "Alias / nickname",
            "pais": "País",
        }

        # Personaliza los controles HTML de los campos del jugador
        widgets = {
            "alias": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Tu nombre competitivo",
                }
            ),
            "pais": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "País",
                }
            ),
        }


    # Valida que el nombre de usuario no esté registrado
    def clean_username(self):

        # Elimina espacios adicionales del nombre de usuario
        username = self.cleaned_data[
            "username"
        ].strip()

        # Verifica duplicados sin distinguir mayúsculas y minúsculas
        if Usuario.objects.filter(
            username__iexact=username
        ).exists():

            raise forms.ValidationError(
                "Ya existe un usuario con ese nombre."
            )

        return username


    # Valida que el correo electrónico no esté registrado
    def clean_email(self):

        # Normaliza el correo antes de validarlo
        email = self.cleaned_data[
            "email"
        ].strip().lower()

        # Verifica duplicados sin distinguir mayúsculas y minúsculas
        if Usuario.objects.filter(
            email__iexact=email
        ).exists():

            raise forms.ValidationError(
                "Ya existe una cuenta con ese correo."
            )

        return email


    # Realiza las validaciones generales del formulario
    def clean(self):

        # Obtiene los datos validados previamente por Django
        cleaned_data = super().clean()

        # Obtiene ambas contraseñas ingresadas
        password1 = cleaned_data.get(
            "password1"
        )

        password2 = cleaned_data.get(
            "password2"
        )

        # Verifica que ambas contraseñas coincidan
        if (
            password1
            and password2
            and password1 != password2
        ):

            self.add_error(
                "password2",
                "Las contraseñas no coinciden.",
            )

            return cleaned_data

        # Aplica las reglas de seguridad de contraseñas configuradas en Django
        if password1:

            # Crea un usuario temporal para validar la contraseña
            usuario_temporal = Usuario(
                username=cleaned_data.get(
                    "username",
                    "",
                ),
                email=cleaned_data.get(
                    "email",
                    "",
                ),
            )

            try:

                validate_password(
                    password1,
                    user=usuario_temporal,
                )

            # Añade al formulario cualquier error de validación detectado
            except ValidationError as error:

                self.add_error(
                    "password1",
                    error,
                )

        return cleaned_data


    # Guarda de forma atómica el usuario y su perfil de jugador
    @transaction.atomic
    def save(self, commit=True):

        # Prepara el jugador sin guardarlo todavía
        jugador = super().save(
            commit=False
        )

        # Busca el rol de jugador existente
        rol_jugador = (
            Rol.objects
            .filter(
                nombre__iexact="Jugador"
            )
            .first()
        )

        # Crea el rol de jugador si todavía no existe
        if rol_jugador is None:

            rol_jugador = Rol.objects.create(
                nombre="Jugador",
                descripcion=(
                    "Usuario jugador del sistema."
                ),
            )

        # Crea la cuenta de usuario asociada al jugador
        usuario = Usuario.objects.create_user(
            username=self.cleaned_data[
                "username"
            ],
            email=self.cleaned_data[
                "email"
            ],
            password=self.cleaned_data[
                "password1"
            ],
            rol=rol_jugador,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

        # Relaciona el perfil con el usuario recién creado
        jugador.usuario = usuario

        # Inicialmente el jugador no pertenece a ningún equipo
        jugador.equipo = None

        # Guarda el perfil cuando el formulario permite confirmar los cambios
        if commit:
            jugador.save()

        return jugador


# Define el formulario utilizado para editar el perfil del jugador
class EditarPerfilJugadorForm(forms.ModelForm):

    # Campo adicional para modificar el correo del usuario relacionado
    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "autocomplete": "email",
            }
        ),
    )

    # Configura los campos propios del perfil del jugador
    class Meta:
        model = Jugador

        fields = [
            "alias",
            "pais",
        ]

        # Personaliza las etiquetas mostradas al usuario
        labels = {
            "alias": "Alias / nickname",
            "pais": "País",
        }

        # Personaliza los controles HTML del formulario
        widgets = {
            "alias": forms.TextInput(
                attrs={
                    "class": "form-control",
                }
            ),
            "pais": forms.TextInput(
                attrs={
                    "class": "form-control",
                }
            ),
        }


    # Inicializa el formulario con el usuario asociado al jugador
    def __init__(
        self,
        *args,
        usuario=None,
        **kwargs,
    ):

        # Inicializa el formulario base
        super().__init__(
            *args,
            **kwargs,
        )

        # Guarda la referencia al usuario relacionado
        self.usuario = usuario

        # Muestra el correo actual como valor inicial
        if usuario:

            self.fields[
                "email"
            ].initial = usuario.email


    # Valida que el nuevo correo no pertenezca a otro usuario
    def clean_email(self):

        # Normaliza el correo electrónico
        email = self.cleaned_data[
            "email"
        ].strip().lower()

        # Busca usuarios que ya utilicen el mismo correo
        usuarios = Usuario.objects.filter(
            email__iexact=email
        )

        # Excluye al usuario actual de la búsqueda de duplicados
        if self.usuario:

            usuarios = usuarios.exclude(
                pk=self.usuario.pk
            )

        # Rechaza el correo si pertenece a otra cuenta
        if usuarios.exists():

            raise forms.ValidationError(
                "Ya existe una cuenta con ese correo."
            )

        return email


    # Guarda de forma atómica los cambios del usuario y del jugador
    @transaction.atomic
    def save(self, commit=True):

        # Prepara los cambios del perfil sin guardarlos todavía
        jugador = super().save(
            commit=False
        )

        # Actualiza el correo de la cuenta asociada
        if self.usuario:

            self.usuario.email = (
                self.cleaned_data[
                    "email"
                ]
            )

            # Guarda el correo cuando se confirma la operación
            if commit:

                self.usuario.save(
                    update_fields=["email"]
                )

        # Guarda los cambios del perfil del jugador
        if commit:

            jugador.save()

        return jugador
