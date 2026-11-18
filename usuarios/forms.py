from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Jugador, Rol, Usuario


class RegistroJugadorForm(forms.ModelForm):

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

    class Meta:
        model = Jugador

        fields = [
            "alias",
            "pais",
        ]

        labels = {
            "alias": "Alias / nickname",
            "pais": "País",
        }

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


    def clean_username(self):

        username = self.cleaned_data[
            "username"
        ].strip()

        if Usuario.objects.filter(
            username__iexact=username
        ).exists():

            raise forms.ValidationError(
                "Ya existe un usuario con ese nombre."
            )

        return username


    def clean_email(self):

        email = self.cleaned_data[
            "email"
        ].strip().lower()

        if Usuario.objects.filter(
            email__iexact=email
        ).exists():

            raise forms.ValidationError(
                "Ya existe una cuenta con ese correo."
            )

        return email


    def clean(self):

        cleaned_data = super().clean()

        password1 = cleaned_data.get(
            "password1"
        )

        password2 = cleaned_data.get(
            "password2"
        )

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

        if password1:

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

            except ValidationError as error:

                self.add_error(
                    "password1",
                    error,
                )

        return cleaned_data


    @transaction.atomic
    def save(self, commit=True):

        jugador = super().save(
            commit=False
        )

        rol_jugador = (
            Rol.objects
            .filter(
                nombre__iexact="Jugador"
            )
            .first()
        )

        if rol_jugador is None:

            rol_jugador = Rol.objects.create(
                nombre="Jugador",
                descripcion=(
                    "Usuario jugador del sistema."
                ),
            )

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

        jugador.usuario = usuario
        jugador.equipo = None

        if commit:
            jugador.save()

        return jugador

class EditarPerfilJugadorForm(forms.ModelForm):

    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "autocomplete": "email",
            }
        ),
    )

    class Meta:
        model = Jugador

        fields = [
            "alias",
            "pais",
        ]

        labels = {
            "alias": "Alias / nickname",
            "pais": "País",
        }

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


    def __init__(
        self,
        *args,
        usuario=None,
        **kwargs,
    ):

        super().__init__(
            *args,
            **kwargs,
        )

        self.usuario = usuario

        if usuario:

            self.fields[
                "email"
            ].initial = usuario.email


    def clean_email(self):

        email = self.cleaned_data[
            "email"
        ].strip().lower()

        usuarios = Usuario.objects.filter(
            email__iexact=email
        )

        if self.usuario:

            usuarios = usuarios.exclude(
                pk=self.usuario.pk
            )

        if usuarios.exists():

            raise forms.ValidationError(
                "Ya existe una cuenta con ese correo."
            )

        return email


    @transaction.atomic
    def save(self, commit=True):

        jugador = super().save(
            commit=False
        )

        if self.usuario:

            self.usuario.email = (
                self.cleaned_data[
                    "email"
                ]
            )

            if commit:

                self.usuario.save(
                    update_fields=["email"]
                )

        if commit:

            jugador.save()

        return jugador