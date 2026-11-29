from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

# Importa los modelos que estarán disponibles en el panel administrativo
from .models import Rol, Usuario, Equipo, Jugador, Estadistica


# Configura la administración de roles
@admin.register(Rol)
class RolAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = ("id_rol_pk", "nombre")

    # Permite buscar roles por nombre
    search_fields = ("nombre",)


# Configura la administración de usuarios
@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):

    # Define las columnas mostradas en el listado de usuarios
    list_display = (
        "username",
        "email",
        "rol",
        "is_staff",
    )

    # Añade el rol del sistema al formulario de edición de usuarios
    fieldsets = UserAdmin.fieldsets + (
        (
            "Rol del sistema",
            {"fields": ("rol",)}
        ),
    )

    # Añade el correo y el rol al formulario de creación de usuarios
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Rol del sistema",
            {"fields": (
                "email",
                "rol",
                )
            }
        ),
    )


# Configura la administración de equipos
@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_equipo_pk",
        "nombre",
        "fecha_creacion",
        "estado",
    )

    # Permite buscar equipos por nombre
    search_fields = (
        "nombre",
    )

    # Permite filtrar los equipos por estado
    list_filter = (
        "estado",
    )


# Configura la administración de jugadores
@admin.register(Jugador)
class JugadorAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_jugador_pk",
        "alias",
        "usuario",
        "equipo",
        "pais",
    )

    # Permite buscar jugadores por alias, usuario o equipo
    search_fields = (
        "alias",
        "usuario__username",
        "equipo__nombre",
    )

    # Permite filtrar jugadores según su equipo
    list_filter = (
        "equipo",
    )


# Configura la administración de estadísticas
@admin.register(Estadistica)
class EstadisticaAdmin(admin.ModelAdmin):

    # Define las columnas mostradas en el listado
    list_display = (
        "id_estadistica_pk",
        "jugador",
        "equipo",
        "victorias",
        "derrotas",
        "partidas_jugadas",
        "torneos_jugados",
        "torneos_ganados",
        "porcentaje_victorias",
        "mejor_posicion",
    )

    # Permite buscar estadísticas por jugador, usuario o equipo
    search_fields = (
        "jugador__alias",
        "jugador__usuario__username",
        "equipo__nombre",
    )

    # Evita modificar manualmente el porcentaje calculado de victorias
    readonly_fields = (
        "porcentaje_victorias",
    )
