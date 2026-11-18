from django import forms

from .models import Torneo

class TorneoAdministracionForm(
    forms.ModelForm
):

    class Meta:
        model = Torneo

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

        widgets = {
            "videojuego": (
                forms.Select(
                    attrs={
                        "class": "form-select",
                    }
                )
            ),

            "nombre": (
                forms.TextInput(
                    attrs={
                        "class": "form-control",
                    }
                )
            ),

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

            "fecha_inicio": (
                forms.DateTimeInput(
                    format="%Y-%m-%dT%H:%M",
                    attrs={
                        "class": "form-control",
                        "type": "datetime-local",
                    },
                )
            ),

            "fecha_fin": (
                forms.DateTimeInput(
                    format="%Y-%m-%dT%H:%M",
                    attrs={
                        "class": "form-control",
                        "type": "datetime-local",
                    },
                )
            ),

            "modalidad": (
                forms.Select(
                    attrs={
                        "class": "form-select",
                    }
                )
            ),

            "max_participantes": (
                forms.NumberInput(
                    attrs={
                        "class": "form-control",
                        "min": 2,
                    }
                )
            ),

            "tipo_participacion": (
                forms.Select(
                    attrs={
                        "class": "form-select",
                    }
                )
            ),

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


    def __init__(
        self,
        *args,
        **kwargs,
    ):

        super().__init__(
            *args,
            **kwargs,
        )

        self.fields[
            "max_jugadores_equipo"
        ].required = False

        self.fields[
            "fecha_inicio"
        ].input_formats = [
            "%Y-%m-%dT%H:%M",
        ]

        self.fields[
            "fecha_fin"
        ].input_formats = [
            "%Y-%m-%dT%H:%M",
        ]


    def clean(self):

        cleaned_data = (
            super().clean()
        )

        fecha_inicio = (
            cleaned_data.get(
                "fecha_inicio"
            )
        )

        fecha_fin = (
            cleaned_data.get(
                "fecha_fin"
            )
        )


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

        tipo_participacion = (
            cleaned_data.get(
                "tipo_participacion"
            )
        )

        if (
            tipo_participacion
            == "individual"
        ):

            cleaned_data[
                "max_jugadores_equipo"
            ] = None

        return cleaned_data