from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from decimal import Decimal

# Importa los modelos de jugadores y equipos
from usuarios.models import Jugador, Equipo


# Define los videojuegos disponibles para los torneos
class Videojuego(models.Model):

    # Define los posibles estados de un videojuego
    ESTADOS = [
        ("activo", "Activo"),
        ("inactivo", "Inactivo"),
    ]

    # Identificador principal del videojuego
    id_videojuego_pk = models.BigAutoField(
        primary_key=True
    )

    # Nombre del videojuego
    nombre = models.CharField(
        max_length=100
    )

    # Género del videojuego
    genero = models.CharField(
        max_length=80
    )

    # Plataforma donde se utiliza
    plataforma = models.CharField(
        max_length=80
    )

    # Descripción opcional del videojuego
    descripcion = models.TextField(
        blank=True
    )

    # Estado actual del videojuego
    estado = models.CharField(
        max_length=10,
        choices=ESTADOS,
        default="activo"
    )

    class Meta:
        verbose_name = "Videojuego"
        verbose_name_plural = "Videojuegos"

    # Devuelve el nombre del videojuego
    def __str__(self):
        return self.nombre


# Define la información principal de un torneo
class Torneo(models.Model):

    # Define las modalidades disponibles
    MODALIDADES = [
        ("presencial", "Presencial"),
        ("online", "Online"),
    ]

    # Define los tipos de participación
    TIPOS_PARTICIPACION = [
        ("individual", "Individual"),
        ("equipos", "Equipos"),
    ]

    # Define los posibles estados del torneo
    ESTADOS = [
        ("borrador", "Borrador"),
        ("inscripciones_abiertas", "Inscripciones abiertas"),
        ("en_curso", "En curso"),
        ("finalizado", "Finalizado"),
        ("cancelado", "Cancelado"),
    ]

    # Identificador principal del torneo
    id_torneo_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona el torneo con un videojuego
    videojuego = models.ForeignKey(
        Videojuego,
        on_delete=models.PROTECT,
        related_name="torneos",
        db_column="id_videojuego_fk"
    )

    # Relaciona el torneo con el usuario organizador
    organizador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="torneos_organizados",
        db_column="id_usuario_fk"
    )

    # Nombre del torneo
    nombre = models.CharField(
        max_length=150
    )

    # Descripción del torneo
    descripcion = models.TextField(
        blank=True
    )

    # Fecha de inicio del torneo
    fecha_inicio = models.DateTimeField()

    # Fecha de finalización del torneo
    fecha_fin = models.DateTimeField()

    # Modalidad presencial u online
    modalidad = models.CharField(
        max_length=30,
        choices=MODALIDADES,
    )

    # Cantidad máxima de participantes
    max_participantes = models.PositiveIntegerField(
        validators=[MinValueValidator(2)]
    )

    # Premio ofrecido en el torneo
    premio = models.CharField(
        max_length=200,
        blank=True
    )

    # Estado actual del torneo
    estado = models.CharField(
        max_length=25,
        choices=ESTADOS,
        default="borrador"
    )

    # Define si el torneo es individual o por equipos
    tipo_participacion = models.CharField(
        max_length=15,
        choices=TIPOS_PARTICIPACION
    )

    # Define el máximo de jugadores permitido por equipo
    max_jugadores_equipo = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    class Meta:
        verbose_name = "Torneo"
        verbose_name_plural = "Torneos"

    # Valida la configuración del torneo
    def clean(self):
        super().clean()

        errores = {}

        # Verifica que la fecha final sea posterior a la inicial
        if (
            self.fecha_inicio
            and self.fecha_fin
            and self.fecha_fin <= self.fecha_inicio
        ):
            errores["fecha_fin"] = (
                "La fecha de finalización debe ser "
                "posterior a la fecha de inicio."
            )

        # Verifica el máximo de jugadores en torneos por equipos
        if self.tipo_participacion == "equipos":
            if self.max_jugadores_equipo is None:
                errores["max_jugadores_equipo"] = (
                    "Debes indicar el máximo de jugadores "
                    "por equipo."
                )

        # Evita utilizar máximo de jugadores en torneos individuales
        if self.tipo_participacion == "individual":
            if self.max_jugadores_equipo is not None:
                errores["max_jugadores_equipo"] = (
                    "Este campo debe quedar vacío "
                    "en torneos individuales."
                )

        # Muestra los errores encontrados
        if errores:
            raise ValidationError(errores)

    # Devuelve el nombre del torneo
    def __str__(self):
        return self.nombre


