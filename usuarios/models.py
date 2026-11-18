from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError


class Rol(models.Model):
    id_rol_pk = models.BigAutoField(primary_key=True)

    nombre = models.CharField(
        max_length=30,
        unique=True
    )

    descripcion = models.TextField(
        blank=True
    )

    class Meta:
        verbose_name = "Rol"
        verbose_name_plural = "Roles"

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    id_usuario_pk = models.BigAutoField(primary_key=True)

    rol = models.ForeignKey(
        Rol,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="usuarios",
        db_column="id_rol_fk"
    )

    email = models.EmailField(
        unique=True
    )

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self):
        return self.username


class Equipo(models.Model):

    ESTADOS = [
        ("activo", "Activo"),
        ("inactivo", "Inactivo"),
    ]

    id_equipo_pk = models.BigAutoField(
        primary_key=True
    )

    nombre = models.CharField(
        max_length=100,
        unique=True
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True
    )

    estado = models.CharField(
        max_length=10,
        choices=ESTADOS,
        default="activo"
    )

    def __str__(self):
        return self.nombre


class Jugador(models.Model):

    id_jugador_pk = models.BigAutoField(
        primary_key=True
    )

    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name="jugador",
        db_column="id_usuario_fk"
    )

    equipo = models.ForeignKey(
        Equipo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jugadores",
        db_column="id_equipo_fk"
    )

    alias = models.CharField(
        max_length=50
    )

    pais = models.CharField(
        max_length=80,
        blank=True
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Jugador"
        verbose_name_plural = "Jugadores"

    def __str__(self):
        return self.alias


class Estadistica(models.Model):

    id_estadistica_pk = models.BigAutoField(
        primary_key=True
    )

    jugador = models.OneToOneField(
        Jugador,
        on_delete=models.CASCADE,
        related_name="estadistica",
        db_column="id_jugador_fk",
        null=True,
        blank=True
    )

    equipo = models.OneToOneField(
        Equipo,
        on_delete=models.CASCADE,
        related_name="estadistica",
        db_column="id_equipo_fk",
        null=True,
        blank=True
    )

    victorias = models.PositiveIntegerField(
        default=0
    )

    derrotas = models.PositiveIntegerField(
        default=0
    )

    partidas_jugadas = models.PositiveIntegerField(
        default=0
    )

    torneos_jugados = models.PositiveIntegerField(
        default=0
    )

    torneos_ganados = models.PositiveIntegerField(
        default=0
    )

    porcentaje_victorias = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    mejor_posicion = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "Estadística"
        verbose_name_plural = "Estadísticas"

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        jugador__isnull=False,
                        equipo__isnull=True
                    )
                    |
                    models.Q(
                        jugador__isnull=True,
                        equipo__isnull=False
                    )
                ),
                name="estadistica_jugador_o_equipo"
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(
                        porcentaje_victorias__gte=0
                    )
                    &
                    models.Q(
                        porcentaje_victorias__lte=100
                    )
                ),
                name="porcentaje_victorias_entre_0_y_100"
            ),
        ]

    def clean(self):
        super().clean()

        if self.jugador and self.equipo:
            raise ValidationError(
                "La estadística debe pertenecer a un jugador "
                "o a un equipo, no a ambos."
            )

        if not self.jugador and not self.equipo:
            raise ValidationError(
                "Debes seleccionar un jugador o un equipo."
            )

    def save(self, *args, **kwargs):

        if self.partidas_jugadas > 0:
            self.porcentaje_victorias = (
                self.victorias
                / self.partidas_jugadas
            ) * 100

        else:
            self.porcentaje_victorias = 0

        super().save(*args, **kwargs)

    def __str__(self):

        if self.jugador:
            return (
                f"Estadísticas de {self.jugador.alias}"
            )

        return (
            f"Estadísticas de {self.equipo.nombre}"
        )