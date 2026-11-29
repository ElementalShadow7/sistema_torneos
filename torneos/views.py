from django.shortcuts import get_object_or_404, redirect, render

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError

from django.db import transaction
from django.db.models import Count

# Importa formularios relacionados con jugadores
from usuarios.forms import (
    EditarPerfilJugadorForm,
    RegistroJugadorForm,
)

# Importa modelos relacionados con jugadores, equipos y estadísticas
from usuarios.models import Equipo, Estadistica, Jugador

# Importa formularios utilizados para administrar torneos
from .forms import (
    TorneoAdministracionForm,
)

# Importa los modelos principales del módulo de torneos
from .models import (
    Bracket,
    Inscripcion,
    Partida,
    ParticipacionEquipoPartida,
    ParticipacionPartida,
    Prediccion,
    Resultado,
    Torneo,
)

# Importa funciones utilizadas por el módulo de inteligencia artificial
from .ml import (
    MINIMO_MUESTRAS,
    construir_dataset_historico,
    entrenar_y_comparar_modelos,
    seleccionar_mejor_modelo,
    seleccionar_mejor_modelo_guardado,
)

# Importa servicios para brackets y predicciones
from .services import (
    generar_bracket_eliminacion_doble,
    generar_bracket_eliminacion_simple,
    generar_prediccion,
)


# Consulta las estadísticas y el historial de un jugador
def estadistica_jugador(request, jugador_id):

    # Obtiene el jugador solicitado
    jugador = get_object_or_404(
        Jugador.objects.select_related(
            "usuario",
            "equipo",
        ),
        id_jugador_pk=jugador_id,
    )

    # Obtiene las estadísticas acumuladas del jugador
    estadistica = (
        Estadistica.objects
        .filter(jugador=jugador)
        .first()
    )

    # Obtiene las partidas completadas del jugador
    participaciones = (
        ParticipacionPartida.objects
        .filter(
            jugador=jugador,
            partida__resultado__isnull=False,
        )
        .select_related(
            "partida__resultado",
            "partida__bracket__torneo",
        )
        .order_by(
            "-partida__resultado__fecha_registro"
        )
    )

    # Almacena el historial de partidas del jugador
    historial = []

    for participacion in participaciones:

        partida = participacion.partida
        resultado = partida.resultado

        # Busca al jugador rival de la partida
        rival_participacion = (
            ParticipacionPartida.objects
            .filter(partida=partida)
            .exclude(jugador=jugador)
            .select_related("jugador")
            .first()
        )

        # Obtiene el rival si existe
        rival = (
            rival_participacion.jugador
            if rival_participacion
            else None
        )

        # Obtiene los marcadores según la posición del jugador
        if participacion.posicion == 1:

            marcador_jugador = (
                resultado.marcador_participante1
            )

            marcador_rival = (
                resultado.marcador_participante2
            )

        else:

            marcador_jugador = (
                resultado.marcador_participante2
            )

            marcador_rival = (
                resultado.marcador_participante1
            )

        # Determina si el jugador ganó la partida
        gano = (
            marcador_jugador > marcador_rival
        )

        # Añade la información de la partida al historial
        historial.append(
            {
                "torneo": (
                    partida.bracket.torneo
                ),
                "partida": partida,
                "rival": rival,
                "marcador_jugador": (
                    marcador_jugador
                ),
                "marcador_rival": (
                    marcador_rival
                ),
                "gano": gano,
                "fecha": (
                    partida.fecha_hora
                    or resultado.fecha_registro
                ),
            }
        )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "jugador": jugador,
        "estadistica": estadistica,
        "historial": historial,
    }

    # Muestra la página de estadísticas del jugador
    return render(
        request,
        "torneos/estadistica_jugador.html",
        contexto,
    )


# Consulta las estadísticas y el historial de un equipo
def estadistica_equipo(request, equipo_id):

    # Obtiene el equipo solicitado
    equipo = get_object_or_404(
        Equipo,
        id_equipo_pk=equipo_id,
    )

    # Obtiene las estadísticas acumuladas del equipo
    estadistica = (
        Estadistica.objects
        .filter(equipo=equipo)
        .first()
    )

    # Obtiene las partidas completadas del equipo
    participaciones = (
        ParticipacionEquipoPartida.objects
        .filter(
            equipo=equipo,
            partida__resultado__isnull=False,
        )
        .select_related(
            "partida__resultado",
            "partida__bracket__torneo",
        )
        .order_by(
            "-partida__resultado__fecha_registro"
        )
    )

    # Almacena el historial de partidas del equipo
    historial = []

    for participacion in participaciones:

        partida = participacion.partida
        resultado = partida.resultado

        # Busca al equipo rival de la partida
        rival_participacion = (
            ParticipacionEquipoPartida.objects
            .filter(partida=partida)
            .exclude(equipo=equipo)
            .select_related("equipo")
            .first()
        )

        # Obtiene el equipo rival si existe
        rival = (
            rival_participacion.equipo
            if rival_participacion
            else None
        )

        # Obtiene los marcadores según la posición del equipo
        if participacion.posicion == 1:

            marcador_equipo = (
                resultado.marcador_participante1
            )

            marcador_rival = (
                resultado.marcador_participante2
            )

        else:

            marcador_equipo = (
                resultado.marcador_participante2
            )

            marcador_rival = (
                resultado.marcador_participante1
            )

        # Determina si el equipo ganó la partida
        gano = (
            marcador_equipo > marcador_rival
        )

        # Añade la información de la partida al historial
        historial.append(
            {
                "torneo": (
                    partida.bracket.torneo
                ),
                "partida": partida,
                "rival": rival,
                "marcador_equipo": (
                    marcador_equipo
                ),
                "marcador_rival": (
                    marcador_rival
                ),
                "gano": gano,
                "fecha": (
                    partida.fecha_hora
                    or resultado.fecha_registro
                ),
            }
        )

    # Obtiene los jugadores que pertenecen al equipo
    jugadores = (
        equipo.jugadores
        .select_related("usuario")
        .all()
    )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "equipo": equipo,
        "estadistica": estadistica,
        "historial": historial,
        "jugadores": jugadores,
    }

    # Muestra la página de estadísticas del equipo
    return render(
        request,
        "torneos/estadistica_equipo.html",
        contexto,
    )

# Consulta el ranking general de jugadores y equipos
def ranking(request):

    # Obtiene el ranking de jugadores
    ranking_jugadores = (
        Estadistica.objects
        .filter(
            jugador__isnull=False,
            partidas_jugadas__gt=0,
        )
        .select_related(
            "jugador",
            "jugador__usuario",
            "jugador__equipo",
        )
        .order_by(
            "-porcentaje_victorias",
            "-victorias",
            "-partidas_jugadas",
        )
    )

    # Obtiene el ranking de equipos
    ranking_equipos = (
        Estadistica.objects
        .filter(
            equipo__isnull=False,
            partidas_jugadas__gt=0,
        )
        .select_related(
            "equipo",
        )
        .order_by(
            "-porcentaje_victorias",
            "-victorias",
            "-partidas_jugadas",
        )
    )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "ranking_jugadores": ranking_jugadores,
        "ranking_equipos": ranking_equipos,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/ranking.html",
        contexto,
    )

# Muestra la lista de torneos registrados
def lista_torneos(request):

    # Obtiene los torneos correspondientes
    torneos = (
        Torneo.objects
        .all()
        .order_by("-id_torneo_pk")
    )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "torneos": torneos,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/lista_torneos.html",
        contexto,
    )