# Define las inscripciones realizadas a los torneos
class Inscripcion(models.Model):

    # Define los posibles estados de una inscripción
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("aprobada", "Aprobada"),
        ("cancelada", "Cancelada"),
    ]

    # Identificador principal de la inscripción
    id_inscripcion_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona la inscripción con un torneo
    torneo = models.ForeignKey(
        Torneo,
        on_delete=models.PROTECT,
        related_name="inscripciones",
        db_column="id_torneo_fk"
    )

    # Jugador inscrito cuando el torneo es individual
    jugador = models.ForeignKey(
        Jugador,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="inscripciones",
        db_column="id_jugador_fk"
    )

    # Equipo inscrito cuando el torneo es por equipos
    equipo = models.ForeignKey(
        Equipo,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="inscripciones",
        db_column="id_equipo_fk"
    )

    # Fecha en que se realizó la inscripción
    fecha_inscripcion = models.DateTimeField(
        auto_now_add=True
    )

    # Estado actual de la inscripción
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Inscripción"
        verbose_name_plural = "Inscripciones"

        # Define restricciones para evitar inscripciones inválidas
        constraints = [

            # Permite inscribir un jugador o un equipo, pero no ambos
            models.CheckConstraint(
                condition=(
                    Q(jugador__isnull=False, equipo__isnull=True)
                    |
                    Q(jugador__isnull=True, equipo__isnull=False)
                ),
                name="inscripcion_jugador_o_equipo"
            ),

            # Evita inscripciones duplicadas de jugadores
            models.UniqueConstraint(
                fields=["torneo", "jugador"],
                name="inscripcion_unica_torneo_jugador"
            ),

            # Evita inscripciones duplicadas de equipos
            models.UniqueConstraint(
                fields=["torneo", "equipo"],
                name="inscripcion_unica_torneo_equipo"
            ),
        ]

    # Valida la información de la inscripción
    def clean(self):
        super().clean()

        errores = {}

        # Evita seleccionar un jugador y un equipo al mismo tiempo
        if self.jugador_id is not None and self.equipo_id is not None:
            errores["jugador"] = (
                "Una inscripción no puede contener "
                "un jugador y un equipo al mismo tiempo."
            )

            errores["equipo"] = (
                "Una inscripción no puede contener "
                "un jugador y un equipo al mismo tiempo."
            )

        # Verifica que exista un participante seleccionado
        elif self.jugador_id is None and self.equipo_id is None:
            errores["jugador"] = (
                "Debes seleccionar un jugador o un equipo."
            )

            errores["equipo"] = (
                "Debes seleccionar un jugador o un equipo."
            )

        # Valida la inscripción según el tipo de torneo
        if self.torneo_id is not None:

            # Verifica jugador en torneo individual
            if (
                self.torneo.tipo_participacion == "individual"
                and self.jugador_id is None
            ):
                errores["jugador"] = (
                    "Este torneo requiere la inscripción "
                    "de un jugador."
                )

            # Evita equipos en torneos individuales
            if (
                self.torneo.tipo_participacion == "individual"
                and self.equipo_id is not None
            ):
                errores["equipo"] = (
                    "No puedes inscribir un equipo "
                    "en un torneo individual."
                )

            # Verifica equipo en torneo por equipos
            if (
                self.torneo.tipo_participacion == "equipos"
                and self.equipo_id is None
            ):
                errores["equipo"] = (
                    "Este torneo requiere la inscripción "
                    "de un equipo."
                )

            # Evita jugadores individuales en torneos por equipos
            if (
                self.torneo.tipo_participacion == "equipos"
                and self.jugador_id is not None
            ):
                errores["jugador"] = (
                    "No puedes inscribir un jugador "
                    "individualmente en un torneo por equipos."
                )

            # Verifica que el equipo tenga jugadores
            if (
                self.torneo.tipo_participacion == "equipos"
                and self.equipo_id
            ):
                if not self.equipo.jugadores.exists():
                    errores["equipo"] = (
                        "El equipo debe tener al menos un jugador "
                        "antes de inscribirse en el torneo."
                    )

        # Muestra los errores encontrados
        if errores:
            raise ValidationError(errores)

    # Devuelve una descripción de la inscripción
    def __str__(self):

        if self.jugador:
            participante = self.jugador.alias
        else:
            participante = self.equipo.nombre

        return f"{participante} - {self.torneo.nombre}"


