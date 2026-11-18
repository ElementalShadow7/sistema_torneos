from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import ValidationError
from .services import (
    generar_bracket_eliminacion_simple,
    generar_bracket_eliminacion_doble,
    generar_prediccion as generar_prediccion_sistema,
)

from .models import (
    Videojuego,
    Torneo,
    Inscripcion,
    Bracket,
    Partida,
    ParticipacionPartida,
    ParticipacionEquipoPartida,
    Resultado,
    Prediccion,
)
@admin.register(Videojuego)
class VideojuegoAdmin(admin.ModelAdmin):

    list_display = (
        "id_videojuego_pk",
        "nombre",
        "genero",
        "plataforma",
        "estado",
    )

    search_fields = (
        "nombre",
        "genero",
        "plataforma",
    )

    list_filter = (
        "estado",
        "plataforma",
    )


@admin.register(Torneo)
class TorneoAdmin(admin.ModelAdmin):

    list_display = (
        "id_torneo_pk",
        "nombre",
        "videojuego",
        "organizador",
        "tipo_participacion",
        "fecha_inicio",
        "estado",
    )

    search_fields = (
        "nombre",
        "videojuego__nombre",
        "organizador__username",
    )

    list_filter = (
        "tipo_participacion",
        "modalidad",
        "estado",
        "videojuego",
    )


@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):

    list_display = (
        "id_inscripcion_pk",
        "torneo",
        "jugador",
        "equipo",
        "fecha_inscripcion",
        "estado",
    )

    search_fields = (
        "torneo__nombre",
        "jugador__alias",
        "equipo__nombre",
    )

    list_filter = (
        "estado",
        "torneo",
    )


@admin.register(Bracket)
class BracketAdmin(admin.ModelAdmin):

    list_display = (
        "id_bracket_pk",
        "torneo",
        "tipo",
        "mejor_de",
        "fecha_generacion",
        "estado",
    )

    search_fields = (
        "torneo__nombre",
    )

    list_filter = (
        "tipo",
        "estado",
    )

    actions = (
        "generar_estructura_bracket",
    )

    @admin.action(
        description="Generar estructura del bracket"
    )
    def generar_estructura_bracket(
        self,
        request,
        queryset
    ):

        if queryset.count() != 1:

            self.message_user(
                request,
                (
                    "Debes seleccionar exactamente "
                    "un bracket."
                ),
                level=messages.ERROR,
            )

            return

        bracket = queryset.first()

        try:

            if bracket.tipo == "eliminacion_simple":

                cantidad_partidas = (
                    generar_bracket_eliminacion_simple(
                        bracket
                    )
                )

            elif bracket.tipo == "eliminacion_doble":

                cantidad_partidas = (
                    generar_bracket_eliminacion_doble(
                        bracket
                    )
                )

            else:

                raise ValidationError(
                    "Tipo de bracket no reconocido."
                )

        except ValidationError as error:

            self.message_user(
                request,
                " ".join(error.messages),
                level=messages.ERROR,
            )

            return

        self.message_user(
            request,
            (
                "Bracket generado correctamente. "
                f"Se crearon {cantidad_partidas} "
                "registros de partida."
            ),
            level=messages.SUCCESS,
        )


@admin.register(Partida)
class PartidaAdmin(admin.ModelAdmin):

    list_display = (
        "id_partida_pk",
        "bracket",
        "numero",
        "ronda",
        "fase_bracket",
        "orden_fase",
        "seccion_bracket",
        "fecha_hora",
        "estado",
    )

    fields = (
        "bracket",
        "numero",
        "ronda",
        "fase_bracket",
        "orden_fase",
        "seccion_bracket",
        "fecha_hora",
        "estado",
    )

    search_fields = (
        "bracket__torneo__nombre",
    )

    list_filter = (
        "estado",
        "ronda",
        "bracket",
    )

    ordering = (
        "bracket",
        "numero",
        "ronda",
    )

    actions = (
        "generar_prediccion",
    )

    @admin.action(
    description="Generar predicción"
)
    def generar_prediccion(
        self,
        request,
        queryset
    ):

        if queryset.count() != 1:

            self.message_user(
                request,
                (
                    "Debes seleccionar exactamente "
                    "una partida."
                ),
                level=messages.ERROR,
            )

            return

        partida = queryset.first()

        try:

            prediccion = (
                generar_prediccion_sistema(
                    partida
                )
            )

        except ValidationError as error:

            self.message_user(
                request,
                " ".join(error.messages),
                level=messages.ERROR,
            )

            return

        self.message_user(
            request,
            (
                "Predicción generada correctamente: "
                f"{prediccion.probabilidad_participante1}% "
                "vs "
                f"{prediccion.probabilidad_participante2}%."
            ),
            level=messages.SUCCESS,
        )


@admin.register(ParticipacionPartida)
class ParticipacionPartidaAdmin(admin.ModelAdmin):

    list_display = (
        "id_participacion_pk",
        "partida",
        "jugador",
        "posicion",
        "estado",
    )

    list_filter = (
        "estado",
        "posicion",
        "partida",
    )

    search_fields = (
        "jugador__alias",
        "partida__bracket__torneo__nombre",
    )

    ordering = (
        "partida",
        "posicion",
    )


@admin.register(ParticipacionEquipoPartida)
class ParticipacionEquipoPartidaAdmin(admin.ModelAdmin):

    list_display = (
        "id_participacion_equipo_pk",
        "partida",
        "equipo",
        "posicion",
        "estado",
    )

    list_filter = (
        "estado",
        "posicion",
        "partida",
    )

    search_fields = (
        "equipo__nombre",
        "partida__bracket__torneo__nombre",
    )

    ordering = (
        "partida",
        "posicion",
    )


@admin.register(Resultado)
class ResultadoAdmin(admin.ModelAdmin):

    list_display = (
        "id_resultado_pk",
        "partida",
        "marcador_participante1",
        "marcador_participante2",
        "fecha_registro",
    )

    search_fields = (
        "partida__bracket__torneo__nombre",
    )

    list_filter = (
        "partida__bracket__torneo",
    )


@admin.register(Prediccion)
class PrediccionAdmin(admin.ModelAdmin):

    list_display = (
        "id_prediccion_pk",
        "partida",
        "probabilidad_participante1",
        "probabilidad_participante2",
        "modelo_utilizado",
        "fecha_prediccion",
    )

    search_fields = (
        "partida__bracket__torneo__nombre",
        "modelo_utilizado",
    )

    list_filter = (
        "modelo_utilizado",
        "partida__bracket__torneo",
    )

    readonly_fields = (
        "fecha_prediccion",
    )

    def has_add_permission(
        self,
        request
    ):
        return False

    def has_change_permission(
        self,
        request,
        obj=None
    ):
        return False