# Muestra el detalle público de un torneo
def detalle_torneo(request, torneo_id):

    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )

    inscripcion_usuario = None

    if request.user.is_authenticated and not request.user.is_staff:

        jugador_actual = (
            Jugador.objects
            .filter(usuario=request.user)
            .select_related("equipo")
            .first()
        )

        if jugador_actual:

            if torneo.tipo_participacion == "individual":

                inscripcion_usuario = (
                    Inscripcion.objects
                    .filter(
                        torneo=torneo,
                        jugador=jugador_actual,
                    )
                    .first()
                )

            elif (
                torneo.tipo_participacion
                == "equipos"
                and jugador_actual.equipo
            ):

                inscripcion_usuario = (
                    Inscripcion.objects
                    .filter(
                        torneo=torneo,
                        equipo=jugador_actual.equipo,
                    )
                    .first()
                )

    # Obtiene las inscripciones correspondientes
    inscripciones = (
        Inscripcion.objects
        .filter(
            torneo=torneo,
            estado="aprobada",
        )
        .select_related(
            "jugador",
            "equipo",
        )
        .order_by("id_inscripcion_pk")
    )

    # Obtiene el bracket relacionado con el torneo
    bracket = (
        Bracket.objects
        .filter(torneo=torneo)
        .first()
    )

    series = []

    if bracket:

        # Obtiene las partidas correspondientes
        partidas = (
            Partida.objects
            .filter(bracket=bracket)
            .order_by(
                "numero",
                "ronda",
            )
        )

        series_por_numero = {}

        for partida in partidas:

            if partida.numero not in series_por_numero:

                series_por_numero[
                    partida.numero
                ] = {
                    "numero": partida.numero,
                    "seccion": (
                        partida.get_seccion_bracket_display()
                    ),
                    "seccion_codigo": partida.seccion_bracket,
                    "fase": partida.fase_bracket,
                    "orden": partida.orden_fase,
                    "participante1": None,
                    "participante2": None,
                    "rondas": [],
                }

            serie = series_por_numero[
                partida.numero
            ]

            if (
                torneo.tipo_participacion
                == "individual"
            ):

                participaciones = list(
                    ParticipacionPartida.objects
                    .filter(partida=partida)
                    .select_related("jugador")
                    .order_by("posicion")
                )

                for participacion in participaciones:

                    if participacion.posicion == 1:
                        serie["participante1"] = (
                            participacion.jugador
                        )

                    elif participacion.posicion == 2:
                        serie["participante2"] = (
                            participacion.jugador
                        )

            else:

                participaciones = list(
                    ParticipacionEquipoPartida.objects
                    .filter(partida=partida)
                    .select_related("equipo")
                    .order_by("posicion")
                )

                for participacion in participaciones:

                    if participacion.posicion == 1:
                        serie["participante1"] = (
                            participacion.equipo
                        )

                    elif participacion.posicion == 2:
                        serie["participante2"] = (
                            participacion.equipo
                        )

            resultado = getattr(
                partida,
                "resultado",
                None,
            )

            prediccion = (
                Prediccion.objects
                .filter(partida=partida)
                .order_by("-fecha_prediccion")
                .first()
            )

            serie["rondas"].append(
                {
                    "numero": partida.ronda,
                    "estado": (
                        partida.get_estado_display()
                    ),
                    "resultado": resultado,
                    "prediccion": prediccion,
                }
            )

        series = list(
            series_por_numero.values()
        )

        secciones_temporales = {}

        for serie in series:

            codigo = serie["seccion_codigo"]

            if codigo not in secciones_temporales:

                secciones_temporales[codigo] = {
                    "codigo": codigo,
                    "nombre": serie["seccion"],
                    "fases": {},
                }

            fase = serie["fase"] or 0

            if (
                fase
                not in secciones_temporales[
                    codigo
                ]["fases"]
            ):

                secciones_temporales[
                    codigo
                ]["fases"][fase] = {
                    "numero": fase,
                    "series": [],
                }

            secciones_temporales[
                codigo
            ]["fases"][fase]["series"].append(
                serie
            )

        orden_secciones = {
            "principal": 1,
            "winners": 2,
            "losers": 3,
            "grand_final": 4,
        }

        secciones_bracket = []

        for seccion in sorted(
            secciones_temporales.values(),
            key=lambda item: orden_secciones.get(
                item["codigo"],
                99,
            ),
        ):

            fases = list(
                seccion["fases"].values()
            )

            fases.sort(
                key=lambda item: item["numero"]
            )

            max_fase = max(
                (
                    fase["numero"]
                    for fase in fases
                ),
                default=0,
            )

            for fase in fases:

                numero_fase = fase["numero"]

                if (
                    seccion["codigo"]
                    == "grand_final"
                ):

                    if numero_fase == 1:
                        fase["titulo"] = (
                            "Grand Final"
                        )
                    else:
                        fase["titulo"] = (
                            "Grand Final Reset"
                        )

                elif (
                    seccion["codigo"]
                    == "principal"
                ):

                    diferencia = (
                        max_fase - numero_fase
                    )

                    if diferencia == 0:
                        fase["titulo"] = "Final"

                    elif diferencia == 1:
                        fase["titulo"] = (
                            "Semifinales"
                        )

                    elif diferencia == 2:
                        fase["titulo"] = (
                            "Cuartos de final"
                        )

                    else:
                        fase["titulo"] = (
                            f"Fase {numero_fase}"
                        )

                elif (
                    seccion["codigo"]
                    == "winners"
                ):

                    if numero_fase == max_fase:
                        fase["titulo"] = (
                            "Final de Winners"
                        )
                    else:
                        fase["titulo"] = (
                            f"Ronda de Winners "
                            f"{numero_fase}"
                        )

                elif (
                    seccion["codigo"]
                    == "losers"
                ):

                    if numero_fase == max_fase:
                        fase["titulo"] = (
                            "Final de Losers"
                        )
                    else:
                        fase["titulo"] = (
                            f"Ronda de Losers "
                            f"{numero_fase}"
                        )

                else:

                    fase["titulo"] = (
                        f"Fase {numero_fase}"
                    )

            seccion["fases"] = fases

            secciones_bracket.append(
                seccion
            )

    campeon = None

    if torneo.estado == "finalizado":

        if (
            torneo.tipo_participacion
            == "individual"
        ):

            participacion_campeon = (
                ParticipacionPartida.objects
                .filter(
                    partida__bracket__torneo=torneo,
                    estado="campeon",
                )
                .select_related(
                    "jugador"
                )
                .first()
            )

            if participacion_campeon:

                campeon = (
                    participacion_campeon.jugador
                )


        else:

            participacion_campeon = (
                ParticipacionEquipoPartida.objects
                .filter(
                    partida__bracket__torneo=torneo,
                    estado="campeon",
                )
                .select_related(
                    "equipo"
                )
                .first()
            )

            if participacion_campeon:

                campeon = (
                    participacion_campeon.equipo
                )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "torneo": torneo,
        "campeon": campeon,
        "inscripciones": inscripciones,
        "bracket": bracket,
        "series": series,
        "secciones_bracket": (
            secciones_bracket
            if bracket
            else []
        ),
        "inscripcion_usuario": inscripcion_usuario,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/detalle_torneo.html",
        contexto,
    )

# Prepara la información general del dashboard
def dashboard(request):

    total_torneos = Torneo.objects.count()

    torneos_finalizados = (
        Torneo.objects
        .filter(estado="finalizado")
        .count()
    )

    torneos_activos = (
        Torneo.objects
        .exclude(estado="finalizado")
        .count()
    )

    total_jugadores = Jugador.objects.count()
    total_equipos = Equipo.objects.count()
    total_partidas = Partida.objects.count()

    torneos_recientes = (
        Torneo.objects
        .all()
        .order_by("-id_torneo_pk")[:5]
    )

    top_jugadores = list(
        Estadistica.objects
        .filter(
            jugador__isnull=False,
            partidas_jugadas__gt=0,
        )
        .select_related("jugador")
        .order_by(
            "-porcentaje_victorias",
            "-victorias",
        )[:5]
    )

    grafico_jugadores_labels = [
        str(estadistica.jugador)
        for estadistica in top_jugadores
    ]

    grafico_jugadores_valores = [
        float(
            estadistica.porcentaje_victorias
        )
        for estadistica in top_jugadores
    ]

    top_equipos = list(
        Estadistica.objects
        .filter(
            equipo__isnull=False,
            partidas_jugadas__gt=0,
        )
        .select_related("equipo")
        .order_by(
            "-porcentaje_victorias",
            "-victorias",
        )[:5]
    )

    grafico_equipos_labels = [
        str(estadistica.equipo)
        for estadistica in top_equipos
    ]

    grafico_equipos_valores = [
        float(
            estadistica.porcentaje_victorias
        )
        for estadistica in top_equipos
    ]

    estados = (
        Torneo.objects
        .values("estado")
        .annotate(
            total=Count("id_torneo_pk")
        )
        .order_by("estado")
    )

    opciones_estado = dict(
        Torneo._meta
        .get_field("estado")
        .choices
    )

    resumen_estados = [
        {
            "estado": opciones_estado.get(
                item["estado"],
                item["estado"],
            ),
            "total": item["total"],
        }
        for item in estados
    ]

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "total_torneos": total_torneos,
        "torneos_finalizados": (
            torneos_finalizados
        ),
        "torneos_activos": torneos_activos,
        "total_jugadores": total_jugadores,
        "total_equipos": total_equipos,
        "total_partidas": total_partidas,
        "torneos_recientes": torneos_recientes,
        "grafico_jugadores_labels": (
            grafico_jugadores_labels
        ),
        "grafico_jugadores_valores": (
            grafico_jugadores_valores
        ),
        "grafico_equipos_labels": (
            grafico_equipos_labels
        ),
        "grafico_equipos_valores": (
            grafico_equipos_valores
        ),
        "resumen_estados": resumen_estados,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/dashboard.html",
        contexto,
    )

