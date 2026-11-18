from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from decimal import Decimal

from usuarios.models import Jugador, Equipo


class Videojuego(models.Model):

    ESTADOS = [
        ("activo", "Activo"),
        ("inactivo", "Inactivo"),
    ]

    id_videojuego_pk = models.BigAutoField(
        primary_key=True
    )

    nombre = models.CharField(
        max_length=100
    )

    genero = models.CharField(
        max_length=80
    )

    plataforma = models.CharField(
        max_length=80
    )

    descripcion = models.TextField(
        blank=True
    )

    estado = models.CharField(
        max_length=10,
        choices=ESTADOS,
        default="activo"
    )

    class Meta:
        verbose_name = "Videojuego"
        verbose_name_plural = "Videojuegos"

    def __str__(self):
        return self.nombre


class Torneo(models.Model):

    MODALIDADES = [
        ("presencial", "Presencial"),
        ("online", "Online"),
]

    TIPOS_PARTICIPACION = [
        ("individual", "Individual"),
        ("equipos", "Equipos"),
    ]

    ESTADOS = [
        ("borrador", "Borrador"),
        ("inscripciones_abiertas", "Inscripciones abiertas"),
        ("en_curso", "En curso"),
        ("finalizado", "Finalizado"),
        ("cancelado", "Cancelado"),
    ]

    id_torneo_pk = models.BigAutoField(
        primary_key=True
    )

    videojuego = models.ForeignKey(
        Videojuego,
        on_delete=models.PROTECT,
        related_name="torneos",
        db_column="id_videojuego_fk"
    )

    organizador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="torneos_organizados",
        db_column="id_usuario_fk"
    )

    nombre = models.CharField(
        max_length=150
    )

    descripcion = models.TextField(
        blank=True
    )

    fecha_inicio = models.DateTimeField()

    fecha_fin = models.DateTimeField()

    modalidad = models.CharField(
        max_length=30,
        choices=MODALIDADES,
    )

    max_participantes = models.PositiveIntegerField(
        validators=[MinValueValidator(2)]
    )

    premio = models.CharField(
        max_length=200,
        blank=True
    )

    estado = models.CharField(
        max_length=25,
        choices=ESTADOS,
        default="borrador"
    )

    tipo_participacion = models.CharField(
        max_length=15,
        choices=TIPOS_PARTICIPACION
    )

    max_jugadores_equipo = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    class Meta:
        verbose_name = "Torneo"
        verbose_name_plural = "Torneos"

    def clean(self):
        super().clean()

        errores = {}

        if (
            self.fecha_inicio
            and self.fecha_fin
            and self.fecha_fin <= self.fecha_inicio
        ):
            errores["fecha_fin"] = (
                "La fecha de finalización debe ser "
                "posterior a la fecha de inicio."
            )

        if self.tipo_participacion == "equipos":
            if self.max_jugadores_equipo is None:
                errores["max_jugadores_equipo"] = (
                    "Debes indicar el máximo de jugadores "
                    "por equipo."
                )

        if self.tipo_participacion == "individual":
            if self.max_jugadores_equipo is not None:
                errores["max_jugadores_equipo"] = (
                    "Este campo debe quedar vacío "
                    "en torneos individuales."
                )

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return self.nombre