# Define la estructura general de un bracket
class Bracket(models.Model):

    # Define los tipos de eliminación disponibles
    TIPOS = [
        ("eliminacion_simple", "Eliminación simple"),
        ("eliminacion_doble", "Eliminación doble"),
    ]

    # Define los posibles estados del bracket
    ESTADOS = [
        ("generado", "Generado"),
        ("en_curso", "En curso"),
        ("finalizado", "Finalizado"),
    ]

    # Define los formatos de series disponibles
    MEJORES_DE = [
        (1, "Mejor de 1"),
        (3, "Mejor de 3"),
        (5, "Mejor de 5"),
    ]

    # Identificador principal del bracket
    id_bracket_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona un bracket con un único torneo
    torneo = models.OneToOneField(
        Torneo,
        on_delete=models.PROTECT,
        related_name="bracket",
        db_column="id_torneo_fk"
    )

    # Tipo de eliminación utilizada
    tipo = models.CharField(
        max_length=25,
        choices=TIPOS,
        default="eliminacion_simple"
    )

    # Fecha de generación del bracket
    fecha_generacion = models.DateTimeField(
        auto_now_add=True
    )

    # Estado actual del bracket
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="generado"
    )

    class Meta:
        verbose_name = "Bracket"
        verbose_name_plural = "Brackets"

    # Valida que existan participantes suficientes
    def clean(self):
        super().clean()

        if self.torneo_id:

            participantes_aprobados = (
                self.torneo.inscripciones
                .filter(estado="aprobada")
                .count()
            )

            if participantes_aprobados < 2:
                raise ValidationError(
                    {
                        "torneo": (
                            "El torneo debe tener al menos "
                            "dos inscripciones aprobadas "
                            "para generar un bracket."
                        )
                    }
                )

    # Devuelve la descripción del bracket
    def __str__(self):
        return f"{self.torneo.nombre} - {self.get_tipo_display()}"

    # Define el formato de las series
    mejor_de = models.PositiveSmallIntegerField(
        choices=MEJORES_DE,
        default=3
    )