# Gestiona la inscripción de un jugador o equipo en un torneo
@login_required
def inscribirse_torneo(request, torneo_id):

    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )

    if torneo.estado != "inscripciones_abiertas":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Las inscripciones no están "
                "disponibles para este torneo."
            ),
        )

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related("equipo")
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    if torneo.tipo_participacion == "individual":

        inscripcion_existente = (
            Inscripcion.objects
            .filter(
                torneo=torneo,
                jugador=jugador,
            )
            .first()
        )

        if inscripcion_existente:

            if (
                inscripcion_existente.estado
                == "cancelada"
            ):

                inscripcion = (
                    inscripcion_existente
                )

                inscripcion.estado = (
                    "pendiente"
                )

            else:

                messages.info(
                    request,
                    (
                        "Ya tienes una inscripción "
                        "para este torneo."
                    ),
                )

                return redirect(
                    "torneos:detalle_torneo",
                    torneo_id=torneo.id_torneo_pk,
                )

        else:

            inscripcion = Inscripcion(
                torneo=torneo,
                jugador=jugador,
                estado="pendiente",
            )


    else:

        if jugador.equipo is None:

            # Informa al usuario sobre el error encontrado
            messages.error(
                request,
                (
                    "Debes pertenecer a un equipo "
                    "para inscribirte en este torneo."
                ),
            )

            return redirect(
                "torneos:detalle_torneo",
                torneo_id=torneo.id_torneo_pk,
            )

        inscripcion_existente = (
            Inscripcion.objects
            .filter(
                torneo=torneo,
                equipo=jugador.equipo,
            )
            .first()
        )

        if inscripcion_existente:

            if (
                inscripcion_existente.estado
                == "cancelada"
            ):

                inscripcion = (
                    inscripcion_existente
                )

                inscripcion.estado = (
                    "pendiente"
                )

            else:

                messages.info(
                    request,
                    (
                        "Tu equipo ya tiene una "
                        "inscripción para este torneo."
                    ),
                )

                return redirect(
                    "torneos:detalle_torneo",
                    torneo_id=torneo.id_torneo_pk,
                )

        else:

            inscripcion = Inscripcion(
                torneo=torneo,
                equipo=jugador.equipo,
                estado="pendiente",
            )

    try:

        inscripcion.full_clean()
        inscripcion.save()

    except ValidationError as error:

        mensajes_error = []

        if hasattr(error, "message_dict"):

            for lista_mensajes in (
                error.message_dict.values()
            ):
                mensajes_error.extend(
                    lista_mensajes
                )

        else:

            mensajes_error.extend(
                error.messages
            )

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            " ".join(mensajes_error),
        )

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            "La inscripción fue registrada "
            "correctamente."
        ),
    )

    return redirect(
        "torneos:detalle_torneo",
        torneo_id=torneo.id_torneo_pk,
    )

# Muestra los torneos relacionados con el jugador autenticado
@login_required
def mis_torneos(request):

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related("equipo")
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )

    inscripciones_jugador = (
        Inscripcion.objects
        .filter(jugador=jugador)
        .select_related(
            "torneo",
            "jugador",
            "equipo",
        )
    )

    if jugador.equipo:

        inscripciones_equipo = (
            Inscripcion.objects
            .filter(equipo=jugador.equipo)
            .select_related(
                "torneo",
                "jugador",
                "equipo",
            )
        )

        # Obtiene las inscripciones correspondientes
        inscripciones = (
            inscripciones_jugador
            | inscripciones_equipo
        )

    else:

        # Obtiene las inscripciones correspondientes
        inscripciones = (
            inscripciones_jugador
        )

    # Obtiene las inscripciones correspondientes
    inscripciones = (
        inscripciones
        .order_by("-id_inscripcion_pk")
    )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "jugador": jugador,
        "inscripciones": inscripciones,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/mis_torneos.html",
        contexto,
    )

# Muestra el perfil y las estadísticas del jugador autenticado
@login_required
def mi_perfil(request):

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related(
            "usuario",
            "equipo",
        )
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )

    estadistica = (
        Estadistica.objects
        .filter(jugador=jugador)
        .first()
    )

    proximos_enfrentamientos = []

    series_agregadas = set()


    # Enfrentamientos individuales
    participaciones_individuales = (
        ParticipacionPartida.objects
        .filter(
            jugador=jugador,
            partida__resultado__isnull=True,
        )
        .exclude(
            partida__estado="cancelada",
        )
        .select_related(
            "partida",
            "partida__bracket",
            "partida__bracket__torneo",
        )
        .order_by(
            "partida__numero",
            "partida__ronda",
        )
    )

    for participacion in participaciones_individuales:

        partida = participacion.partida

        clave_serie = (
            partida.bracket_id,
            partida.numero,
        )

        if clave_serie in series_agregadas:
            continue

        rival = (
            ParticipacionPartida.objects
            .filter(partida=partida)
            .exclude(jugador=jugador)
            .select_related("jugador")
            .first()
        )

        proximos_enfrentamientos.append(
            {
                "tipo": "individual",
                "torneo": partida.bracket.torneo,
                "partida": partida,
                "rival": (
                    rival.jugador
                    if rival
                    else None
                ),
            }
        )

        series_agregadas.add(clave_serie)

    if jugador.equipo:

        participaciones_equipo = (
            ParticipacionEquipoPartida.objects
            .filter(
                equipo=jugador.equipo,
                partida__resultado__isnull=True,
            )
            .exclude(
                partida__estado="cancelada",
            )
            .select_related(
                "partida",
                "partida__bracket",
                "partida__bracket__torneo",
            )
            .order_by(
                "partida__numero",
                "partida__ronda",
            )
        )

        for participacion in participaciones_equipo:

            partida = participacion.partida

            clave_serie = (
                partida.bracket_id,
                partida.numero,
            )

            if clave_serie in series_agregadas:
                continue

            rival = (
                ParticipacionEquipoPartida.objects
                .filter(partida=partida)
                .exclude(equipo=jugador.equipo)
                .select_related("equipo")
                .first()
            )

            proximos_enfrentamientos.append(
                {
                    "tipo": "equipo",
                    "torneo": partida.bracket.torneo,
                    "partida": partida,
                    "rival": (
                        rival.equipo
                        if rival
                        else None
                    ),
                }
            )

            series_agregadas.add(
                clave_serie
            )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "jugador": jugador,
        "estadistica": estadistica,
        "proximos_enfrentamientos": (
            proximos_enfrentamientos
        ),
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/mi_perfil.html",
        contexto,
    )

# Muestra los enfrentamientos relacionados con el jugador
@login_required
def mis_enfrentamientos(request):

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related(
            "usuario",
            "equipo",
        )
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )

    enfrentamientos = []

    series_agregadas = set()


    # Enfrentamientos individuales
    participaciones_individuales = (
        ParticipacionPartida.objects
        .filter(
            jugador=jugador,
            partida__resultado__isnull=True,
        )
        .exclude(
            partida__estado="cancelada",
        )
        .select_related(
            "partida",
            "partida__bracket",
            "partida__bracket__torneo",
        )
        .order_by(
            "partida__numero",
            "partida__ronda",
        )
    )

    for participacion in participaciones_individuales:

        partida = participacion.partida

        clave_serie = (
            partida.bracket_id,
            partida.numero,
        )

        if clave_serie in series_agregadas:
            continue

        rival = (
            ParticipacionPartida.objects
            .filter(partida=partida)
            .exclude(jugador=jugador)
            .select_related("jugador")
            .first()
        )

        enfrentamientos.append(
            {
                "tipo": "individual",
                "torneo": partida.bracket.torneo,
                "partida": partida,
                "rival": (
                    rival.jugador
                    if rival
                    else None
                ),
            }
        )

        series_agregadas.add(
            clave_serie
        )


    # Enfrentamientos por equipos
    if jugador.equipo:

        participaciones_equipo = (
            ParticipacionEquipoPartida.objects
            .filter(
                equipo=jugador.equipo,
                partida__resultado__isnull=True,
            )
            .exclude(
                partida__estado="cancelada",
            )
            .select_related(
                "partida",
                "partida__bracket",
                "partida__bracket__torneo",
            )
            .order_by(
                "partida__numero",
                "partida__ronda",
            )
        )

        for participacion in participaciones_equipo:

            partida = participacion.partida

            clave_serie = (
                partida.bracket_id,
                partida.numero,
            )

            if clave_serie in series_agregadas:
                continue

            rival = (
                ParticipacionEquipoPartida.objects
                .filter(partida=partida)
                .exclude(
                    equipo=jugador.equipo
                )
                .select_related("equipo")
                .first()
            )

            enfrentamientos.append(
                {
                    "tipo": "equipo",
                    "torneo": partida.bracket.torneo,
                    "partida": partida,
                    "rival": (
                        rival.equipo
                        if rival
                        else None
                    ),
                }
            )

            series_agregadas.add(
                clave_serie
            )


    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "jugador": jugador,
        "enfrentamientos": enfrentamientos,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/mis_enfrentamientos.html",
        contexto,
    )