class Inscripcion(models.Model):

    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("aprobada", "Aprobada"),
        ("cancelada", "Cancelada"),
    ]

    id_inscripcion_pk = models.BigAutoField(
        primary_key=True
    )

    torneo = models.ForeignKey(
        Torneo,
        on_delete=models.PROTECT,
        related_name="inscripciones",
        db_column="id_torneo_fk"
    )

    jugador = models.ForeignKey(
        Jugador,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="inscripciones",
        db_column="id_jugador_fk"
    )

    equipo = models.ForeignKey(
        Equipo,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="inscripciones",
        db_column="id_equipo_fk"
    )

    fecha_inscripcion = models.DateTimeField(
        auto_now_add=True
    )

    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Inscripción"
        verbose_name_plural = "Inscripciones"

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(jugador__isnull=False, equipo__isnull=True)
                    |
                    Q(jugador__isnull=True, equipo__isnull=False)
                ),
                name="inscripcion_jugador_o_equipo"
            ),

            models.UniqueConstraint(
                fields=["torneo", "jugador"],
                name="inscripcion_unica_torneo_jugador"
            ),

            models.UniqueConstraint(
                fields=["torneo", "equipo"],
                name="inscripcion_unica_torneo_equipo"
            ),
        ]

    def clean(self):
        super().clean()

        errores = {}

        if self.jugador_id is not None and self.equipo_id is not None:
            errores["jugador"] = (
                "Una inscripción no puede contener "
                "un jugador y un equipo al mismo tiempo."
            )
            errores["equipo"] = (
                "Una inscripción no puede contener "
                "un jugador y un equipo al mismo tiempo."
            )

        elif self.jugador_id is None and self.equipo_id is None:
            errores["jugador"] = (
                "Debes seleccionar un jugador o un equipo."
            )
            errores["equipo"] = (
                "Debes seleccionar un jugador o un equipo."
            )

        if self.torneo_id is not None:

            if (
                self.torneo.tipo_participacion == "individual"
                and self.jugador_id is None
            ):
                errores["jugador"] = (
                    "Este torneo requiere la inscripción "
                    "de un jugador."
                )

            if (
                self.torneo.tipo_participacion == "individual"
                and self.equipo_id is not None
            ):
                errores["equipo"] = (
                    "No puedes inscribir un equipo "
                    "en un torneo individual."
                )

            if (
                self.torneo.tipo_participacion == "equipos"
                and self.equipo_id is None
            ):
                errores["equipo"] = (
                    "Este torneo requiere la inscripción "
                    "de un equipo."
                )

            if (
                self.torneo.tipo_participacion == "equipos"
                and self.jugador_id is not None
            ):
                errores["jugador"] = (
                    "No puedes inscribir un jugador "
                    "individualmente en un torneo por equipos."
                )

            if (
                self.torneo.tipo_participacion == "equipos"
                and self.equipo_id
            ):
                if not self.equipo.jugadores.exists():
                    errores["equipo"] = (
                        "El equipo debe tener al menos un jugador "
                        "antes de inscribirse en el torneo."
                    )

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        if self.jugador:
            participante = self.jugador.alias
        else:
            participante = self.equipo.nombre

        return f"{participante} - {self.torneo.nombre}"


class Bracket(models.Model):

    TIPOS = [
        ("eliminacion_simple", "Eliminación simple"),
        ("eliminacion_doble", "Eliminación doble"),
    ]

    ESTADOS = [
        ("generado", "Generado"),
        ("en_curso", "En curso"),
        ("finalizado", "Finalizado"),
    ]

    MEJORES_DE = [
        (1, "Mejor de 1"),
        (3, "Mejor de 3"),
        (5, "Mejor de 5"),
    ]

    id_bracket_pk = models.BigAutoField(
        primary_key=True
    )

    torneo = models.OneToOneField(
        Torneo,
        on_delete=models.PROTECT,
        related_name="bracket",
        db_column="id_torneo_fk"
    )

    tipo = models.CharField(
        max_length=25,
        choices=TIPOS,
        default="eliminacion_simple"
    )

    fecha_generacion = models.DateTimeField(
        auto_now_add=True
    )

    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="generado"
    )

    class Meta:
        verbose_name = "Bracket"
        verbose_name_plural = "Brackets"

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

    def __str__(self):
        return f"{self.torneo.nombre} - {self.get_tipo_display()}"


    mejor_de = models.PositiveSmallIntegerField(
        choices=MEJORES_DE,
        default=3
    )