# Define las partidas que componen un bracket
class Partida(models.Model):

    # Define los posibles estados de una partida
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("programada", "Programada"),
        ("en_curso", "En curso"),
        ("finalizada", "Finalizada"),
        ("cancelada", "Cancelada"),
    ]

    # Define las secciones disponibles del bracket
    SECCIONES_BRACKET = [
        ("principal", "Principal"),
        ("winners", "Winners Bracket"),
        ("losers", "Losers Bracket"),
        ("grand_final", "Grand Final"),
    ]

    # Identificador principal de la partida
    id_partida_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona la partida con un bracket
    bracket = models.ForeignKey(
        Bracket,
        on_delete=models.PROTECT,
        related_name="partidas",
        db_column="id_bracket_fk"
    )

    # Ronda dentro de una serie
    ronda = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    # Número de la serie
    numero = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    # Fase del bracket
    fase_bracket = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    # Orden de la partida dentro de la fase
    orden_fase = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    # Sección a la que pertenece la partida
    seccion_bracket = models.CharField(
        max_length=20,
        choices=SECCIONES_BRACKET,
        default="principal"
    )

    # Fecha y hora programada
    fecha_hora = models.DateTimeField(
        null=True,
        blank=True
    )

    # Estado actual de la partida
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Partida"
        verbose_name_plural = "Partidas"

        # Ordena las partidas dentro del bracket
        ordering = (
            "bracket",
            "numero",
            "ronda",
        )

        # Evita duplicar una misma ronda dentro de una serie
        constraints = [
            models.UniqueConstraint(
                fields=["bracket", "ronda", "numero"],
                name="partida_unica_bracket_ronda_numero"
            )
        ]

    # Valida la configuración de una partida
    def clean(self):
        super().clean()

        errores = {}

        # Requiere fecha para partidas programadas o en curso
        if self.estado in ["programada", "en_curso"]:

            if self.fecha_hora is None:
                errores["fecha_hora"] = (
                    "Debes indicar la fecha y hora "
                    "para una partida programada o en curso."
                )

        # Verifica que la fecha esté dentro del periodo del torneo
        if self.fecha_hora and self.bracket_id:

            torneo = self.bracket.torneo

            if self.fecha_hora < torneo.fecha_inicio:
                errores["fecha_hora"] = (
                    "La partida no puede programarse "
                    "antes del inicio del torneo."
                )

            if self.fecha_hora > torneo.fecha_fin:
                errores["fecha_hora"] = (
                    "La partida no puede programarse "
                    "después de la finalización del torneo."
                )

        # Verifica el número máximo de rondas de la serie
        if self.bracket_id:

            if self.ronda > self.bracket.mejor_de:
                errores["ronda"] = (
                    f"Este bracket es al mejor de "
                    f"{self.bracket.mejor_de}. "
                    f"La ronda máxima permitida es "
                    f"{self.bracket.mejor_de}."
                )

        # Verifica que fase y orden estén definidos conjuntamente
        if (
            self.fase_bracket is None
            and self.orden_fase is not None
        ):
            errores["fase_bracket"] = (
                "Debes indicar la fase del bracket."
            )

        if (
            self.fase_bracket is not None
            and self.orden_fase is None
        ):
            errores["orden_fase"] = (
                "Debes indicar el orden de la partida "
                "dentro de la fase."
            )

        # Verifica que todas las rondas de una serie mantengan su estructura
        if (
            self.bracket_id
            and self.numero
            and self.fase_bracket
            and self.orden_fase
        ):

            otra_ronda = (
                Partida.objects
                .filter(
                    bracket_id=self.bracket_id,
                    numero=self.numero,
                )
                .exclude(
                    pk=self.pk
                )
                .first()
            )

            if otra_ronda:

                # Verifica que todas las rondas pertenezcan a la misma fase
                if (
                    otra_ronda.fase_bracket
                    != self.fase_bracket
                ):
                    errores["fase_bracket"] = (
                        "Todas las rondas de una misma partida "
                        "deben pertenecer a la misma fase."
                    )

                # Verifica que mantengan el mismo orden
                if (
                    otra_ronda.orden_fase
                    != self.orden_fase
                ):
                    errores["orden_fase"] = (
                        "Todas las rondas de una misma partida "
                        "deben tener el mismo orden dentro "
                        "de la fase."
                    )

                # Verifica que pertenezcan a la misma sección
                if (
                    otra_ronda.seccion_bracket
                    != self.seccion_bracket
                ):
                    errores["seccion_bracket"] = (
                        "Todas las rondas de una misma partida "
                        "deben pertenecer a la misma sección "
                        "del bracket."
                    )

        # Valida la sección utilizada en eliminación simple
        if self.bracket_id:

            if (
                self.bracket.tipo == "eliminacion_simple"
                and self.seccion_bracket != "principal"
            ):
                errores["seccion_bracket"] = (
                    "Un bracket de eliminación simple "
                    "debe utilizar la sección Principal."
                )

            # Valida la sección utilizada en eliminación doble
            if (
                self.bracket.tipo == "eliminacion_doble"
                and self.seccion_bracket == "principal"
            ):
                errores["seccion_bracket"] = (
                    "Un bracket de eliminación doble debe "
                    "utilizar Winners Bracket, Losers Bracket "
                    "o Grand Final."
                )

        # Muestra los errores encontrados
        if errores:
            raise ValidationError(errores)

    # Devuelve una descripción de la partida
    def __str__(self):
        return (
            f"{self.bracket.torneo.nombre} - "
            f"Partida {self.numero}, Ronda {self.ronda}"
        )