# Muestra la información del equipo del jugador
@login_required
def mi_equipo(request):

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related(
            "usuario",
            "equipo",
        )
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )

    equipo = jugador.equipo

    jugadores_equipo = []

    estadistica_equipo = None

    if equipo:

        jugadores_equipo = (
            equipo.jugadores
            .select_related("usuario")
            .order_by("alias")
        )

        estadistica_equipo = (
            Estadistica.objects
            .filter(equipo=equipo)
            .first()
        )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "jugador": jugador,
        "equipo": equipo,
        "jugadores_equipo": jugadores_equipo,
        "estadistica_equipo": estadistica_equipo,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/mi_equipo.html",
        contexto,
    )

# Permite que un jugador cree un equipo
@login_required
def crear_equipo(request):

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related("equipo")
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )

    if jugador.equipo:

        messages.info(
            request,
            "Ya perteneces a un equipo.",
        )

        return redirect(
            "torneos:mi_equipo"
        )

    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:mi_equipo"
        )

    nombre = request.POST.get(
        "nombre",
        "",
    ).strip()

    if not nombre:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            "Debes indicar un nombre para el equipo.",
        )

        return redirect(
            "torneos:mi_equipo"
        )

    if Equipo.objects.filter(
        nombre__iexact=nombre
    ).exists():

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Ya existe un equipo "
                "con ese nombre."
            ),
        )

        return redirect(
            "torneos:mi_equipo"
        )

    equipo = Equipo(
        nombre=nombre,
    )

    try:

        equipo.full_clean()
        equipo.save()

    except ValidationError as error:

        mensajes_error = []

        if hasattr(error, "message_dict"):

            for lista_mensajes in (
                error.message_dict.values()
            ):
                mensajes_error.extend(
                    lista_mensajes
                )

        else:

            mensajes_error.extend(
                error.messages
            )

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            " ".join(mensajes_error),
        )

        return redirect(
            "torneos:mi_equipo"
        )

    jugador.equipo = equipo

    jugador.save(
        update_fields=["equipo"]
    )

    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            f"El equipo {equipo.nombre} "
            "fue creado correctamente."
        ),
    )

    return redirect(
        "torneos:mi_equipo"
    )

# Permite que un jugador abandone su equipo
@login_required
def salir_equipo(request):

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related("equipo")
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )

    if jugador.equipo is None:

        messages.info(
            request,
            "Actualmente no perteneces a un equipo.",
        )

        return redirect(
            "torneos:mi_equipo"
        )

    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:mi_equipo"
        )

    equipo = jugador.equipo

    inscripcion_activa = (
        Inscripcion.objects
        .filter(
            equipo=equipo,
            estado__in=[
                "pendiente",
                "aprobada",
            ],
        )
        .exclude(
            torneo__estado="finalizado",
        )
        .select_related("torneo")
        .first()
    )

    if inscripcion_activa:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No puedes salir del equipo porque "
                f"{equipo.nombre} tiene una inscripción "
                "activa en el torneo "
                f"{inscripcion_activa.torneo.nombre}."
            ),
        )

        return redirect(
            "torneos:mi_equipo"
        )

    jugador.equipo = None

    jugador.save(
        update_fields=["equipo"]
    )

    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            f"Has salido del equipo "
            f"{equipo.nombre} correctamente."
        ),
    )

    return redirect(
        "torneos:mi_equipo"
    )

# Gestiona el registro de una nueva cuenta de jugador
def registro_jugador(request):

    if request.user.is_authenticated:

        return redirect(
            "torneos:dashboard"
        )

    # Procesa la información enviada por el formulario
    if request.method == "POST":

        # Prepara el formulario de registro del jugador
        form = RegistroJugadorForm(
            request.POST
        )

        if form.is_valid():

            form.save()

            # Informa al usuario que la operación se completó correctamente
            messages.success(
                request,
                (
                    "Tu cuenta fue creada "
                    "correctamente. Ya puedes "
                    "iniciar sesión."
                ),
            )

            return redirect(
                "torneos:login"
            )

    else:

        # Prepara el formulario de registro del jugador
        form = RegistroJugadorForm()

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "form": form,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/registro.html",
        contexto,
    )

# Permite modificar la información del perfil del jugador
@login_required
def editar_perfil(request):

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related("usuario")
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )

    # Procesa la información enviada por el formulario
    if request.method == "POST":

        # Prepara el formulario para editar el perfil
        form = EditarPerfilJugadorForm(
            request.POST,
            instance=jugador,
            usuario=request.user,
        )

        if form.is_valid():

            form.save()

            # Informa al usuario que la operación se completó correctamente
            messages.success(
                request,
                (
                    "Tu perfil fue actualizado "
                    "correctamente."
                ),
            )

            return redirect(
                "torneos:mi_perfil"
            )

    else:

        # Prepara el formulario para editar el perfil
        form = EditarPerfilJugadorForm(
            instance=jugador,
            usuario=request.user,
        )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "form": form,
        "jugador": jugador,
    }

    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/editar_perfil.html",
        contexto,
    )

# Gestiona la cancelación de una inscripción
@login_required
def cancelar_inscripcion(request, torneo_id):

    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )

    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    if torneo.estado != "inscripciones_abiertas":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No puedes cancelar la inscripción "
                "porque las inscripciones del torneo "
                "están cerradas."
            ),
        )

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    # Obtiene el jugador relacionado con la operación
    jugador = (
        Jugador.objects
        .filter(usuario=request.user)
        .select_related("equipo")
        .first()
    )

    if jugador is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta cuenta no tiene un perfil "
                "de jugador asociado."
            ),
        )

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    if torneo.tipo_participacion == "individual":

        inscripcion = (
            Inscripcion.objects
            .filter(
                torneo=torneo,
                jugador=jugador,
            )
            .first()
        )

    else:

        if jugador.equipo is None:

            inscripcion = None

        else:

            inscripcion = (
                Inscripcion.objects
                .filter(
                    torneo=torneo,
                    equipo=jugador.equipo,
                )
                .first()
            )

    if inscripcion is None:

        messages.info(
            request,
            (
                "No tienes una inscripción "
                "registrada en este torneo."
            ),
        )

        return redirect(
            "torneos:detalle_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    inscripcion.delete()

    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            "La inscripción fue cancelada "
            "correctamente."
        ),
    )

    return redirect(
        "torneos:detalle_torneo",
        torneo_id=torneo.id_torneo_pk,
    )

# Muestra el panel administrativo de torneos
@login_required
def administracion_torneos(
    request
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "acceder a esta sección."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene los torneos correspondientes
    torneos = (
        Torneo.objects
        .select_related(
            "videojuego",
            "organizador",
        )
        .order_by(
            "-fecha_inicio"
        )
    )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "torneos": torneos,
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "administracion_torneos.html"
        ),
        context,
    )

# Permite al administrador crear un torneo
@login_required
def crear_torneo_administracion(
    request
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "crear torneos."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Procesa la información enviada por el formulario
    if request.method == "POST":

        form = (
            TorneoAdministracionForm(
                request.POST
            )
        )


        if form.is_valid():

            torneo = form.save(
                commit=False
            )

            torneo.organizador = (
                request.user
            )

            torneo.estado = (
                "borrador"
            )

            torneo.save()


            # Informa al usuario que la operación se completó correctamente
            messages.success(
                request,
                (
                    "El torneo fue creado "
                    "correctamente."
                ),
            )


            return redirect(
                "torneos:"
                "administracion_torneos"
            )


    else:

        form = (
            TorneoAdministracionForm()
        )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "form": form,
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "crear_torneo_administracion.html"
        ),
        context,
    )

# Permite al administrador editar un torneo
@login_required
def editar_torneo_administracion(
    request,
    torneo_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "editar torneos."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    if torneo.estado not in [
        "borrador",
        "inscripciones_abiertas",
    ]:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Este torneo ya no puede "
                "editarse porque está en curso, "
                "finalizado o cancelado."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    # Procesa la información enviada por el formulario
    if request.method == "POST":

        # Prepara el formulario utilizado para administrar el torneo
        form = TorneoAdministracionForm(
            request.POST,
            instance=torneo,
        )


        if form.is_valid():

            form.save()


            # Informa al usuario que la operación se completó correctamente
            messages.success(
                request,
                (
                    "El torneo fue actualizado "
                    "correctamente."
                ),
            )


            return redirect(
                "torneos:administrar_torneo",
                torneo_id=torneo.id_torneo_pk,
            )


    else:

        # Prepara el formulario utilizado para administrar el torneo
        form = TorneoAdministracionForm(
            instance=torneo
        )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "form": form,
        "torneo": torneo,
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "editar_torneo_administracion.html"
        ),
        context,
    )

