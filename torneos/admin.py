from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import ValidationError
# Importa los servicios utilizados desde el panel administrativo
from .services import (
    generar_bracket_eliminacion_simple,
    generar_bracket_eliminacion_doble,
    generar_prediccion as generar_prediccion_sistema,
)

# Importa los modelos disponibles en el panel administrativo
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
# Configura la administración de videojuegos
@admin.register(Videojuego)
class VideojuegoAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_videojuego_pk",
        "nombre",
        "genero",
        "plataforma",
        "estado",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "nombre",
        "genero",
        "plataforma",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "estado",
        "plataforma",
    )


# Configura la administración de torneos
@admin.register(Torneo)
class TorneoAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_torneo_pk",
        "nombre",
        "videojuego",
        "organizador",
        "tipo_participacion",
        "fecha_inicio",
        "estado",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "nombre",
        "videojuego__nombre",
        "organizador__username",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "tipo_participacion",
        "modalidad",
        "estado",
        "videojuego",
    )


# Configura la administración de inscripciones
@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_inscripcion_pk",
        "torneo",
        "jugador",
        "equipo",
        "fecha_inscripcion",
        "estado",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "torneo__nombre",
        "jugador__alias",
        "equipo__nombre",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "estado",
        "torneo",
    )


# Configura la administración de brackets
@admin.register(Bracket)
class BracketAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_bracket_pk",
        "torneo",
        "tipo",
        "mejor_de",
        "fecha_generacion",
        "estado",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "torneo__nombre",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "tipo",
        "estado",
    )

    # Registra la acción para generar la estructura del bracket
    actions = (
        "generar_estructura_bracket",
    )

    @admin.action(
        description="Generar estructura del bracket"
    )
    # Genera el bracket seleccionado desde el panel administrativo
    def generar_estructura_bracket(
        self,
        request,
        queryset
    ):

        # Requiere seleccionar exactamente un registro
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

        # Obtiene el bracket seleccionado
        bracket = queryset.first()

        try:

            # Genera eliminación simple cuando corresponde
            if bracket.tipo == "eliminacion_simple":

                cantidad_partidas = (
                    generar_bracket_eliminacion_simple(
                        bracket
                    )
                )

            # Genera eliminación doble cuando corresponde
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

        # Muestra los errores de validación al administrador
        except ValidationError as error:

            self.message_user(
                request,
                " ".join(error.messages),
                level=messages.ERROR,
            )

            return

        # Confirma la generación correcta del bracket
        self.message_user(
            request,
            (
                "Bracket generado correctamente. "
                f"Se crearon {cantidad_partidas} "
                "registros de partida."
            ),
            level=messages.SUCCESS,
        )


# Configura la administración de partidas
@admin.register(Partida)
class PartidaAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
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

    # Define los campos mostrados en el formulario administrativo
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

    # Define los campos disponibles para búsquedas
    search_fields = (
        "bracket__torneo__nombre",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "estado",
        "ronda",
        "bracket",
    )

    # Define el orden de los registros en el listado
    ordering = (
        "bracket",
        "numero",
        "ronda",
    )

    # Registra la acción para generar predicciones
    actions = (
        "generar_prediccion",
    )

    @admin.action(
    description="Generar predicción"
)
    # Genera una predicción para la partida seleccionada
    def generar_prediccion(
        self,
        request,
        queryset
    ):

        # Requiere seleccionar exactamente una partida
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

        # Obtiene la partida seleccionada
        partida = queryset.first()

        try:

            # Solicita la predicción al servicio del sistema
            prediccion = (
                generar_prediccion_sistema(
                    partida
                )
            )

        # Muestra los errores de validación al administrador
        except ValidationError as error:

            self.message_user(
                request,
                " ".join(error.messages),
                level=messages.ERROR,
            )

            return

        # Confirma la generación y muestra las probabilidades calculadas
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


# Configura la administración de participaciones individuales
@admin.register(ParticipacionPartida)
class ParticipacionPartidaAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_participacion_pk",
        "partida",
        "jugador",
        "posicion",
        "estado",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "estado",
        "posicion",
        "partida",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "jugador__alias",
        "partida__bracket__torneo__nombre",
    )

    # Define el orden de los registros en el listado
    ordering = (
        "partida",
        "posicion",
    )


# Configura la administración de participaciones por equipos
@admin.register(ParticipacionEquipoPartida)
class ParticipacionEquipoPartidaAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_participacion_equipo_pk",
        "partida",
        "equipo",
        "posicion",
        "estado",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "estado",
        "posicion",
        "partida",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "equipo__nombre",
        "partida__bracket__torneo__nombre",
    )

    # Define el orden de los registros en el listado
    ordering = (
        "partida",
        "posicion",
    )


# Configura la administración de resultados
@admin.register(Resultado)
class ResultadoAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_resultado_pk",
        "partida",
        "marcador_participante1",
        "marcador_participante2",
        "fecha_registro",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "partida__bracket__torneo__nombre",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "partida__bracket__torneo",
    )


# Configura la administración de predicciones
@admin.register(Prediccion)
class PrediccionAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_prediccion_pk",
        "partida",
        "probabilidad_participante1",
        "probabilidad_participante2",
        "modelo_utilizado",
        "fecha_prediccion",
    )

    # Define los campos disponibles para búsquedas
    search_fields = (
        "partida__bracket__torneo__nombre",
        "modelo_utilizado",
    )

    # Define los filtros disponibles en el panel
    list_filter = (
        "modelo_utilizado",
        "partida__bracket__torneo",
    )

    # Mantiene la fecha de predicción como campo de solo lectura
    readonly_fields = (
        "fecha_prediccion",
    )

    # Evita crear predicciones manualmente desde el panel
    def has_add_permission(
        self,
        request
    ):
        return False

    # Evita modificar predicciones existentes desde el panel
    def has_change_permission(
        self,
        request,
        obj=None
    ):
        return False