# Define la participación de jugadores en las partidas
class ParticipacionPartida(models.Model):

    # Define las posiciones disponibles dentro de una partida
    POSICIONES = [
        (1, "Participante 1"),
        (2, "Participante 2"),
    ]

    # Define los posibles estados de la participación
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("clasificado", "Clasificado"),
        ("eliminado", "Eliminado"),
        ("campeon", "Campeón"),
    ]

    # Identificador principal de la participación
    id_participacion_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona la participación con una partida
    partida = models.ForeignKey(
        Partida,
        on_delete=models.PROTECT,
        related_name="participaciones_jugadores",
        db_column="id_partida_fk"
    )

    # Relaciona la participación con un jugador
    jugador = models.ForeignKey(
        Jugador,
        on_delete=models.PROTECT,
        related_name="participaciones_partidas",
        db_column="id_jugador_fk"
    )

    # Posición ocupada por el jugador en la partida
    posicion = models.PositiveSmallIntegerField(
        choices=POSICIONES
    )

    # Estado actual del jugador dentro de la partida
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Participación de jugador"
        verbose_name_plural = "Participaciones de jugadores"

        # Define restricciones para evitar participaciones inválidas
        constraints = [
            # Evita que un jugador se repita en la misma partida
            models.UniqueConstraint(
                fields=["partida", "jugador"],
                name="jugador_unico_por_partida"
            ),

            # Evita duplicar una posición dentro de la misma partida
            models.UniqueConstraint(
                fields=["partida", "posicion"],
                name="posicion_jugador_unica_por_partida"
            ),

            # Limita las posiciones a participante 1 o 2
            models.CheckConstraint(
                condition=Q(posicion__in=[1, 2]),
                name="posicion_jugador_valida"
            ),
        ]

    # Valida la participación de un jugador
    def clean(self):
        super().clean()

        errores = {}

        # Obtiene el torneo relacionado con la partida
        if self.partida_id:
            torneo = self.partida.bracket.torneo

            # Verifica que la partida pertenezca a un torneo individual
            if torneo.tipo_participacion != "individual":
                errores["partida"] = (
                    "Esta tabla solo puede utilizarse "
                    "en partidas de torneos individuales."
                )

            # Verifica que el jugador tenga una inscripción aprobada
            if self.jugador_id:
                inscrito = torneo.inscripciones.filter(
                    jugador_id=self.jugador_id,
                    estado="aprobada"
                ).exists()

                if not inscrito:
                    errores["jugador"] = (
                        "El jugador debe tener una inscripción "
                        "aprobada en este torneo."
                    )
        # Mantiene al mismo jugador en la misma posición durante toda la serie
        if (
        self.partida_id
        and self.jugador_id
        and self.posicion
        ):
            misma_posicion = (
                ParticipacionPartida.objects
                .filter(
                    partida__bracket_id=self.partida.bracket_id,
                    partida__numero=self.partida.numero,
                    posicion=self.posicion,
                )
                .exclude(
                    partida_id=self.partida_id
                )
                .first()
            )

            if (
                misma_posicion
                and misma_posicion.jugador_id
                != self.jugador_id
            ):
                errores["jugador"] = (
                    "Todas las rondas de una misma partida "
                    "deben mantener los mismos jugadores "
                    "en las mismas posiciones."
                )

        # Muestra los errores encontrados
        if errores:
            raise ValidationError(errores)

    # Devuelve una descripción de la participación del jugador
    def __str__(self):
        return (
            f"{self.jugador.alias} - "
            f"{self.partida} - Posición {self.posicion}"
        )