# Abre el periodo de inscripciones de un torneo
@login_required
def abrir_inscripciones_torneo(
    request,
    torneo_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "administrar torneos."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if torneo.estado != "borrador":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Solo los torneos en estado "
                "borrador pueden abrir "
                "inscripciones."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    torneo.estado = (
        "inscripciones_abiertas"
    )

    torneo.save(
        update_fields=[
            "estado",
        ]
    )


    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            "Las inscripciones del torneo "
            "fueron abiertas correctamente."
        ),
    )


    return redirect(
        "torneos:administrar_torneo",
        torneo_id=torneo.id_torneo_pk,
    )

# Valida e inicia un torneo
@login_required
def iniciar_torneo(
    request,
    torneo_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "iniciar torneos."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if (
        torneo.estado
        != "inscripciones_abiertas"
    ):

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Solo se puede iniciar un torneo "
                "que tenga las inscripciones "
                "abiertas."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    inscripciones_pendientes = (
        Inscripcion.objects
        .filter(
            torneo=torneo,
            estado="pendiente",
        )
        .count()
    )


    if inscripciones_pendientes > 0:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No puedes iniciar el torneo "
                "mientras existan inscripciones "
                "pendientes por procesar."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    participantes_aprobados = (
        Inscripcion.objects
        .filter(
            torneo=torneo,
            estado="aprobada",
        )
        .count()
    )


    if participantes_aprobados < 4:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Se necesitan al menos "
                "4 participantes aprobados "
                "para iniciar el torneo."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    torneo.estado = "en_curso"

    torneo.save(
        update_fields=[
            "estado",
        ]
    )


    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            "El torneo fue iniciado "
            "correctamente. Las inscripciones "
            "han quedado cerradas."
        ),
    )


    return redirect(
        "torneos:administrar_torneo",
        torneo_id=torneo.id_torneo_pk,
    )

# Muestra las inscripciones de un torneo para su administración
@login_required
def administrar_inscripciones_torneo(
    request,
    torneo_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "administrar inscripciones."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    # Obtiene las inscripciones correspondientes
    inscripciones = (
        Inscripcion.objects
        .filter(
            torneo=torneo
        )
        .select_related(
            "jugador",
            "equipo",
        )
        .order_by(
            "id_inscripcion_pk"
        )
    )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "torneo": torneo,
        "inscripciones": inscripciones,
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "administrar_inscripciones_torneo.html"
        ),
        context,
    )

# Aprueba una solicitud de inscripción
@login_required
def aprobar_inscripcion_torneo(
    request,
    torneo_id,
    inscripcion_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "aprobar inscripciones."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    # Obtiene la inscripción solicitada
    inscripcion = get_object_or_404(
        Inscripcion,
        id_inscripcion_pk=inscripcion_id,
        torneo=torneo,
    )


    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:"
            "administrar_inscripciones_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if (
        torneo.estado
        != "inscripciones_abiertas"
    ):

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Solo se pueden aprobar "
                "inscripciones mientras las "
                "inscripciones estén abiertas."
            ),
        )

        return redirect(
            "torneos:"
            "administrar_inscripciones_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if inscripcion.estado != "pendiente":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta inscripción ya fue "
                "procesada."
            ),
        )

        return redirect(
            "torneos:"
            "administrar_inscripciones_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    cantidad_aprobadas = (
        Inscripcion.objects
        .filter(
            torneo=torneo,
            estado="aprobada",
        )
        .count()
    )


    if (
        cantidad_aprobadas
        >= torneo.max_participantes
    ):

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No se puede aprobar la "
                "inscripción porque el torneo "
                "ya alcanzó su cupo máximo."
            ),
        )

        return redirect(
            "torneos:"
            "administrar_inscripciones_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    inscripcion.estado = "aprobada"

    inscripcion.save(
        update_fields=[
            "estado",
        ]
    )


    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            "La inscripción fue aprobada "
            "correctamente."
        ),
    )


    return redirect(
        "torneos:"
        "administrar_inscripciones_torneo",
        torneo_id=torneo.id_torneo_pk,
    )

# Rechaza una solicitud de inscripción
@login_required
def rechazar_inscripcion_torneo(
    request,
    torneo_id,
    inscripcion_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "rechazar inscripciones."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    # Obtiene la inscripción solicitada
    inscripcion = get_object_or_404(
        Inscripcion,
        id_inscripcion_pk=inscripcion_id,
        torneo=torneo,
    )


    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:"
            "administrar_inscripciones_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if (
        torneo.estado
        != "inscripciones_abiertas"
    ):

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Solo se pueden procesar "
                "inscripciones mientras las "
                "inscripciones estén abiertas."
            ),
        )

        return redirect(
            "torneos:"
            "administrar_inscripciones_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if inscripcion.estado != "pendiente":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta inscripción ya fue "
                "procesada."
            ),
        )

        return redirect(
            "torneos:"
            "administrar_inscripciones_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    inscripcion.estado = "cancelada"

    inscripcion.save(
        update_fields=[
            "estado",
        ]
    )


    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            "La inscripción fue rechazada "
            "correctamente."
        ),
    )


    return redirect(
        "torneos:"
        "administrar_inscripciones_torneo",
        torneo_id=torneo.id_torneo_pk,
    )

# Muestra las opciones administrativas de un torneo
@login_required
def administrar_torneo(
    request,
    torneo_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "administrar torneos."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo.objects.select_related(
            "videojuego",
            "organizador",
        ),
        id_torneo_pk=torneo_id,
    )


    # Obtiene las inscripciones correspondientes
    inscripciones = (
        Inscripcion.objects
        .filter(
            torneo=torneo
        )
        .order_by(
            "id_inscripcion_pk"
        )
    )


    cantidad_inscripciones = (
        inscripciones.count()
    )


    cantidad_aprobadas = (
        inscripciones
        .filter(
            estado="aprobada"
        )
        .count()
    )


    # Obtiene el bracket relacionado con el torneo
    bracket = (
        Bracket.objects
        .filter(
            torneo=torneo
        )
        .first()
    )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "torneo": torneo,

        "inscripciones": (
            inscripciones
        ),

        "cantidad_inscripciones": (
            cantidad_inscripciones
        ),

        "cantidad_aprobadas": (
            cantidad_aprobadas
        ),

        "bracket": bracket,
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "administrar_torneo.html"
        ),
        context,
    )