class Partida(models.Model):

    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("programada", "Programada"),
        ("en_curso", "En curso"),
        ("finalizada", "Finalizada"),
        ("cancelada", "Cancelada"),
    ]


    SECCIONES_BRACKET = [
        ("principal", "Principal"),
        ("winners", "Winners Bracket"),
        ("losers", "Losers Bracket"),
        ("grand_final", "Grand Final"),
    ]


    id_partida_pk = models.BigAutoField(
        primary_key=True
    )

    bracket = models.ForeignKey(
        Bracket,
        on_delete=models.PROTECT,
        related_name="partidas",
        db_column="id_bracket_fk"
    )

    ronda = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    numero = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    fase_bracket = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    orden_fase = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    seccion_bracket = models.CharField(
        max_length=20,
        choices=SECCIONES_BRACKET,
        default="principal"
    )

    fecha_hora = models.DateTimeField(
        null=True,
        blank=True
    )

    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Partida"
        verbose_name_plural = "Partidas"

        ordering = (
            "bracket",
            "numero",
            "ronda",
        )

        constraints = [
            models.UniqueConstraint(
                fields=["bracket", "ronda", "numero"],
                name="partida_unica_bracket_ronda_numero"
            )
        ]

    def clean(self):
        super().clean()

        errores = {}

        if self.estado in ["programada", "en_curso"]:
            if self.fecha_hora is None:
                errores["fecha_hora"] = (
                    "Debes indicar la fecha y hora "
                    "para una partida programada o en curso."
                )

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


        if self.bracket_id:

            if self.ronda > self.bracket.mejor_de:
                errores["ronda"] = (
                    f"Este bracket es al mejor de "
                    f"{self.bracket.mejor_de}. "
                    f"La ronda máxima permitida es "
                    f"{self.bracket.mejor_de}."
                )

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
                if (
                    otra_ronda.fase_bracket
                    != self.fase_bracket
                ):
                    errores["fase_bracket"] = (
                        "Todas las rondas de una misma partida "
                        "deben pertenecer a la misma fase."
                    )

                if (
                    otra_ronda.orden_fase
                    != self.orden_fase
                ):
                    errores["orden_fase"] = (
                        "Todas las rondas de una misma partida "
                        "deben tener el mismo orden dentro "
                        "de la fase."
                    )

                if (
                    otra_ronda.seccion_bracket
                    != self.seccion_bracket
                ):
                    errores["seccion_bracket"] = (
                        "Todas las rondas de una misma partida "
                        "deben pertenecer a la misma sección "
                        "del bracket."
                    )

        if self.bracket_id:

            if (
                self.bracket.tipo == "eliminacion_simple"
                and self.seccion_bracket != "principal"
            ):
                errores["seccion_bracket"] = (
                    "Un bracket de eliminación simple "
                    "debe utilizar la sección Principal."
                )

            if (
                self.bracket.tipo == "eliminacion_doble"
                and self.seccion_bracket == "principal"
            ):
                errores["seccion_bracket"] = (
                    "Un bracket de eliminación doble debe "
                    "utilizar Winners Bracket, Losers Bracket "
                    "o Grand Final."
                )

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return (
            f"{self.bracket.torneo.nombre} - "
            f"Partida {self.numero}, Ronda {self.ronda}"
        )


class ParticipacionPartida(models.Model):

    POSICIONES = [
        (1, "Participante 1"),
        (2, "Participante 2"),
    ]

    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("clasificado", "Clasificado"),
        ("eliminado", "Eliminado"),
        ("campeon", "Campeón"),
    ]

    id_participacion_pk = models.BigAutoField(
        primary_key=True
    )

    partida = models.ForeignKey(
        Partida,
        on_delete=models.PROTECT,
        related_name="participaciones_jugadores",
        db_column="id_partida_fk"
    )

    jugador = models.ForeignKey(
        Jugador,
        on_delete=models.PROTECT,
        related_name="participaciones_partidas",
        db_column="id_jugador_fk"
    )

    posicion = models.PositiveSmallIntegerField(
        choices=POSICIONES
    )

    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Participación de jugador"
        verbose_name_plural = "Participaciones de jugadores"

        constraints = [
            models.UniqueConstraint(
                fields=["partida", "jugador"],
                name="jugador_unico_por_partida"
            ),

            models.UniqueConstraint(
                fields=["partida", "posicion"],
                name="posicion_jugador_unica_por_partida"
            ),

            models.CheckConstraint(
                condition=Q(posicion__in=[1, 2]),
                name="posicion_jugador_valida"
            ),
        ]

    def clean(self):
        super().clean()

        errores = {}

        if self.partida_id:
            torneo = self.partida.bracket.torneo

            if torneo.tipo_participacion != "individual":
                errores["partida"] = (
                    "Esta tabla solo puede utilizarse "
                    "en partidas de torneos individuales."
                )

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

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return (
            f"{self.jugador.alias} - "
            f"{self.partida} - Posición {self.posicion}"
        )


