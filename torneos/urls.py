from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

app_name = "torneos"


urlpatterns = [
    path(
        "jugadores/<int:jugador_id>/estadisticas/",
        views.estadistica_jugador,
        name="estadistica_jugador",
    ),

    path(
        "equipos/<int:equipo_id>/estadisticas/",
        views.estadistica_equipo,
        name="estadistica_equipo",
    ),

    path(
        "ranking/",
        views.ranking,
        name="ranking",
    ),

    path(
        "",
        views.lista_torneos,
        name="lista_torneos",
    ),

    path(
        "dashboard/",
        views.dashboard,
        name="dashboard",
    ),

    path(
        "mis-torneos/",
        views.mis_torneos,
        name="mis_torneos",
    ),

    path(
        "mis-enfrentamientos/",
        views.mis_enfrentamientos,
        name="mis_enfrentamientos",
    ),

    path(
        "mi-equipo/",
        views.mi_equipo,
        name="mi_equipo",
    ),

    path(
        "mi-equipo/crear/",
        views.crear_equipo,
        name="crear_equipo",
    ),

    path(
        "mi-equipo/salir/",
        views.salir_equipo,
        name="salir_equipo",
    ),

    path(
        "mi-perfil/",
        views.mi_perfil,
        name="mi_perfil",
    ),

    path(
        "mi-perfil/editar/",
        views.editar_perfil,
        name="editar_perfil",
    ),

    path(
        "mi-perfil/cambiar-password/",
        auth_views.PasswordChangeView.as_view(
            template_name="torneos/cambiar_password.html",
            success_url=reverse_lazy(
                "torneos:mi_perfil"
            ),
        ),
        name="cambiar_password",
    ),

    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="torneos/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),

    path(
        "administracion/torneos/",
        views.administracion_torneos,
        name="administracion_torneos",
    ),

    path(
        "administracion/torneos/crear/",
        views.crear_torneo_administracion,
        name="crear_torneo_administracion",
    ),

    path(
        "administracion/torneos/<int:torneo_id>/",
        views.administrar_torneo,
        name="administrar_torneo",
    ),

    path(
        "administracion/torneos/<int:torneo_id>/editar/",
        views.editar_torneo_administracion,
        name="editar_torneo_administracion",
    ),

    path(
        "administracion/torneos/<int:torneo_id>/abrir-inscripciones/",
        views.abrir_inscripciones_torneo,
        name="abrir_inscripciones_torneo",
    ),

    path(
        "administracion/torneos/<int:torneo_id>/iniciar/",
        views.iniciar_torneo,
        name="iniciar_torneo",
    ),

    path(
        "administracion/torneos/<int:torneo_id>/inscripciones/",
        views.administrar_inscripciones_torneo,
        name="administrar_inscripciones_torneo",
    ),

    path(
        (
            "administracion/torneos/"
            "<int:torneo_id>/inscripciones/"
            "<int:inscripcion_id>/aprobar/"
        ),
        views.aprobar_inscripcion_torneo,
        name="aprobar_inscripcion_torneo",
    ),

    path(
        (
            "administracion/torneos/"
            "<int:torneo_id>/inscripciones/"
            "<int:inscripcion_id>/rechazar/"
        ),
        views.rechazar_inscripcion_torneo,
        name="rechazar_inscripcion_torneo",
    ),

    path(
        "administracion/torneos/<int:torneo_id>/generar-bracket/",
        views.generar_bracket_torneo,
        name="generar_bracket_torneo",
    ),

    path(
        "administracion/torneos/<int:torneo_id>/resultados/",
        views.administrar_resultados_torneo,
        name="administrar_resultados_torneo",
    ),

    path(
        (
            "administracion/torneos/"
            "<int:torneo_id>/resultados/"
            "<int:partida_id>/registrar/"
        ),
        views.registrar_resultado_partida,
        name="registrar_resultado_partida",
    ),

    path(
        "administracion/ia/",
        views.administracion_ia,
        name="administracion_ia",
    ),

    path(
        "administracion/ia/prediccion/<int:partida_id>/",
        views.generar_prediccion_web,
        name="generar_prediccion_web",
    ),

    path(
        "registro/",
        views.registro_jugador,
        name="registro_jugador",
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    path(
        "<int:torneo_id>/inscribirse/",
        views.inscribirse_torneo,
        name="inscribirse_torneo",
    ),

    path(
        "<int:torneo_id>/cancelar-inscripcion/",
        views.cancelar_inscripcion,
        name="cancelar_inscripcion",
    ),

    path(
        "<int:torneo_id>/",
        views.detalle_torneo,
        name="detalle_torneo",
    ),
]