# Gestiona la generación del bracket de un torneo
@login_required
def generar_bracket_torneo(
    request,
    torneo_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "generar brackets."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    if torneo.estado != "en_curso":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "El torneo debe estar en curso "
                "antes de generar el bracket."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    bracket_existente = (
        Bracket.objects
        .filter(
            torneo=torneo
        )
        .first()
    )


    if bracket_existente:

        messages.info(
            request,
            (
                "Este torneo ya tiene "
                "un bracket generado."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    participantes_aprobados = (
        Inscripcion.objects
        .filter(
            torneo=torneo,
            estado="aprobada",
        )
        .count()
    )


    if participantes_aprobados < 4:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Se necesitan al menos "
                "4 participantes aprobados "
                "para generar el bracket."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    # Procesa la información enviada por el formulario
    if request.method == "POST":

        tipo = request.POST.get(
            "tipo"
        )

        mejor_de_valor = (
            request.POST.get(
                "mejor_de"
            )
        )


        if tipo not in [
            "eliminacion_simple",
            "eliminacion_doble",
        ]:

            # Informa al usuario sobre el error encontrado
            messages.error(
                request,
                (
                    "Selecciona un tipo de "
                    "bracket válido."
                ),
            )

            return redirect(
                "torneos:generar_bracket_torneo",
                torneo_id=torneo.id_torneo_pk,
            )


        try:

            mejor_de = int(
                mejor_de_valor
            )

        except (
            TypeError,
            ValueError,
        ):

            mejor_de = None


        if mejor_de not in [
            1,
            3,
            5,
        ]:

            # Informa al usuario sobre el error encontrado
            messages.error(
                request,
                (
                    "Selecciona un formato "
                    "de serie válido."
                ),
            )

            return redirect(
                "torneos:generar_bracket_torneo",
                torneo_id=torneo.id_torneo_pk,
            )


        if (
            tipo
            == "eliminacion_doble"
            and participantes_aprobados
            not in [4, 8]
        ):

            # Informa al usuario sobre el error encontrado
            messages.error(
                request,
                (
                    "La eliminación doble "
                    "actualmente requiere "
                    "4 u 8 participantes "
                    "aprobados."
                ),
            )

            return redirect(
                "torneos:generar_bracket_torneo",
                torneo_id=torneo.id_torneo_pk,
            )


        try:

            # Ejecuta los cambios dentro de una transacción
            with transaction.atomic():

                bracket = Bracket(
                    torneo=torneo,
                    tipo=tipo,
                    mejor_de=mejor_de,
                )

                bracket.full_clean()

                bracket.save()


                if (
                    tipo
                    == "eliminacion_simple"
                ):

                    generar_bracket_eliminacion_simple(
                        bracket
                    )

                else:

                    generar_bracket_eliminacion_doble(
                        bracket
                    )


        except ValidationError as error:

            mensajes_error = []

            if hasattr(
                error,
                "message_dict",
            ):

                for lista_mensajes in (
                    error.message_dict.values()
                ):

                    mensajes_error.extend(
                        lista_mensajes
                    )

            else:

                mensajes_error.extend(
                    error.messages
                )


            # Informa al usuario sobre el error encontrado
            messages.error(
                request,
                " ".join(
                    mensajes_error
                ),
            )

            return redirect(
                "torneos:generar_bracket_torneo",
                torneo_id=torneo.id_torneo_pk,
            )


        # Informa al usuario que la operación se completó correctamente
        messages.success(
            request,
            (
                "El bracket fue generado "
                "correctamente."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "torneo": torneo,
        "participantes_aprobados": (
            participantes_aprobados
        ),
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "generar_bracket_torneo.html"
        ),
        context,
    )

# Determina si una serie ya tiene un ganador
def _serie_esta_decidida(
    partida,
):

    victorias_necesarias = (
        partida.bracket.mejor_de // 2
    ) + 1


    resultados_serie = (
        Resultado.objects
        .filter(
            partida__bracket=partida.bracket,
            partida__seccion_bracket=(
                partida.seccion_bracket
            ),
            partida__numero=partida.numero,
        )
        .select_related(
            "partida"
        )
    )


    victorias_participante_1 = 0
    victorias_participante_2 = 0


    for resultado in resultados_serie:

        if (
            resultado.marcador_participante1
            >
            resultado.marcador_participante2
        ):

            victorias_participante_1 += 1

        else:

            victorias_participante_2 += 1


    return (
        victorias_participante_1
        >= victorias_necesarias
        or
        victorias_participante_2
        >= victorias_necesarias
    )

# Verifica que los juegos anteriores de una serie estén completados
def _juegos_anteriores_completados(
    partida,
):

    juegos_anteriores = (
        Partida.objects
        .filter(
            bracket=partida.bracket,
            seccion_bracket=(
                partida.seccion_bracket
            ),
            numero=partida.numero,
            ronda__lt=partida.ronda,
        )
        .count()
    )


    resultados_anteriores = (
        Resultado.objects
        .filter(
            partida__bracket=(
                partida.bracket
            ),
            partida__seccion_bracket=(
                partida.seccion_bracket
            ),
            partida__numero=(
                partida.numero
            ),
            partida__ronda__lt=(
                partida.ronda
            ),
        )
        .count()
    )


    return (
        juegos_anteriores
        == resultados_anteriores
    )

# Muestra y organiza los resultados de un torneo
@login_required
def administrar_resultados_torneo(
    request,
    torneo_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "administrar resultados."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    # Obtiene el bracket relacionado con el torneo
    bracket = (
        Bracket.objects
        .filter(
            torneo=torneo
        )
        .first()
    )


    if bracket is None:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Este torneo todavía no tiene "
                "un bracket generado."
            ),
        )

        return redirect(
            "torneos:administrar_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    # Obtiene las partidas correspondientes
    partidas = (
        Partida.objects
        .filter(
            bracket=bracket
        )
        .order_by(
            "seccion_bracket",
            "numero",
            "ronda",
        )
    )


    filas_partidas = []


    for partida in partidas:

        if (
            torneo.tipo_participacion
            == "individual"
        ):

            participaciones = list(
                ParticipacionPartida.objects
                .filter(
                    partida=partida
                )
                .select_related(
                    "jugador"
                )
                .order_by(
                    "posicion"
                )
            )

            participante_1 = (
                participaciones[0].jugador.alias
                if len(participaciones) >= 1
                else "Por definir"
            )

            participante_2 = (
                participaciones[1].jugador.alias
                if len(participaciones) >= 2
                else "Por definir"
            )

        else:

            participaciones = list(
                ParticipacionEquipoPartida.objects
                .filter(
                    partida=partida
                )
                .select_related(
                    "equipo"
                )
                .order_by(
                    "posicion"
                )
            )

            participante_1 = (
                participaciones[0].equipo.nombre
                if len(participaciones) >= 1
                else "Por definir"
            )

            participante_2 = (
                participaciones[1].equipo.nombre
                if len(participaciones) >= 2
                else "Por definir"
            )


        resultado = (
            Resultado.objects
            .filter(
                partida=partida
            )
            .first()
        )


        serie_decidida = (
            _serie_esta_decidida(
                partida
            )
        )


        juegos_anteriores_completados = (
            _juegos_anteriores_completados(
                partida
            )
        )


        puede_registrar = (
            len(participaciones) == 2
            and resultado is None
            and torneo.estado == "en_curso"
            and not serie_decidida
            and juegos_anteriores_completados
        )


        filas_partidas.append(
            {
                "partida": partida,
                "participante_1": participante_1,
                "participante_2": participante_2,
                "resultado": resultado,
                "puede_registrar": puede_registrar,
                "serie_decidida": serie_decidida,
                "juegos_anteriores_completados": (
                    juegos_anteriores_completados
                ),
            }
        )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "torneo": torneo,
        "bracket": bracket,
        "filas_partidas": filas_partidas,
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "administrar_resultados_torneo.html"
        ),
        context,
    )

# Registra y procesa el resultado de una partida
@login_required
def registrar_resultado_partida(
    request,
    torneo_id,
    partida_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para "
                "registrar resultados."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Obtiene el torneo solicitado
    torneo = get_object_or_404(
        Torneo,
        id_torneo_pk=torneo_id,
    )


    # Obtiene la partida solicitada
    partida = get_object_or_404(
        Partida.objects.select_related(
            "bracket"
        ),
        id_partida_pk=partida_id,
        bracket__torneo=torneo,
    )


    if torneo.estado != "en_curso":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Solo se pueden registrar "
                "resultados mientras el torneo "
                "esté en curso."
            ),
        )

        return redirect(
            "torneos:administrar_resultados_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if Resultado.objects.filter(
        partida=partida
    ).exists():

        messages.info(
            request,
            (
                "Esta partida ya tiene "
                "un resultado registrado."
            ),
        )

        return redirect(
            "torneos:administrar_resultados_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    if _serie_esta_decidida(
        partida
    ):

        messages.info(
            request,
            (
                "Esta serie ya fue decidida. "
                "No es necesario registrar "
                "más juegos."
            ),
        )

        return redirect(
            "torneos:"
            "administrar_resultados_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    if not _juegos_anteriores_completados(
        partida
    ):

        messages.info(
            request,
            (
                "Debes registrar primero "
                "los juegos anteriores "
                "de esta serie."
            ),
        )

        return redirect(
            "torneos:"
            "administrar_resultados_torneo",
            torneo_id=torneo.id_torneo_pk,
        )

    if (
        torneo.tipo_participacion
        == "individual"
    ):

        participaciones = list(
            ParticipacionPartida.objects
            .filter(
                partida=partida
            )
            .select_related(
                "jugador"
            )
            .order_by(
                "posicion"
            )
        )

        participante_1 = (
            participaciones[0].jugador.alias
            if len(participaciones) >= 1
            else None
        )

        participante_2 = (
            participaciones[1].jugador.alias
            if len(participaciones) >= 2
            else None
        )


    else:

        participaciones = list(
            ParticipacionEquipoPartida.objects
            .filter(
                partida=partida
            )
            .select_related(
                "equipo"
            )
            .order_by(
                "posicion"
            )
        )

        participante_1 = (
            participaciones[0].equipo.nombre
            if len(participaciones) >= 1
            else None
        )

        participante_2 = (
            participaciones[1].equipo.nombre
            if len(participaciones) >= 2
            else None
        )


    if len(participaciones) != 2:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Esta partida todavía no tiene "
                "dos participantes definidos."
            ),
        )

        return redirect(
            "torneos:administrar_resultados_torneo",
            torneo_id=torneo.id_torneo_pk,
        )


    # Procesa la información enviada por el formulario
    if request.method == "POST":

        marcador_1 = request.POST.get(
            "marcador_participante1"
        )

        marcador_2 = request.POST.get(
            "marcador_participante2"
        )


        try:

            marcador_1 = int(
                marcador_1
            )

            marcador_2 = int(
                marcador_2
            )

        except (
            TypeError,
            ValueError,
        ):

            # Informa al usuario sobre el error encontrado
            messages.error(
                request,
                (
                    "Los marcadores deben ser "
                    "números enteros."
                ),
            )

        else:

            if (
                marcador_1 < 0
                or marcador_2 < 0
            ):

                # Informa al usuario sobre el error encontrado
                messages.error(
                    request,
                    (
                        "Los marcadores no pueden "
                        "ser negativos."
                    ),
                )

            elif marcador_1 == marcador_2:

                # Informa al usuario sobre el error encontrado
                messages.error(
                    request,
                    (
                        "La partida no puede "
                        "terminar empatada."
                    ),
                )

            else:

                resultado = Resultado(
                    partida=partida,
                    marcador_participante1=marcador_1,
                    marcador_participante2=marcador_2,
                )


                try:

                    # Ejecuta los cambios dentro de una transacción
                    with transaction.atomic():

                        resultado.full_clean()

                        resultado.save()


                except ValidationError as error:

                    mensajes_error = []

                    if hasattr(
                        error,
                        "message_dict",
                    ):

                        for lista_mensajes in (
                            error.message_dict.values()
                        ):

                            mensajes_error.extend(
                                lista_mensajes
                            )

                    else:

                        mensajes_error.extend(
                            error.messages
                        )


                    # Informa al usuario sobre el error encontrado
                    messages.error(
                        request,
                        " ".join(
                            mensajes_error
                        ),
                    )


                else:

                    # Informa al usuario que la operación se completó correctamente
                    messages.success(
                        request,
                        (
                            "El resultado fue "
                            "registrado correctamente."
                        ),
                    )

                    return redirect(
                        "torneos:"
                        "administrar_resultados_torneo",
                        torneo_id=torneo.id_torneo_pk,
                    )


    # Prepara los datos que se mostrarán en la interfaz
    context = {
        "torneo": torneo,
        "partida": partida,
        "participante_1": participante_1,
        "participante_2": participante_2,
    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        (
            "torneos/"
            "registrar_resultado_partida.html"
        ),
        context,
    )