class ParticipacionEquipoPartida(models.Model):

    POSICIONES = [
        (1, "Participante 1"),
        (2, "Participante 2"),
    ]

    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("clasificado", "Clasificado"),
        ("eliminado", "Eliminado"),
        ("campeon", "Campeón"),
    ]

    id_participacion_equipo_pk = models.BigAutoField(
        primary_key=True
    )

    partida = models.ForeignKey(
        Partida,
        on_delete=models.PROTECT,
        related_name="participaciones_equipos",
        db_column="id_partida_fk"
    )

    equipo = models.ForeignKey(
        Equipo,
        on_delete=models.PROTECT,
        related_name="participaciones_partidas",
        db_column="id_equipo_fk"
    )

    posicion = models.PositiveSmallIntegerField(
        choices=POSICIONES
    )

    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default="pendiente"
    )

    class Meta:
        verbose_name = "Participación de equipo"
        verbose_name_plural = "Participaciones de equipos"

        constraints = [
            models.UniqueConstraint(
                fields=["partida", "equipo"],
                name="equipo_unico_por_partida"
            ),

            models.UniqueConstraint(
                fields=["partida", "posicion"],
                name="posicion_equipo_unica_por_partida"
            ),

            models.CheckConstraint(
                condition=Q(posicion__in=[1, 2]),
                name="posicion_equipo_valida"
            ),
        ]

    def clean(self):
        super().clean()

        errores = {}

        if self.partida_id:
            torneo = self.partida.bracket.torneo

            if torneo.tipo_participacion != "equipos":
                errores["partida"] = (
                    "Esta tabla solo puede utilizarse "
                    "en partidas de torneos por equipos."
                )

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

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return (
            f"{self.equipo.nombre} - "
            f"{self.partida} - Posición {self.posicion}"
        )


class Resultado(models.Model):

    id_resultado_pk = models.BigAutoField(
        primary_key=True
    )

    partida = models.OneToOneField(
        Partida,
        on_delete=models.PROTECT,
        related_name="resultado",
        db_column="id_partida_fk"
    )

    marcador_participante1 = models.PositiveIntegerField()

    marcador_participante2 = models.PositiveIntegerField()

    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Resultado"
        verbose_name_plural = "Resultados"

    def clean(self):
        super().clean()

        errores = {}

        if self.marcador_participante1 == self.marcador_participante2:
            errores["marcador_participante2"] = (
                "El resultado no puede terminar en empate."
            )

        if self.partida_id:
            torneo = self.partida.bracket.torneo

            if (
                torneo.estado == "finalizado"
                and self._state.adding
            ):
                errores["partida"] = (
                    "No se pueden registrar nuevos resultados "
                    "porque el torneo ya está finalizado."
                )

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

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return (
            f"{self.partida} - "
            f"{self.marcador_participante1} a "
            f"{self.marcador_participante2}"
        )


class Prediccion(models.Model):

    id_prediccion_pk = models.BigAutoField(
        primary_key=True
    )

    partida = models.ForeignKey(
        Partida,
        on_delete=models.PROTECT,
        related_name="predicciones",
        db_column="id_partida_fk"
    )

    probabilidad_participante1 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ]
    )

    probabilidad_participante2 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ]
    )

    fecha_prediccion = models.DateTimeField(
        auto_now_add=True
    )

    modelo_utilizado = models.CharField(
        max_length=100
    )

    class Meta:
        verbose_name = "Predicción"
        verbose_name_plural = "Predicciones"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    probabilidad_participante1__gte=0,
                    probabilidad_participante1__lte=100
                ),
                name="prediccion_participante1_entre_0_y_100"
            ),

            models.CheckConstraint(
                condition=models.Q(
                    probabilidad_participante2__gte=0,
                    probabilidad_participante2__lte=100
                ),
                name="prediccion_participante2_entre_0_y_100"
            ),
        ]

    def clean(self):
        super().clean()

        errores = {}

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

        if self.partida_id:
            torneo = self.partida.bracket.torneo

            if torneo.estado == "finalizado":
                errores["partida"] = (
                    "No se puede generar una predicción "
                    "para un torneo finalizado."
                )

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

            if hasattr(self.partida, "resultado"):
                errores["partida"] = (
                    "No se puede generar una predicción "
                    "para una partida que ya tiene resultado."
                )

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return (
            f"{self.partida} - "
            f"{self.probabilidad_participante1}% / "
            f"{self.probabilidad_participante2}%"
        )