# Define la participación de equipos en las partidas
class ParticipacionEquipoPartida(models.Model):

    # Define las posiciones disponibles dentro de una partida
    POSICIONES = [
        (1, "Participante 1"),
        (2, "Participante 2"),
    ]

    # Define los posibles estados de la participación
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("clasificado", "Clasificado"),
        ("eliminado", "Eliminado"),
        ("campeon", "Campeón"),
    ]

    # Identificador principal de la participación del equipo
    id_participacion_equipo_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona la participación con una partida
    partida = models.ForeignKey(
        Partida,
        on_delete=models.PROTECT,
        related_name="participaciones_equipos",
        db_column="id_partida_fk"
    )

    # Relaciona la participación con un equipo
    equipo = models.ForeignKey(
        Equipo,
        on_delete=models.PROTECT,
        related_name="participaciones_partidas",
        db_column="id_equipo_fk"
    )

    # Posición ocupada por el equipo en la partida
    posicion = models.PositiveSmallIntegerField(
        choices=POSICIONES
    )

    # Estado actual del equipo dentro de la partida
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Participación de equipo"
        verbose_name_plural = "Participaciones de equipos"

        # Define restricciones para evitar participaciones inválidas
        constraints = [
            # Evita que un equipo se repita en la misma partida
            models.UniqueConstraint(
                fields=["partida", "equipo"],
                name="equipo_unico_por_partida"
            ),

            # Evita duplicar una posición dentro de la misma partida
            models.UniqueConstraint(
                fields=["partida", "posicion"],
                name="posicion_equipo_unica_por_partida"
            ),

            # Limita las posiciones a participante 1 o 2
            models.CheckConstraint(
                condition=Q(posicion__in=[1, 2]),
                name="posicion_equipo_valida"
            ),
        ]

    # Valida la participación de un equipo
    def clean(self):
        super().clean()

        errores = {}

        # Obtiene el torneo relacionado con la partida
        if self.partida_id:
            torneo = self.partida.bracket.torneo

            # Verifica que la partida pertenezca a un torneo por equipos
            if torneo.tipo_participacion != "equipos":
                errores["partida"] = (
                    "Esta tabla solo puede utilizarse "
                    "en partidas de torneos por equipos."
                )

            # Verifica que el equipo tenga una inscripción aprobada
            if self.equipo_id:
                inscrito = torneo.inscripciones.filter(
                    equipo_id=self.equipo_id,
                    estado="aprobada"
                ).exists()

                if not inscrito:
                    errores["equipo"] = (
                        "El equipo debe tener una inscripción "
                        "aprobada en este torneo."
                    )

        # Mantiene al mismo equipo en la misma posición durante toda la serie
        if (
            self.partida_id
            and self.equipo_id
            and self.posicion
        ):
            misma_posicion = (
                ParticipacionEquipoPartida.objects
                .filter(
                    partida__bracket_id=self.partida.bracket_id,
                    partida__numero=self.partida.numero,
                    posicion=self.posicion,
                )
                .exclude(
                    partida_id=self.partida_id
                )
                .first()
            )

            if (
                misma_posicion
                and misma_posicion.equipo_id
                != self.equipo_id
            ):
                errores["equipo"] = (
                    "Todas las rondas de una misma partida "
                    "deben mantener los mismos equipos "
                    "en las mismas posiciones."
                )

        # Muestra los errores encontrados
        if errores:
            raise ValidationError(errores)

    # Devuelve una descripción de la participación del equipo
    def __str__(self):
        return (
            f"{self.equipo.nombre} - "
            f"{self.partida} - Posición {self.posicion}"
        )


# Define los resultados registrados para las partidas
class Resultado(models.Model):

    # Identificador principal del resultado
    id_resultado_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona un único resultado con una partida
    partida = models.OneToOneField(
        Partida,
        on_delete=models.PROTECT,
        related_name="resultado",
        db_column="id_partida_fk"
    )

    # Marcador obtenido por el primer participante
    marcador_participante1 = models.PositiveIntegerField()

    # Marcador obtenido por el segundo participante
    marcador_participante2 = models.PositiveIntegerField()

    # Fecha en que se registra el resultado
    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Resultado"
        verbose_name_plural = "Resultados"

    # Valida la información del resultado
    def clean(self):
        super().clean()

        errores = {}

        # Evita resultados empatados
        if self.marcador_participante1 == self.marcador_participante2:
            errores["marcador_participante2"] = (
                "El resultado no puede terminar en empate."
            )

        # Obtiene el torneo relacionado con la partida
        if self.partida_id:
            torneo = self.partida.bracket.torneo

            # Evita registrar nuevos resultados en torneos finalizados
            if (
                torneo.estado == "finalizado"
                and self._state.adding
            ):
                errores["partida"] = (
                    "No se pueden registrar nuevos resultados "
                    "porque el torneo ya está finalizado."
                )

            # Verifica los participantes de una partida individual
            if torneo.tipo_participacion == "individual":

                cantidad_participantes = (
                    ParticipacionPartida.objects
                    .filter(partida=self.partida)
                    .count()
                )

                if cantidad_participantes != 2:
                    errores["partida"] = (
                        "La partida debe tener exactamente "
                        "dos jugadores antes de registrar "
                        "un resultado."
                    )

            # Verifica los participantes de una partida por equipos
            elif torneo.tipo_participacion == "equipos":

                cantidad_participantes = (
                    ParticipacionEquipoPartida.objects
                    .filter(partida=self.partida)
                    .count()
                )

                if cantidad_participantes != 2:
                    errores["partida"] = (
                        "La partida debe tener exactamente "
                        "dos equipos antes de registrar "
                        "un resultado."
                    )

        # Muestra los errores encontrados
        if errores:
            raise ValidationError(errores)

    # Devuelve una descripción del resultado
    def __str__(self):
        return (
            f"{self.partida} - "
            f"{self.marcador_participante1} a "
            f"{self.marcador_participante2}"
        )