# Prepara la administración y evaluación del módulo de inteligencia artificial
@login_required
def administracion_ia(request):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para acceder "
                "a la administración de IA."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    resultado_comparacion = None


    # Procesa la información enviada por el formulario
    if request.method == "POST":

        tipo_participacion = (
            request.POST.get(
                "tipo_participacion"
            )
        )

        if tipo_participacion not in (
            "individual",
            "equipos",
        ):

            # Informa al usuario sobre el error encontrado
            messages.error(
                request,
                (
                    "El tipo de participación "
                    "seleccionado no es válido."
                ),
            )

        else:

            resultado = (
                entrenar_y_comparar_modelos(
                    tipo_participacion
                )
            )

            if (
                resultado.get("estado")
                == "entrenado"
            ):

                resultado_comparacion = (
                    resultado
                )

                # Informa al usuario que la operación se completó correctamente
                messages.success(
                    request,
                    (
                        "Los modelos fueron "
                        "entrenados y comparados "
                        "correctamente."
                    ),
                )

            elif (
                resultado.get("estado")
                == "datos_insuficientes"
            ):

                # Muestra una advertencia al usuario
                messages.warning(
                    request,
                    (
                        "No existen suficientes "
                        "datos históricos para "
                        "entrenar los modelos. "
                        f"Hay {resultado['muestras']} "
                        "muestras y se requieren "
                        f"{resultado['minimo']}."
                    ),
                )

            elif (
                resultado.get("estado")
                == "datos_insuficientes_clases"
            ):

                # Muestra una advertencia al usuario
                messages.warning(
                    request,
                    (
                        "Existen datos históricos, "
                        "pero la distribución de "
                        "resultados todavía no es "
                        "suficiente para evaluar "
                        "correctamente los modelos."
                    ),
                )


    dataset_individual = (
        construir_dataset_historico(
            "individual"
        )
    )

    dataset_equipos = (
        construir_dataset_historico(
            "equipos"
        )
    )


    paquete_individual = (
        seleccionar_mejor_modelo_guardado(
            "individual"
        )
    )

    paquete_equipos = (
        seleccionar_mejor_modelo_guardado(
            "equipos"
        )
    )

    enfrentamientos_pendientes = []

    series_procesadas = set()

    partidas_en_curso = (
        Partida.objects
        .filter(
            bracket__torneo__estado="en_curso",
        )
        .exclude(
            estado="cancelada",
        )
        .select_related(
            "bracket",
            "bracket__torneo",
        )
        .order_by(
            "bracket_id",
            "numero",
            "ronda",
        )
    )


    for partida in partidas_en_curso:

        clave_serie = (
            partida.bracket_id,
            partida.numero,
        )

        if clave_serie in series_procesadas:
            continue


        if Resultado.objects.filter(
            partida=partida
        ).exists():
            continue


        torneo = partida.bracket.torneo


        if (
            torneo.tipo_participacion
            == "individual"
        ):

            participaciones = list(
                ParticipacionPartida.objects
                .filter(
                    partida=partida
                )
                .select_related(
                    "jugador"
                )
                .order_by(
                    "posicion"
                )
            )

            if len(participaciones) != 2:
                continue

            participante1 = (
                participaciones[0]
                .jugador.alias
            )

            participante2 = (
                participaciones[1]
                .jugador.alias
            )

        else:

            participaciones = list(
                ParticipacionEquipoPartida.objects
                .filter(
                    partida=partida
                )
                .select_related(
                    "equipo"
                )
                .order_by(
                    "posicion"
                )
            )

            if len(participaciones) != 2:
                continue

            participante1 = (
                participaciones[0]
                .equipo.nombre
            )

            participante2 = (
                participaciones[1]
                .equipo.nombre
            )


        prediccion = (
            Prediccion.objects
            .filter(
                partida=partida
            )
            .first()
        )


        enfrentamientos_pendientes.append(
            {
                "partida": partida,
                "torneo": torneo,
                "tipo": (
                    torneo.tipo_participacion
                ),
                "numero_serie": (
                    partida.numero
                ),
                "ronda": (
                    partida.ronda
                ),
                "participante1": (
                    participante1
                ),
                "participante2": (
                    participante2
                ),
                "prediccion": (
                    prediccion
                ),
            }
        )

        series_procesadas.add(
            clave_serie
        )


    # Prepara la información de un modelo para mostrarla en la interfaz
    def preparar_modelo(
        paquete
    ):

        if not paquete:
            return None


        metricas = (
            paquete.get("metricas")
            or {}
        )

        nombre = (
            paquete.get("nombre")
            or paquete.get("modelo")
        )

        es_baseline = paquete.get(
            "es_baseline",
            False,
        )

        muestras_prueba = paquete.get(
            "muestras_prueba",
            0,
        )

        clase_0_prueba = paquete.get(
            "clase_0_prueba",
            0,
        )

        clase_1_prueba = paquete.get(
            "clase_1_prueba",
            0,
        )


        desbalance_clases = False

        if muestras_prueba > 0:

            proporcion_clase_menor = (
                min(
                    clase_0_prueba,
                    clase_1_prueba,
                )
                / muestras_prueba
            )

            desbalance_clases = (
                proporcion_clase_menor
                < 0.25
            )


        return {
            "nombre": nombre,

            "es_baseline": (
                es_baseline
            ),

            "tipo_modelo": (
                "Baseline estadístico"
                if es_baseline
                else "Machine Learning"
            ),

            "exactitud": (
                metricas.get(
                    "exactitud",
                    0,
                )
                * 100
            ),

            "precision": (
                metricas.get(
                    "precision",
                    0,
                )
                * 100
            ),

            "recall": (
                metricas.get(
                    "recall",
                    0,
                )
                * 100
            ),

            "f1": (
                metricas.get(
                    "f1",
                    0,
                )
                * 100
            ),

            "brier": metricas.get(
                "brier"
            ),

            "log_loss": metricas.get(
                "log_loss"
            ),

            "muestras_prueba": (
                muestras_prueba
            ),

            "clase_0_prueba": (
                clase_0_prueba
            ),

            "clase_1_prueba": (
                clase_1_prueba
            ),

            "f1_cero": (
                metricas.get(
                    "f1",
                    0,
                )
                == 0
            ),

            "desbalance_clases": (
                desbalance_clases
            ),

            "matriz_confusion": (
                metricas.get(
                    "matriz_confusion"
                )
            ),
        }


    # Prepara la comparación de resultados entre modelos predictivos
    def preparar_comparacion(
        resultado
    ):

        if not resultado:
            return None


        if (
            resultado.get("estado")
            != "entrenado"
        ):
            return None


        mejor = seleccionar_mejor_modelo(
            resultado
        )


        if mejor:

            mejor = dict(
                mejor
            )

            mejor[
                "muestras_prueba"
            ] = resultado.get(
                "muestras_prueba",
                0,
            )

            mejor[
                "clase_0_prueba"
            ] = resultado.get(
                "clase_0_prueba",
                0,
            )

            mejor[
                "clase_1_prueba"
            ] = resultado.get(
                "clase_1_prueba",
                0,
            )


        baseline = dict(
            resultado[
                "baseline_estadistico"
            ]
        )

        baseline[
            "es_baseline"
        ] = True

        baseline[
            "muestras_prueba"
        ] = resultado.get(
            "muestras_prueba",
            0,
        )

        baseline[
            "clase_0_prueba"
        ] = resultado.get(
            "clase_0_prueba",
            0,
        )

        baseline[
            "clase_1_prueba"
        ] = resultado.get(
            "clase_1_prueba",
            0,
        )


        regresion = dict(
            resultado[
                "regresion_logistica"
            ]
        )

        regresion[
            "es_baseline"
        ] = False

        regresion[
            "muestras_prueba"
        ] = resultado.get(
            "muestras_prueba",
            0,
        )

        regresion[
            "clase_0_prueba"
        ] = resultado.get(
            "clase_0_prueba",
            0,
        )

        regresion[
            "clase_1_prueba"
        ] = resultado.get(
            "clase_1_prueba",
            0,
        )


        random_forest = dict(
            resultado[
                "random_forest"
            ]
        )

        random_forest[
            "es_baseline"
        ] = False

        random_forest[
            "muestras_prueba"
        ] = resultado.get(
            "muestras_prueba",
            0,
        )

        random_forest[
            "clase_0_prueba"
        ] = resultado.get(
            "clase_0_prueba",
            0,
        )

        random_forest[
            "clase_1_prueba"
        ] = resultado.get(
            "clase_1_prueba",
            0,
        )


        return {
            "tipo": resultado.get(
                "tipo"
            ),

            "muestras": resultado.get(
                "muestras",
                0,
            ),

            "muestras_entrenamiento": (
                resultado.get(
                    "muestras_entrenamiento",
                    0,
                )
            ),

            "muestras_prueba": (
                resultado.get(
                    "muestras_prueba",
                    0,
                )
            ),

            "clase_0_prueba": (
                resultado.get(
                    "clase_0_prueba",
                    0,
                )
            ),

            "clase_1_prueba": (
                resultado.get(
                    "clase_1_prueba",
                    0,
                )
            ),

            "baseline": preparar_modelo(
                baseline
            ),

            "regresion_logistica": (
                preparar_modelo(
                    regresion
                )
            ),

            "random_forest": (
                preparar_modelo(
                    random_forest
                )
            ),

            "mejor_modelo": (
                preparar_modelo(
                    mejor
                )
                if mejor
                else None
            ),
        }

    predicciones_evaluadas = 0
    aciertos_predicciones = 0

    rendimiento_por_modelo = {}


    # Obtiene las predicciones correspondientes
    predicciones = (
        Prediccion.objects
        .select_related(
            "partida",
            "partida__bracket",
            "partida__bracket__torneo",
        )
        .all()
    )


    for prediccion in predicciones:

        resultado = (
            Resultado.objects
            .filter(
                partida=prediccion.partida
            )
            .first()
        )

        if not resultado:
            continue

        if (
            prediccion.fecha_prediccion
            >= resultado.fecha_registro
        ):
            continue

        probabilidad_1 = float(
            prediccion.probabilidad_participante1
        )

        probabilidad_2 = float(
            prediccion.probabilidad_participante2
        )


        if probabilidad_1 == probabilidad_2:
            continue


        prediccion_participante1 = (
            probabilidad_1
            > probabilidad_2
        )


        ganador_real_participante1 = (
            resultado.marcador_participante1
            > resultado.marcador_participante2
        )


        acierto = (
            prediccion_participante1
            == ganador_real_participante1
        )


        predicciones_evaluadas += 1

        if acierto:
            aciertos_predicciones += 1


        nombre_modelo = (
            prediccion.modelo_utilizado
            or "Modelo no identificado"
        )


        if (
            nombre_modelo
            not in rendimiento_por_modelo
        ):

            rendimiento_por_modelo[
                nombre_modelo
            ] = {
                "modelo": nombre_modelo,
                "evaluadas": 0,
                "aciertos": 0,
            }


        rendimiento_por_modelo[
            nombre_modelo
        ]["evaluadas"] += 1


        if acierto:

            rendimiento_por_modelo[
                nombre_modelo
            ]["aciertos"] += 1

    if predicciones_evaluadas > 0:

        exactitud_historica = (
            aciertos_predicciones
            / predicciones_evaluadas
            * 100
        )

    else:

        exactitud_historica = 0

    rendimiento_modelos = []


    for datos_modelo in (
        rendimiento_por_modelo.values()
    ):

        evaluadas = (
            datos_modelo["evaluadas"]
        )

        aciertos = (
            datos_modelo["aciertos"]
        )


        if evaluadas > 0:

            exactitud = (
                aciertos
                / evaluadas
                * 100
            )

        else:

            exactitud = 0


        rendimiento_modelos.append(
            {
                "modelo": (
                    datos_modelo["modelo"]
                ),
                "evaluadas": evaluadas,
                "aciertos": aciertos,
                "exactitud": exactitud,
            }
        )


    rendimiento_modelos.sort(
        key=lambda elemento: (
            -elemento["evaluadas"],
            elemento["modelo"],
        )
    )

    # Prepara los datos que se mostrarán en la interfaz
    contexto = {
        "minimo_muestras": (
            MINIMO_MUESTRAS
        ),

        "muestras_individual": len(
            dataset_individual
        ),

        "muestras_equipos": len(
            dataset_equipos
        ),

        "modelo_individual": (
            preparar_modelo(
                paquete_individual
            )
        ),

        "modelo_equipos": (
            preparar_modelo(
                paquete_equipos
            )
        ),

        "comparacion": (
            preparar_comparacion(
                resultado_comparacion
            )
        ),

        "enfrentamientos_pendientes": (
            enfrentamientos_pendientes
        ),

        "predicciones_evaluadas": (
            predicciones_evaluadas
        ),

        "aciertos_predicciones": (
            aciertos_predicciones
        ),

        "exactitud_historica": (
            exactitud_historica
        ),

        "rendimiento_modelos": (
            rendimiento_modelos
        ),

    }


    # Muestra la plantilla correspondiente
    return render(
        request,
        "torneos/administracion_ia.html",
        contexto,
    )

