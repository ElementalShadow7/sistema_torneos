from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

# Importa las vistas utilizadas por las rutas de la aplicación
from . import views

# Define el espacio de nombres de las rutas del módulo
app_name = "torneos"


# Define todas las rutas disponibles en la aplicación de torneos
urlpatterns = [

    # Ruta pública para consultar las estadísticas de un jugador
    path(
        "jugadores/<int:jugador_id>/estadisticas/",
        views.estadistica_jugador,
        name="estadistica_jugador",
    ),

    # Ruta pública para consultar las estadísticas de un equipo
    path(
        "equipos/<int:equipo_id>/estadisticas/",
        views.estadistica_equipo,
        name="estadistica_equipo",
    ),

    # Ruta pública para consultar el ranking
    path(
        "ranking/",
        views.ranking,
        name="ranking",
    ),

    # Página principal con la lista de torneos
    path(
        "",
        views.lista_torneos,
        name="lista_torneos",
    ),

    # Ruta pública para consultar el dashboard de estadísticas
    path(
        "dashboard/",
        views.dashboard,
        name="dashboard",
    ),

    # Área personal con los torneos del jugador autenticado
    path(
        "mis-torneos/",
        views.mis_torneos,
        name="mis_torneos",
    ),

    # Área personal con los enfrentamientos del jugador
    path(
        "mis-enfrentamientos/",
        views.mis_enfrentamientos,
        name="mis_enfrentamientos",
    ),

    # Muestra la información del equipo del jugador
    path(
        "mi-equipo/",
        views.mi_equipo,
        name="mi_equipo",
    ),

    # Permite crear un nuevo equipo
    path(
        "mi-equipo/crear/",
        views.crear_equipo,
        name="crear_equipo",
    ),

    # Permite al jugador salir de su equipo actual
    path(
        "mi-equipo/salir/",
        views.salir_equipo,
        name="salir_equipo",
    ),

    # Muestra el perfil del usuario autenticado
    path(
        "mi-perfil/",
        views.mi_perfil,
        name="mi_perfil",
    ),

    # Permite editar la información del perfil
    path(
        "mi-perfil/editar/",
        views.editar_perfil,
        name="editar_perfil",
    ),

    # Utiliza la vista integrada de Django para cambiar la contraseña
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

    # Utiliza la vista integrada de Django para iniciar sesión
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="torneos/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),

    # Muestra la lista de torneos disponible para administración
    path(
        "administracion/torneos/",
        views.administracion_torneos,
        name="administracion_torneos",
    ),

    # Permite crear un torneo desde el área administrativa
    path(
        "administracion/torneos/crear/",
        views.crear_torneo_administracion,
        name="crear_torneo_administracion",
    ),

    # Muestra la administración de un torneo específico
    path(
        "administracion/torneos/<int:torneo_id>/",
        views.administrar_torneo,
        name="administrar_torneo",
    ),

    # Permite editar un torneo existente
    path(
        "administracion/torneos/<int:torneo_id>/editar/",
        views.editar_torneo_administracion,
        name="editar_torneo_administracion",
    ),

    # Permite abrir el periodo de inscripciones
    path(
        "administracion/torneos/<int:torneo_id>/abrir-inscripciones/",
        views.abrir_inscripciones_torneo,
        name="abrir_inscripciones_torneo",
    ),

    # Permite iniciar un torneo cuando cumple los requisitos
    path(
        "administracion/torneos/<int:torneo_id>/iniciar/",
        views.iniciar_torneo,
        name="iniciar_torneo",
    ),

    # Muestra las inscripciones de un torneo para su administración
    path(
        "administracion/torneos/<int:torneo_id>/inscripciones/",
        views.administrar_inscripciones_torneo,
        name="administrar_inscripciones_torneo",
    ),

    # Permite aprobar una inscripción pendiente
    path(
        (
            "administracion/torneos/"
            "<int:torneo_id>/inscripciones/"
            "<int:inscripcion_id>/aprobar/"
        ),
        views.aprobar_inscripcion_torneo,
        name="aprobar_inscripcion_torneo",
    ),

    # Permite rechazar una inscripción pendiente
    path(
        (
            "administracion/torneos/"
            "<int:torneo_id>/inscripciones/"
            "<int:inscripcion_id>/rechazar/"
        ),
        views.rechazar_inscripcion_torneo,
        name="rechazar_inscripcion_torneo",
    ),

    # Genera la estructura del bracket de un torneo
    path(
        "administracion/torneos/<int:torneo_id>/generar-bracket/",
        views.generar_bracket_torneo,
        name="generar_bracket_torneo",
    ),

    # Muestra las partidas y resultados de un torneo
    path(
        "administracion/torneos/<int:torneo_id>/resultados/",
        views.administrar_resultados_torneo,
        name="administrar_resultados_torneo",
    ),

    # Permite registrar el resultado de una partida
    path(
        (
            "administracion/torneos/"
            "<int:torneo_id>/resultados/"
            "<int:partida_id>/registrar/"
        ),
        views.registrar_resultado_partida,
        name="registrar_resultado_partida",
    ),

    # Muestra la administración del módulo de inteligencia artificial
    path(
        "administracion/ia/",
        views.administracion_ia,
        name="administracion_ia",
    ),

    # Genera una predicción para una partida desde la interfaz web
    path(
        "administracion/ia/prediccion/<int:partida_id>/",
        views.generar_prediccion_web,
        name="generar_prediccion_web",
    ),

    # Permite registrar una nueva cuenta de jugador
    path(
        "registro/",
        views.registro_jugador,
        name="registro_jugador",
    ),

    # Utiliza la vista integrada de Django para cerrar sesión
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    # Permite al jugador o equipo inscribirse en un torneo
    path(
        "<int:torneo_id>/inscribirse/",
        views.inscribirse_torneo,
        name="inscribirse_torneo",
    ),

    # Permite cancelar una inscripción existente
    path(
        "<int:torneo_id>/cancelar-inscripcion/",
        views.cancelar_inscripcion,
        name="cancelar_inscripcion",
    ),

    # Muestra la información pública de un torneo
    path(
        "<int:torneo_id>/",
        views.detalle_torneo,
        name="detalle_torneo",
    ),
]