# Define las predicciones generadas para las partidas
class Prediccion(models.Model):

    # Identificador principal de la predicción
    id_prediccion_pk = models.BigAutoField(
        primary_key=True
    )

    # Relaciona la predicción con una partida
    partida = models.ForeignKey(
        Partida,
        on_delete=models.PROTECT,
        related_name="predicciones",
        db_column="id_partida_fk"
    )

    # Probabilidad de victoria del primer participante
    probabilidad_participante1 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ]
    )

    # Probabilidad de victoria del segundo participante
    probabilidad_participante2 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ]
    )

    # Fecha en que se genera la predicción
    fecha_prediccion = models.DateTimeField(
        auto_now_add=True
    )

    # Nombre del modelo utilizado para generar la predicción
    modelo_utilizado = models.CharField(
        max_length=100
    )

    class Meta:
        verbose_name = "Predicción"
        verbose_name_plural = "Predicciones"

        # Define restricciones para mantener probabilidades válidas
        constraints = [
            # Limita la probabilidad del primer participante entre 0 y 100
            models.CheckConstraint(
                condition=models.Q(
                    probabilidad_participante1__gte=0,
                    probabilidad_participante1__lte=100
                ),
                name="prediccion_participante1_entre_0_y_100"
            ),

            # Limita la probabilidad del segundo participante entre 0 y 100
            models.CheckConstraint(
                condition=models.Q(
                    probabilidad_participante2__gte=0,
                    probabilidad_participante2__lte=100
                ),
                name="prediccion_participante2_entre_0_y_100"
            ),
        ]

    # Valida la información de la predicción
    def clean(self):
        super().clean()

        errores = {}

        # Verifica que ambas probabilidades sumen 100%
        if (
            self.probabilidad_participante1 is not None
            and self.probabilidad_participante2 is not None
        ):
            total = (
                self.probabilidad_participante1
                + self.probabilidad_participante2
            )

            if total != Decimal("100.00"):
                errores["probabilidad_participante2"] = (
                    "Las probabilidades de ambos participantes "
                    "deben sumar 100%."
                )

        # Obtiene el torneo relacionado con la partida
        if self.partida_id:
            torneo = self.partida.bracket.torneo

            # Evita generar predicciones en torneos finalizados
            if torneo.estado == "finalizado":
                errores["partida"] = (
                    "No se puede generar una predicción "
                    "para un torneo finalizado."
                )

            # Verifica los participantes de una partida individual
            if torneo.tipo_participacion == "individual":
                cantidad_participantes = (
                    ParticipacionPartida.objects
                    .filter(partida=self.partida)
                    .count()
                )

                if cantidad_participantes != 2:
                    errores["partida"] = (
                        "La partida debe tener exactamente "
                        "dos jugadores para generar una predicción."
                    )

            # Verifica los participantes de una partida por equipos
            elif torneo.tipo_participacion == "equipos":
                cantidad_participantes = (
                    ParticipacionEquipoPartida.objects
                    .filter(partida=self.partida)
                    .count()
                )

                if cantidad_participantes != 2:
                    errores["partida"] = (
                        "La partida debe tener exactamente "
                        "dos equipos para generar una predicción."
                    )

            # Evita generar predicciones después de registrar un resultado
            if hasattr(self.partida, "resultado"):
                errores["partida"] = (
                    "No se puede generar una predicción "
                    "para una partida que ya tiene resultado."
                )

        # Muestra los errores encontrados
        if errores:
            raise ValidationError(errores)

    # Devuelve una descripción de la predicción
    def __str__(self):
        return (
            f"{self.partida} - "
            f"{self.probabilidad_participante1}% / "
            f"{self.probabilidad_participante2}%"
        )
