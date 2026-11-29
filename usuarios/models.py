from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError


# Representa los roles disponibles dentro del sistema
class Rol(models.Model):

    # Clave primaria del rol
    id_rol_pk = models.BigAutoField(primary_key=True)

    # Nombre único utilizado para identificar el rol
    nombre = models.CharField(
        max_length=30,
        unique=True
    )

    # Descripción opcional de las responsabilidades del rol
    descripcion = models.TextField(
        blank=True
    )

    # Configura los nombres mostrados por Django Admin
    class Meta:
        verbose_name = "Rol"
        verbose_name_plural = "Roles"

    # Devuelve el nombre del rol como representación legible
    def __str__(self):
        return self.nombre


# Extiende el modelo de usuario de Django con un rol del sistema
class Usuario(AbstractUser):

    # Clave primaria personalizada del usuario
    id_usuario_pk = models.BigAutoField(primary_key=True)

    # Relaciona el usuario con uno de los roles definidos
    rol = models.ForeignKey(
        Rol,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="usuarios",
        db_column="id_rol_fk"
    )

    # Mantiene el correo electrónico como valor único
    email = models.EmailField(
        unique=True
    )

    # Configura los nombres mostrados por Django Admin
    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    # Devuelve el nombre de usuario como representación legible
    def __str__(self):
        return self.username


# Representa un equipo de jugadores dentro del sistema
class Equipo(models.Model):

    # Define los estados permitidos para un equipo
    ESTADOS = [
        ("activo", "Activo"),
        ("inactivo", "Inactivo"),
    ]

    # Clave primaria del equipo
    id_equipo_pk = models.BigAutoField(
        primary_key=True
    )

    # Nombre único utilizado para identificar el equipo
    nombre = models.CharField(
        max_length=100,
        unique=True
    )

    # Registra automáticamente la fecha de creación
    fecha_creacion = models.DateTimeField(
        auto_now_add=True
    )

    # Indica si el equipo se encuentra activo o inactivo
    estado = models.CharField(
        max_length=10,
        choices=ESTADOS,
        default="activo"
    )

    # Devuelve el nombre del equipo como representación legible
    def __str__(self):
        return self.nombre


# Representa el perfil competitivo asociado a una cuenta de usuario
class Jugador(models.Model):

    # Clave primaria del jugador
    id_jugador_pk = models.BigAutoField(
        primary_key=True
    )

    # Relación uno a uno entre el perfil del jugador y su usuario
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name="jugador",
        db_column="id_usuario_fk"
    )

    # Relaciona opcionalmente al jugador con un único equipo
    equipo = models.ForeignKey(
        Equipo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jugadores",
        db_column="id_equipo_fk"
    )

    # Nombre competitivo o nickname del jugador
    alias = models.CharField(
        max_length=50
    )

    # País informado por el jugador
    pais = models.CharField(
        max_length=80,
        blank=True
    )

    # Registra automáticamente la fecha de creación del perfil
    fecha_creacion = models.DateTimeField(
        auto_now_add=True
    )

    # Configura los nombres mostrados por Django Admin
    class Meta:
        verbose_name = "Jugador"
        verbose_name_plural = "Jugadores"

    # Devuelve el alias como representación legible
    def __str__(self):
        return self.alias


# Almacena las estadísticas acumuladas de un jugador o un equipo
class Estadistica(models.Model):

    # Clave primaria de la estadística
    id_estadistica_pk = models.BigAutoField(
        primary_key=True
    )

    # Relación uno a uno con un jugador cuando la estadística es individual
    jugador = models.OneToOneField(
        Jugador,
        on_delete=models.CASCADE,
        related_name="estadistica",
        db_column="id_jugador_fk",
        null=True,
        blank=True
    )

    # Relación uno a uno con un equipo cuando la estadística es grupal
    equipo = models.OneToOneField(
        Equipo,
        on_delete=models.CASCADE,
        related_name="estadistica",
        db_column="id_equipo_fk",
        null=True,
        blank=True
    )

    # Cantidad total de victorias registradas
    victorias = models.PositiveIntegerField(
        default=0
    )

    # Cantidad total de derrotas registradas
    derrotas = models.PositiveIntegerField(
        default=0
    )

    # Cantidad total de partidas disputadas
    partidas_jugadas = models.PositiveIntegerField(
        default=0
    )

    # Cantidad total de torneos disputados
    torneos_jugados = models.PositiveIntegerField(
        default=0
    )

    # Cantidad total de torneos ganados
    torneos_ganados = models.PositiveIntegerField(
        default=0
    )

    # Porcentaje de victorias calculado automáticamente
    porcentaje_victorias = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    # Mejor posición obtenida en un torneo
    mejor_posicion = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    # Define restricciones adicionales a nivel de base de datos
    class Meta:
        verbose_name = "Estadística"
        verbose_name_plural = "Estadísticas"

        constraints = [

            # Garantiza que la estadística pertenezca a un jugador o a un equipo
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

            # Limita el porcentaje de victorias al rango de 0 a 100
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

    # Valida que la estadística tenga un único propietario
    def clean(self):
        super().clean()

        # Evita asociar simultáneamente un jugador y un equipo
        if self.jugador and self.equipo:
            raise ValidationError(
                "La estadística debe pertenecer a un jugador "
                "o a un equipo, no a ambos."
            )

        # Exige que exista un jugador o un equipo asociado
        if not self.jugador and not self.equipo:
            raise ValidationError(
                "Debes seleccionar un jugador o un equipo."
            )

    # Calcula el porcentaje de victorias antes de guardar la estadística
    def save(self, *args, **kwargs):

        # Calcula el porcentaje únicamente cuando existen partidas registradas
        if self.partidas_jugadas > 0:
            self.porcentaje_victorias = (
                self.victorias
                / self.partidas_jugadas
            ) * 100

        # Mantiene el porcentaje en cero cuando no existen partidas
        else:
            self.porcentaje_victorias = 0

        # Guarda el registro después de actualizar el porcentaje
        super().save(*args, **kwargs)

    # Devuelve una descripción legible de la estadística
    def __str__(self):

        # Identifica estadísticas pertenecientes a jugadores
        if self.jugador:
            return (
                f"Estadísticas de {self.jugador.alias}"
            )

        # Si no pertenece a un jugador, corresponde al equipo asociado
        return (
            f"Estadísticas de {self.equipo.nombre}"
        )
