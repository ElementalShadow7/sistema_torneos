from django import forms

# Importa el modelo utilizado por el formulario de administración
from .models import Torneo


# Define el formulario utilizado para crear y editar torneos
class TorneoAdministracionForm(
    forms.ModelForm
):

    # Configura el modelo, campos y componentes visuales del formulario
    class Meta:
        model = Torneo

        # Define los campos que estarán disponibles en el formulario
        fields = [
            "videojuego",
            "nombre",
            "descripcion",
            "premio",
            "fecha_inicio",
            "fecha_fin",
            "modalidad",
            "max_participantes",
            "tipo_participacion",
            "max_jugadores_equipo",
        ]

        # Personaliza los controles HTML utilizados para cada campo
        widgets = {

            # Selector del videojuego asociado al torneo
            "videojuego": (
                forms.Select(
                    attrs={
                        "class": "form-select",
                    }
                )
            ),

            # Campo de texto para el nombre del torneo
            "nombre": (
                forms.TextInput(
                    attrs={
                        "class": "form-control",
                    }
                )
            ),

            # Área de texto para la descripción del torneo
            "descripcion": (
                forms.Textarea(
                    attrs={
                        "class": "form-control",
                        "rows": 4,
                        "placeholder": (
                            "Describe el torneo, reglas generales "
                            "o información importante."
                        ),
                    }
                )
            ),

            # Campo de texto para indicar el premio
            "premio": (
                forms.TextInput(
                    attrs={
                        "class": "form-control",
                        "placeholder": (
                            "Ej. $500, trofeo, medalla, "
                            "gift card, etc."
                        ),
                    }
                )
            ),

            # Selector de fecha y hora de inicio
            "fecha_inicio": (
                forms.DateTimeInput(
                    format="%Y-%m-%dT%H:%M",
                    attrs={
                        "class": "form-control",
                        "type": "datetime-local",
                    },
                )
            ),

            # Selector de fecha y hora de finalización
            "fecha_fin": (
                forms.DateTimeInput(
                    format="%Y-%m-%dT%H:%M",
                    attrs={
                        "class": "form-control",
                        "type": "datetime-local",
                    },
                )
            ),

            # Selector de modalidad presencial u online
            "modalidad": (
                forms.Select(
                    attrs={
                        "class": "form-select",
                    }
                )
            ),

            # Campo numérico para limitar la cantidad de participantes
            "max_participantes": (
                forms.NumberInput(
                    attrs={
                        "class": "form-control",
                        "min": 2,
                    }
                )
            ),

            # Selector del tipo de participación
            "tipo_participacion": (
                forms.Select(
                    attrs={
                        "class": "form-select",
                    }
                )
            ),

            # Campo numérico para definir el máximo de jugadores por equipo
            "max_jugadores_equipo": (
                forms.NumberInput(
                    attrs={
                        "class": "form-control",
                        "min": 1,
                        "placeholder": (
                            "Ej. 5 jugadores por equipo"
                        ),
                    }
                )
            ),
        }


    # Ajusta la configuración de los campos al inicializar el formulario
    def __init__(
        self,
        *args,
        **kwargs,
    ):

        # Inicializa el formulario base de Django
        super().__init__(
            *args,
            **kwargs,
        )

        # Permite dejar vacío el máximo de jugadores en torneos individuales
        self.fields[
            "max_jugadores_equipo"
        ].required = False

        # Define el formato esperado para la fecha de inicio
        self.fields[
            "fecha_inicio"
        ].input_formats = [
            "%Y-%m-%dT%H:%M",
        ]

        # Define el formato esperado para la fecha de finalización
        self.fields[
            "fecha_fin"
        ].input_formats = [
            "%Y-%m-%dT%H:%M",
        ]


    # Valida los datos ingresados antes de guardar el torneo
    def clean(self):

        # Obtiene los datos previamente validados por Django
        cleaned_data = (
            super().clean()
        )

        # Obtiene la fecha de inicio
        fecha_inicio = (
            cleaned_data.get(
                "fecha_inicio"
            )
        )

        # Obtiene la fecha de finalización
        fecha_fin = (
            cleaned_data.get(
                "fecha_fin"
            )
        )

        # Verifica que la fecha final sea posterior a la fecha inicial
        if (
            fecha_inicio
            and fecha_fin
            and fecha_fin
            <= fecha_inicio
        ):

            self.add_error(
                "fecha_fin",
                (
                    "La fecha de finalización "
                    "debe ser posterior a la "
                    "fecha de inicio."
                ),
            )

        # Obtiene el tipo de participación seleccionado
        tipo_participacion = (
            cleaned_data.get(
                "tipo_participacion"
            )
        )

        # Elimina el máximo de jugadores por equipo en torneos individuales
        if (
            tipo_participacion
            == "individual"
        ):

            cleaned_data[
                "max_jugadores_equipo"
            ] = None

        # Devuelve los datos validados
        return cleaned_data
