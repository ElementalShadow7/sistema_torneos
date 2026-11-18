from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Rol, Usuario, Equipo, Jugador, Estadistica


@admin.register(Rol)
class RolAdmin(admin.ModelAdmin):
    list_display = ("id_rol_pk", "nombre")
    search_fields = ("nombre",)


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = (
        "username",
        "email",
        "rol",
        "is_staff",
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            "Rol del sistema",
            {"fields": ("rol",)}
        ),
    )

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


@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):

    list_display = (
        "id_equipo_pk",
        "nombre",
        "fecha_creacion",
        "estado",
    )

    search_fields = (
        "nombre",
    )

    list_filter = (
        "estado",
    )


@admin.register(Jugador)
class JugadorAdmin(admin.ModelAdmin):

    list_display = (
        "id_jugador_pk",
        "alias",
        "usuario",
        "equipo",
        "pais",
    )

    search_fields = (
        "alias",
        "usuario__username",
        "equipo__nombre",
    )

    list_filter = (
        "equipo",
    )


@admin.register(Estadistica)
class EstadisticaAdmin(admin.ModelAdmin):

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

    search_fields = (
        "jugador__alias",
        "jugador__usuario__username",
        "equipo__nombre",
    )

    readonly_fields = (
        "porcentaje_victorias",
    )