# Genera una predicción desde la interfaz administrativa
@login_required
def generar_prediccion_web(
    request,
    partida_id,
):

    # Verifica que el usuario tenga permisos administrativos
    if not request.user.is_staff:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No tienes permisos para generar "
                "predicciones."
            ),
        )

        return redirect(
            "torneos:dashboard"
        )


    # Verifica que la solicitud utilice el método POST
    if request.method != "POST":

        return redirect(
            "torneos:administracion_ia"
        )


    # Obtiene la partida solicitada
    partida = get_object_or_404(
        Partida,
        id_partida_pk=partida_id,
    )

    torneo = partida.bracket.torneo


    if torneo.estado != "en_curso":

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "Solo se pueden generar predicciones "
                "para torneos en curso."
            ),
        )

        return redirect(
            "torneos:administracion_ia"
        )


    if Resultado.objects.filter(
        partida=partida
    ).exists():

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "No se puede generar una predicción "
                "porque esta partida ya tiene "
                "un resultado."
            ),
        )

        return redirect(
            "torneos:administracion_ia"
        )


    if Prediccion.objects.filter(
        partida=partida
    ).exists():

        messages.info(
            request,
            (
                "Esta partida ya tiene una "
                "predicción registrada."
            ),
        )

        return redirect(
            "torneos:administracion_ia"
        )


    if (
        torneo.tipo_participacion
        == "individual"
    ):

        cantidad_participantes = (
            ParticipacionPartida.objects
            .filter(
                partida=partida
            )
            .count()
        )

    else:

        cantidad_participantes = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida=partida
            )
            .count()
        )


    if cantidad_participantes != 2:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            (
                "La partida debe tener exactamente "
                "dos participantes antes de generar "
                "una predicción."
            ),
        )

        return redirect(
            "torneos:administracion_ia"
        )


    try:

        # Genera la predicción correspondiente al enfrentamiento
        prediccion = generar_prediccion(
            partida
        )

    except ValidationError as error:

        # Informa al usuario sobre el error encontrado
        messages.error(
            request,
            " ".join(error.messages),
        )

        return redirect(
            "torneos:administracion_ia"
        )


    # Informa al usuario que la operación se completó correctamente
    messages.success(
        request,
        (
            "Predicción generada correctamente. "
            f"Modelo utilizado: "
            f"{prediccion.modelo_utilizado}."
        ),
    )

    return redirect(
        "torneos:administracion_ia"
    )
