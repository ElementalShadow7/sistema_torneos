import random

from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction

from usuarios.models import Estadistica
from .ml import predecir_con_mejor_modelo

from .models import (
    Bracket,
    Inscripcion,
    Partida,
    ParticipacionPartida,
    ParticipacionEquipoPartida,
    Prediccion,
)


@transaction.atomic
def generar_bracket_eliminacion_simple(bracket):

    torneo = bracket.torneo

    if bracket.tipo != "eliminacion_simple":
        raise ValidationError(
            "Esta función solamente genera brackets "
            "de eliminación simple."
        )

    if Partida.objects.filter(
        bracket=bracket
    ).exists():
        raise ValidationError(
            "Este bracket ya tiene partidas generadas."
        )

    inscripciones = (
        Inscripcion.objects
        .filter(
            torneo=torneo,
            estado="aprobada",
        )
        .order_by("id_inscripcion_pk")
    )

    if torneo.tipo_participacion == "individual":

        participantes = [
            inscripcion.jugador
            for inscripcion in inscripciones
            if inscripcion.jugador_id
        ]

    else:

        participantes = [
            inscripcion.equipo
            for inscripcion in inscripciones
            if inscripcion.equipo_id
        ]

    random.shuffle(participantes)

    cantidad = len(participantes)

    if cantidad < 2:
        raise ValidationError(
            "Se necesitan al menos dos participantes "
            "aprobados para generar el bracket."
        )

    # Determinar la próxima potencia de 2.
    tamano_bracket = 1

    while tamano_bracket < cantidad:
        tamano_bracket *= 2

    cantidad_byes = (
        tamano_bracket - cantidad
    )

    emparejamientos = []

    indice = 0

    for _ in range(cantidad_byes):

        emparejamientos.append(
            (
                participantes[indice],
                None,
            )
        )

        indice += 1

    participantes_restantes = (
        participantes[indice:]
    )

    for indice_restante in range(
        0,
        len(participantes_restantes),
        2
    ):

        emparejamientos.append(
            (
                participantes_restantes[
                    indice_restante
                ],
                participantes_restantes[
                    indice_restante + 1
                ],
            )
        )

    series_por_fase = (
        tamano_bracket // 2
    )

    fase = 1
    numero_partida = 1

    series_con_bye = []

    while series_por_fase >= 1:

        for orden_fase in range(
            1,
            series_por_fase + 1
        ):

            participante1 = None
            participante2 = None
            tiene_bye = False

            if fase == 1:

                participante1, participante2 = (
                    emparejamientos[
                        orden_fase - 1
                    ]
                )

                tiene_bye = (
                    participante2 is None
                )

            primera_ronda_serie = None

            for ronda in range(
                1,
                bracket.mejor_de + 1
            ):

                estado_partida = "pendiente"

                if tiene_bye:
                    estado_partida = "cancelada"

                partida = Partida.objects.create(
                    bracket=bracket,
                    numero=numero_partida,
                    ronda=ronda,
                    fase_bracket=fase,
                    orden_fase=orden_fase,
                    seccion_bracket="principal",
                    estado=estado_partida,
                )

                if primera_ronda_serie is None:
                    primera_ronda_serie = partida

                if fase == 1:

                    if (
                        torneo.tipo_participacion
                        == "individual"
                    ):

                        ParticipacionPartida.objects.create(
                            partida=partida,
                            jugador=participante1,
                            posicion=1,
                            estado=(
                                "clasificado"
                                if tiene_bye
                                else "pendiente"
                            ),
                        )

                        if participante2 is not None:

                            ParticipacionPartida.objects.create(
                                partida=partida,
                                jugador=participante2,
                                posicion=2,
                                estado="pendiente",
                            )

                    else:

                        ParticipacionEquipoPartida.objects.create(
                            partida=partida,
                            equipo=participante1,
                            posicion=1,
                            estado=(
                                "clasificado"
                                if tiene_bye
                                else "pendiente"
                            ),
                        )

                        if participante2 is not None:

                            ParticipacionEquipoPartida.objects.create(
                                partida=partida,
                                equipo=participante2,
                                posicion=2,
                                estado="pendiente",
                            )

            if tiene_bye:

                if (
                    torneo.tipo_participacion
                    == "individual"
                ):
                    ganador_bye = (
                        participante1.id_jugador_pk
                    )

                else:
                    ganador_bye = (
                        participante1.id_equipo_pk
                    )

                series_con_bye.append(
                    (
                        primera_ronda_serie,
                        ganador_bye,
                    )
                )

            numero_partida += 1

        if series_por_fase == 1:
            break

        series_por_fase //= 2
        fase += 1

    for partida_bye, ganador_bye in series_con_bye:

        sincronizar_avance_serie(
            partida_bye,
            ganador_bye
        )

    bracket.estado = "generado"

    bracket.save(
        update_fields=["estado"]
    )

    return Partida.objects.filter(
        bracket=bracket
    ).count()


@transaction.atomic
def generar_bracket_eliminacion_doble(bracket):

    torneo = bracket.torneo

    if bracket.tipo != "eliminacion_doble":
        raise ValidationError(
            "Esta función solamente genera brackets "
            "de eliminación doble."
        )

    if Partida.objects.filter(
        bracket=bracket
    ).exists():
        raise ValidationError(
            "Este bracket ya tiene partidas generadas."
        )

    inscripciones = (
        Inscripcion.objects
        .filter(
            torneo=torneo,
            estado="aprobada",
        )
        .order_by("id_inscripcion_pk")
    )

    if torneo.tipo_participacion == "individual":

        participantes = [
            inscripcion.jugador
            for inscripcion in inscripciones
            if inscripcion.jugador_id
        ]

    else:

        participantes = [
            inscripcion.equipo
            for inscripcion in inscripciones
            if inscripcion.equipo_id
        ]

    cantidad = len(participantes)

    if cantidad not in (4, 8):
        raise ValidationError(
            "La eliminación doble actualmente "
            "requiere exactamente 4 u 8 "
            "participantes aprobados."
        )

    random.shuffle(participantes)

    if cantidad == 4:

        series = [
            {
                "numero": 1,
                "seccion": "winners",
                "fase": 1,
                "orden": 1,
                "participante1": participantes[0],
                "participante2": participantes[1],
            },
            {
                "numero": 2,
                "seccion": "winners",
                "fase": 1,
                "orden": 2,
                "participante1": participantes[2],
                "participante2": participantes[3],
            },
            {
                "numero": 3,
                "seccion": "winners",
                "fase": 2,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
            {
                "numero": 4,
                "seccion": "losers",
                "fase": 1,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
            {
                "numero": 5,
                "seccion": "losers",
                "fase": 2,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
            {
                "numero": 6,
                "seccion": "grand_final",
                "fase": 1,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
            {
                "numero": 7,
                "seccion": "grand_final",
                "fase": 2,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
        ]

    else:

        series = [
            # WINNERS - Primera ronda
            {
                "numero": 1,
                "seccion": "winners",
                "fase": 1,
                "orden": 1,
                "participante1": participantes[0],
                "participante2": participantes[1],
            },
            {
                "numero": 2,
                "seccion": "winners",
                "fase": 1,
                "orden": 2,
                "participante1": participantes[2],
                "participante2": participantes[3],
            },
            {
                "numero": 3,
                "seccion": "winners",
                "fase": 1,
                "orden": 3,
                "participante1": participantes[4],
                "participante2": participantes[5],
            },
            {
                "numero": 4,
                "seccion": "winners",
                "fase": 1,
                "orden": 4,
                "participante1": participantes[6],
                "participante2": participantes[7],
            },

            # WINNERS - Segunda ronda
            {
                "numero": 5,
                "seccion": "winners",
                "fase": 2,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
            {
                "numero": 6,
                "seccion": "winners",
                "fase": 2,
                "orden": 2,
                "participante1": None,
                "participante2": None,
            },

            # WINNERS FINAL
            {
                "numero": 7,
                "seccion": "winners",
                "fase": 3,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },

            # LOSERS - Primera ronda
            {
                "numero": 8,
                "seccion": "losers",
                "fase": 1,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
            {
                "numero": 9,
                "seccion": "losers",
                "fase": 1,
                "orden": 2,
                "participante1": None,
                "participante2": None,
            },

            # LOSERS - Segunda ronda
            {
                "numero": 10,
                "seccion": "losers",
                "fase": 2,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
            {
                "numero": 11,
                "seccion": "losers",
                "fase": 2,
                "orden": 2,
                "participante1": None,
                "participante2": None,
            },

            # LOSERS - Tercera ronda
            {
                "numero": 12,
                "seccion": "losers",
                "fase": 3,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },

            # LOSERS FINAL
            {
                "numero": 13,
                "seccion": "losers",
                "fase": 4,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },

            # GRAND FINAL
            {
                "numero": 14,
                "seccion": "grand_final",
                "fase": 1,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },

            # GRAND FINAL RESET
            {
                "numero": 15,
                "seccion": "grand_final",
                "fase": 2,
                "orden": 1,
                "participante1": None,
                "participante2": None,
            },
        ]

    for serie in series:

        for ronda in range(
            1,
            bracket.mejor_de + 1
        ):

            partida = Partida.objects.create(
                bracket=bracket,
                numero=serie["numero"],
                ronda=ronda,
                fase_bracket=serie["fase"],
                orden_fase=serie["orden"],
                seccion_bracket=serie["seccion"],
                estado="pendiente",
            )

            participante1 = (
                serie["participante1"]
            )

            participante2 = (
                serie["participante2"]
            )

            if (
                participante1 is None
                or participante2 is None
            ):
                continue

            if (
                torneo.tipo_participacion
                == "individual"
            ):

                ParticipacionPartida.objects.create(
                    partida=partida,
                    jugador=participante1,
                    posicion=1,
                    estado="pendiente",
                )

                ParticipacionPartida.objects.create(
                    partida=partida,
                    jugador=participante2,
                    posicion=2,
                    estado="pendiente",
                )

            else:

                ParticipacionEquipoPartida.objects.create(
                    partida=partida,
                    equipo=participante1,
                    posicion=1,
                    estado="pendiente",
                )

                ParticipacionEquipoPartida.objects.create(
                    partida=partida,
                    equipo=participante2,
                    posicion=2,
                    estado="pendiente",
                )

    bracket.estado = "generado"

    bracket.save(
        update_fields=["estado"]
    )

    return Partida.objects.filter(
        bracket=bracket
    ).count()


def calcular_tasa_suavizada(estadistica):

    if estadistica is None:
        return Decimal("0.50")

    victorias = Decimal(
        estadistica.victorias
    )

    partidas = Decimal(
        estadistica.partidas_jugadas
    )

    return (
        victorias + Decimal("1")
    ) / (
        partidas + Decimal("2")
    )


def generar_prediccion_estadistica(partida):

    torneo = partida.bracket.torneo

    if torneo.estado == "finalizado":
        raise ValidationError(
            "No se puede generar una predicción "
            "para un torneo finalizado."
        )

    if hasattr(partida, "resultado"):
        raise ValidationError(
            "No se puede generar una predicción "
            "porque la partida ya tiene resultado."
        )

    modelo = "Baseline_Estadistico_v1"

    if Prediccion.objects.filter(
        partida=partida,
        modelo_utilizado=modelo,
    ).exists():
        raise ValidationError(
            "Ya existe una predicción de este modelo "
            "para esta partida."
        )

    if torneo.tipo_participacion == "individual":

        participaciones = list(
            ParticipacionPartida.objects
            .filter(partida=partida)
            .select_related("jugador")
            .order_by("posicion")
        )

    else:

        participaciones = list(
            ParticipacionEquipoPartida.objects
            .filter(partida=partida)
            .select_related("equipo")
            .order_by("posicion")
        )

    if len(participaciones) != 2:
        raise ValidationError(
            "La partida debe tener exactamente "
            "dos participantes para generar "
            "una predicción."
        )

    participante1 = next(
        (
            participacion
            for participacion in participaciones
            if participacion.posicion == 1
        ),
        None,
    )

    participante2 = next(
        (
            participacion
            for participacion in participaciones
            if participacion.posicion == 2
        ),
        None,
    )

    if (
        participante1 is None
        or participante2 is None
    ):
        raise ValidationError(
            "La partida debe tener participantes "
            "en las posiciones 1 y 2."
        )

    if torneo.tipo_participacion == "individual":

        estadistica1 = (
            Estadistica.objects
            .filter(
                jugador=participante1.jugador
            )
            .first()
        )

        estadistica2 = (
            Estadistica.objects
            .filter(
                jugador=participante2.jugador
            )
            .first()
        )

    else:

        estadistica1 = (
            Estadistica.objects
            .filter(
                equipo=participante1.equipo
            )
            .first()
        )

        estadistica2 = (
            Estadistica.objects
            .filter(
                equipo=participante2.equipo
            )
            .first()
        )

    tasa1 = calcular_tasa_suavizada(
        estadistica1
    )

    tasa2 = calcular_tasa_suavizada(
        estadistica2
    )

    total = tasa1 + tasa2

    if total == 0:

        probabilidad1 = Decimal("50.00")

    else:

        probabilidad1 = (
            (
                tasa1 / total
            )
            * Decimal("100")
        ).quantize(
            Decimal("0.01")
        )

    probabilidad2 = (
        Decimal("100.00")
        - probabilidad1
    )

    prediccion = Prediccion(
        partida=partida,
        probabilidad_participante1=probabilidad1,
        probabilidad_participante2=probabilidad2,
        modelo_utilizado=modelo,
    )

    prediccion.full_clean()
    prediccion.save()

    return prediccion


def generar_prediccion(partida):

    resultado_ml = (
        predecir_con_mejor_modelo(
            partida
        )
    )

    if resultado_ml is None:

        return (
            generar_prediccion_estadistica(
                partida
            )
        )


    prediccion = Prediccion.objects.create(
        partida=partida,

        probabilidad_participante1=(
            resultado_ml[
                "probabilidad_participante1"
            ]
        ),

        probabilidad_participante2=(
            resultado_ml[
                "probabilidad_participante2"
            ]
        ),

        modelo_utilizado=(
            resultado_ml[
                "modelo_utilizado"
            ]
        ),
    )

    return prediccion


def recalcular_estadistica_jugador(jugador):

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
    )

    victorias = 0
    derrotas = 0
    torneos = set()

    for participacion in participaciones:

        resultado = participacion.partida.resultado

        if participacion.posicion == 1:
            gano = (
                resultado.marcador_participante1
                > resultado.marcador_participante2
            )
        else:
            gano = (
                resultado.marcador_participante2
                > resultado.marcador_participante1
            )

        if gano:
            victorias += 1
        else:
            derrotas += 1

        torneos.add(
            participacion.partida.bracket.torneo_id
        )

    estadistica, creada = Estadistica.objects.get_or_create(
        jugador=jugador,
        defaults={
            "victorias": 0,
            "derrotas": 0,
            "partidas_jugadas": 0,
            "torneos_jugados": 0,
        }
    )

    estadistica.victorias = victorias
    estadistica.derrotas = derrotas
    estadistica.partidas_jugadas = (
        victorias + derrotas
    )
    estadistica.torneos_jugados = len(torneos)

    estadistica.save()


def recalcular_estadistica_equipo(equipo):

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
    )

    victorias = 0
    derrotas = 0
    torneos = set()

    for participacion in participaciones:

        resultado = participacion.partida.resultado

        if participacion.posicion == 1:
            gano = (
                resultado.marcador_participante1
                > resultado.marcador_participante2
            )
        else:
            gano = (
                resultado.marcador_participante2
                > resultado.marcador_participante1
            )

        if gano:
            victorias += 1
        else:
            derrotas += 1

        torneos.add(
            participacion.partida.bracket.torneo_id
        )

    estadistica, creada = Estadistica.objects.get_or_create(
        equipo=equipo,
        defaults={
            "victorias": 0,
            "derrotas": 0,
            "partidas_jugadas": 0,
            "torneos_jugados": 0,
        }
    )

    estadistica.victorias = victorias
    estadistica.derrotas = derrotas
    estadistica.partidas_jugadas = (
        victorias + derrotas
    )
    estadistica.torneos_jugados = len(torneos)

    estadistica.save()


def recalcular_mejor_posicion_jugador(jugador):

    posiciones = []

    bracket_ids = (
        ParticipacionPartida.objects
        .filter(
            jugador=jugador,
            partida__bracket__estado="finalizado",
        )
        .values_list(
            "partida__bracket_id",
            flat=True,
        )
        .distinct()
    )

    for bracket_id in bracket_ids:

        bracket = Bracket.objects.get(
            pk=bracket_id
        )

        if bracket.tipo == "eliminacion_doble":
            seccion_final = "grand_final"
        else:
            seccion_final = "principal"


        fases_finales = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket_id=bracket_id,
                partida__seccion_bracket=seccion_final,
                estado__in=[
                    "campeon",
                    "eliminado",
                ],
                partida__fase_bracket__isnull=False,
            )
            .values_list(
                "partida__fase_bracket",
                flat=True,
            )
        )

        if not fases_finales:
            continue


        fase_final = max(
            fases_finales
        )


        participacion_final = (
            ParticipacionPartida.objects
            .filter(
                jugador=jugador,
                partida__bracket_id=bracket_id,
                partida__seccion_bracket=seccion_final,
                partida__fase_bracket=fase_final,
                estado__in=[
                    "campeon",
                    "eliminado",
                ],
            )
            .first()
        )

        if participacion_final is None:
            continue

        if participacion_final.estado == "campeon":
            posiciones.append(1)

        elif participacion_final.estado == "eliminado":
            posiciones.append(2)

    estadistica, creada = Estadistica.objects.get_or_create(
        jugador=jugador
    )

    if posiciones:
        estadistica.mejor_posicion = min(posiciones)
    else:
        estadistica.mejor_posicion = None

    estadistica.torneos_ganados = (
        ParticipacionPartida.objects
        .filter(
            jugador=jugador,
            estado="campeon",
            partida__bracket__estado="finalizado",
        )
        .values(
            "partida__bracket_id"
        )
        .distinct()
        .count()
    )

    estadistica.save()


def recalcular_mejor_posicion_equipo(equipo):

    posiciones = []

    bracket_ids = (
        ParticipacionEquipoPartida.objects
        .filter(
            equipo=equipo,
            partida__bracket__estado="finalizado",
        )
        .values_list(
            "partida__bracket_id",
            flat=True,
        )
        .distinct()
    )

    for bracket_id in bracket_ids:

        bracket = Bracket.objects.get(
            pk=bracket_id
        )

        if bracket.tipo == "eliminacion_doble":
            seccion_final = "grand_final"
        else:
            seccion_final = "principal"


        fases_finales = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket_id=bracket_id,
                partida__seccion_bracket=seccion_final,
                estado__in=[
                    "campeon",
                    "eliminado",
                ],
                partida__fase_bracket__isnull=False,
            )
            .values_list(
                "partida__fase_bracket",
                flat=True,
            )
        )

        if not fases_finales:
            continue


        fase_final = max(
            fases_finales
        )


        participacion_final = (
            ParticipacionEquipoPartida.objects
            .filter(
                equipo=equipo,
                partida__bracket_id=bracket_id,
                partida__seccion_bracket=seccion_final,
                partida__fase_bracket=fase_final,
                estado__in=[
                    "campeon",
                    "eliminado",
                ],
            )
            .first()
        )

        if participacion_final is None:
            continue

        if participacion_final.estado == "campeon":
            posiciones.append(1)

        elif participacion_final.estado == "eliminado":
            posiciones.append(2)

    estadistica, creada = Estadistica.objects.get_or_create(
        equipo=equipo
    )

    if posiciones:
        estadistica.mejor_posicion = min(posiciones)
    else:
        estadistica.mejor_posicion = None

    estadistica.torneos_ganados = (
        ParticipacionEquipoPartida.objects
        .filter(
            equipo=equipo,
            estado="campeon",
            partida__bracket__estado="finalizado",
        )
        .values(
            "partida__bracket_id"
        )
        .distinct()
        .count()
    )

    estadistica.save()


def obtener_participaciones(partida):

    torneo = partida.bracket.torneo

    if torneo.tipo_participacion == "individual":

        return list(
            ParticipacionPartida.objects
            .filter(partida=partida)
            .select_related("jugador")
            .order_by("posicion")
        )

    return list(
        ParticipacionEquipoPartida.objects
        .filter(partida=partida)
        .select_related("equipo")
        .order_by("posicion")
    )


def obtener_clave_participante(
    participacion,
    tipo_participacion
):

    if tipo_participacion == "individual":
        return participacion.jugador_id

    return participacion.equipo_id


def sincronizar_avance_serie(
    partida,
    ganador_serie=None
):

    bracket = partida.bracket
    torneo = bracket.torneo

    if bracket.tipo != "eliminacion_simple":
        return

    if (
        partida.fase_bracket is None
        or partida.orden_fase is None
    ):
        return

    siguiente_fase = (
        partida.fase_bracket + 1
    )

    siguiente_orden = (
        partida.orden_fase + 1
    ) // 2

    if partida.orden_fase % 2 == 1:
        posicion_destino = 1
    else:
        posicion_destino = 2

    rondas_destino = list(
        Partida.objects
        .filter(
            bracket=bracket,
            fase_bracket=siguiente_fase,
            orden_fase=siguiente_orden,
        )
        .order_by("ronda")
    )

    # Si no existe una siguiente fase,
    # significa que estamos en la final.
    if not rondas_destino:
        return

    if torneo.tipo_participacion == "individual":

        if ganador_serie is None:

            ParticipacionPartida.objects.filter(
                partida__in=rondas_destino,
                posicion=posicion_destino,
            ).delete()

            return

        for ronda in rondas_destino:

            participacion = (
                ParticipacionPartida.objects
                .filter(
                    partida=ronda,
                    posicion=posicion_destino,
                )
                .first()
            )

            if participacion is None:

                participacion = (
                    ParticipacionPartida(
                        partida=ronda,
                        jugador_id=ganador_serie,
                        posicion=posicion_destino,
                        estado="pendiente",
                    )
                )

            else:

                participacion.jugador_id = (
                    ganador_serie
                )

                participacion.estado = (
                    "pendiente"
                )

            participacion.full_clean()
            participacion.save()

    else:

        if ganador_serie is None:

            ParticipacionEquipoPartida.objects.filter(
                partida__in=rondas_destino,
                posicion=posicion_destino,
            ).delete()

            return

        for ronda in rondas_destino:

            participacion = (
                ParticipacionEquipoPartida.objects
                .filter(
                    partida=ronda,
                    posicion=posicion_destino,
                )
                .first()
            )

            if participacion is None:

                participacion = (
                    ParticipacionEquipoPartida(
                        partida=ronda,
                        equipo_id=ganador_serie,
                        posicion=posicion_destino,
                        estado="pendiente",
                    )
                )

            else:

                participacion.equipo_id = (
                    ganador_serie
                )

                participacion.estado = (
                    "pendiente"
                )

            participacion.full_clean()
            participacion.save()


def es_serie_final(partida):

    if partida.fase_bracket is None:
        return False

    siguiente_fase = (
        partida.fase_bracket + 1
    )

    return not Partida.objects.filter(
        bracket=partida.bracket,
        fase_bracket=siguiente_fase,
    ).exists()


def finalizar_torneo(
    partida,
    ganador_serie
):

    bracket = partida.bracket
    torneo = bracket.torneo

    if torneo.tipo_participacion == "individual":

        participaciones_final = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=bracket,
                partida__numero=partida.numero,
            )
        )

        participaciones_final.filter(
            jugador_id=ganador_serie
        ).update(
            estado="campeon"
        )

        participaciones_final.exclude(
            jugador_id=ganador_serie
        ).update(
            estado="eliminado"
        )

        participantes = list(
            participaciones_final
            .select_related("jugador")
        )

    else:

        participaciones_final = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=bracket,
                partida__numero=partida.numero,
            )
        )

        participaciones_final.filter(
            equipo_id=ganador_serie
        ).update(
            estado="campeon"
        )

        participaciones_final.exclude(
            equipo_id=ganador_serie
        ).update(
            estado="eliminado"
        )

        participantes = list(
            participaciones_final
            .select_related("equipo")
        )

    bracket.estado = "finalizado"
    bracket.save(
        update_fields=["estado"]
    )

    torneo.estado = "finalizado"
    torneo.save(
        update_fields=["estado"]
    )

    if torneo.tipo_participacion == "individual":

        jugadores = {}

        for participacion in participantes:
            jugadores[
                participacion.jugador_id
            ] = participacion.jugador

        for jugador in jugadores.values():
            recalcular_mejor_posicion_jugador(
                jugador
            )

    else:

        equipos = {}

        for participacion in participantes:
            equipos[
                participacion.equipo_id
            ] = participacion.equipo

        for equipo in equipos.values():
            recalcular_mejor_posicion_equipo(
                equipo
            )


def asignar_participante_destino(
    partida_origen,
    numero_destino,
    posicion_destino,
    participante_id
):

    bracket = partida_origen.bracket
    torneo = bracket.torneo

    rondas_destino = list(
        Partida.objects
        .filter(
            bracket=bracket,
            numero=numero_destino,
        )
        .order_by("ronda")
    )

    if not rondas_destino:
        raise ValidationError(
            f"No existe la Partida {numero_destino} "
            "en este bracket."
        )

    # Protección: no cambiar participantes de una
    # serie que ya comenzó.
    for ronda in rondas_destino:

        if hasattr(ronda, "resultado"):
            raise ValidationError(
                f"No se puede modificar la Partida "
                f"{numero_destino} porque ya tiene "
                "resultados registrados."
            )

    if torneo.tipo_participacion == "individual":

        ParticipacionPartida.objects.filter(
            partida__in=rondas_destino,
            posicion=posicion_destino,
        ).delete()

        for ronda in rondas_destino:

            participacion = ParticipacionPartida(
                partida=ronda,
                jugador_id=participante_id,
                posicion=posicion_destino,
                estado="pendiente",
            )

            participacion.full_clean()
            participacion.save()

    else:

        ParticipacionEquipoPartida.objects.filter(
            partida__in=rondas_destino,
            posicion=posicion_destino,
        ).delete()

        for ronda in rondas_destino:

            participacion = (
                ParticipacionEquipoPartida(
                    partida=ronda,
                    equipo_id=participante_id,
                    posicion=posicion_destino,
                    estado="pendiente",
                )
            )

            participacion.full_clean()
            participacion.save()


def procesar_avance_eliminacion_doble(
    partida,
    ganador_serie
):

    bracket = partida.bracket
    torneo = bracket.torneo
    numero = partida.numero

    cantidad_series = (
        Partida.objects
        .filter(bracket=bracket)
        .values("numero")
        .distinct()
        .count()
    )

    if cantidad_series == 7:

        rutas = {
            1: {
                "ganador": (3, 1),
                "perdedor": (4, 1),
            },
            2: {
                "ganador": (3, 2),
                "perdedor": (4, 2),
            },
            3: {
                "ganador": (6, 1),
                "perdedor": (5, 2),
            },
            4: {
                "ganador": (5, 1),
                "perdedor": None,
            },
            5: {
                "ganador": (6, 2),
                "perdedor": None,
            },
        }

        numero_grand_final = 6
        numero_reset = 7

    elif cantidad_series == 15:

        rutas = {
            1: {
                "ganador": (5, 1),
                "perdedor": (8, 1),
            },
            2: {
                "ganador": (5, 2),
                "perdedor": (8, 2),
            },
            3: {
                "ganador": (6, 1),
                "perdedor": (9, 1),
            },
            4: {
                "ganador": (6, 2),
                "perdedor": (9, 2),
            },

            5: {
                "ganador": (7, 1),
                "perdedor": (11, 2),
            },
            6: {
                "ganador": (7, 2),
                "perdedor": (10, 2),
            },

            7: {
                "ganador": (14, 1),
                "perdedor": (13, 2),
            },

            8: {
                "ganador": (10, 1),
                "perdedor": None,
            },
            9: {
                "ganador": (11, 1),
                "perdedor": None,
            },

            10: {
                "ganador": (12, 1),
                "perdedor": None,
            },
            11: {
                "ganador": (12, 2),
                "perdedor": None,
            },

            12: {
                "ganador": (13, 1),
                "perdedor": None,
            },

            13: {
                "ganador": (14, 2),
                "perdedor": None,
            },
        }

        numero_grand_final = 14
        numero_reset = 15

    else:

        raise ValidationError(
            "La estructura de eliminación doble "
            "no es reconocida."
        )

    if torneo.tipo_participacion == "individual":

        participaciones_serie = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=bracket,
                partida__numero=numero,
            )
        )

        participantes = list(
            participaciones_serie
            .values_list(
                "jugador_id",
                flat=True,
            )
            .distinct()
        )

    else:

        participaciones_serie = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=bracket,
                partida__numero=numero,
            )
        )

        participantes = list(
            participaciones_serie
            .values_list(
                "equipo_id",
                flat=True,
            )
            .distinct()
        )

    if len(participantes) != 2:
        raise ValidationError(
            "La serie debe tener exactamente "
            "dos participantes."
        )

    perdedor_serie = next(
        (
            participante_id
            for participante_id in participantes
            if participante_id != ganador_serie
        ),
        None,
    )

    if perdedor_serie is None:
        raise ValidationError(
            "No fue posible determinar "
            "el perdedor de la serie."
        )

    def cambiar_estado(
        participante_id,
        estado
    ):

        if (
            torneo.tipo_participacion
            == "individual"
        ):

            participaciones_serie.filter(
                jugador_id=participante_id
            ).update(
                estado=estado
            )

        else:

            participaciones_serie.filter(
                equipo_id=participante_id
            ).update(
                estado=estado
            )

    # GRAND FINAL
    if numero == numero_grand_final:

        if torneo.tipo_participacion == "individual":

            participante_winners = (
                participaciones_serie
                .filter(posicion=1)
                .values_list(
                    "jugador_id",
                    flat=True,
                )
                .first()
            )

            participante_losers = (
                participaciones_serie
                .filter(posicion=2)
                .values_list(
                    "jugador_id",
                    flat=True,
                )
                .first()
            )

        else:

            participante_winners = (
                participaciones_serie
                .filter(posicion=1)
                .values_list(
                    "equipo_id",
                    flat=True,
                )
                .first()
            )

            participante_losers = (
                participaciones_serie
                .filter(posicion=2)
                .values_list(
                    "equipo_id",
                    flat=True,
                )
                .first()
            )

        if (
            participante_winners is None
            or participante_losers is None
        ):
            raise ValidationError(
                "La Grand Final debe tener "
                "dos participantes."
            )

        # Winners gana: campeón directo.
        if ganador_serie == participante_winners:

            rondas_reset = (
                Partida.objects.filter(
                    bracket=bracket,
                    numero=numero_reset,
                )
            )

            if (
                torneo.tipo_participacion
                == "individual"
            ):

                ParticipacionPartida.objects.filter(
                    partida__in=rondas_reset
                ).delete()

            else:

                ParticipacionEquipoPartida.objects.filter(
                    partida__in=rondas_reset
                ).delete()

            rondas_reset.update(
                estado="cancelada"
            )

            finalizar_torneo(
                partida,
                ganador_serie
            )

            return

        # Losers gana: necesitamos reset.
        if ganador_serie == participante_losers:

            Partida.objects.filter(
                bracket=bracket,
                numero=numero_reset,
            ).update(
                estado="pendiente"
            )

            asignar_participante_destino(
                partida,
                numero_destino=numero_reset,
                posicion_destino=1,
                participante_id=(
                    participante_winners
                ),
            )

            asignar_participante_destino(
                partida,
                numero_destino=numero_reset,
                posicion_destino=2,
                participante_id=(
                    participante_losers
                ),
            )

            participaciones_serie.update(
                estado="clasificado"
            )

            return

    # GRAND FINAL RESET
    if numero == numero_reset:

        finalizar_torneo(
            partida,
            ganador_serie
        )

        return

    ruta = rutas.get(numero)

    if ruta is None:
        raise ValidationError(
            "No existe una ruta de avance para "
            f"la Partida {numero}."
        )

    destino_ganador = ruta["ganador"]

    asignar_participante_destino(
        partida,
        numero_destino=destino_ganador[0],
        posicion_destino=destino_ganador[1],
        participante_id=ganador_serie,
    )

    cambiar_estado(
        ganador_serie,
        "clasificado"
    )

    destino_perdedor = ruta["perdedor"]

    if destino_perdedor is not None:

        asignar_participante_destino(
            partida,
            numero_destino=destino_perdedor[0],
            posicion_destino=destino_perdedor[1],
            participante_id=perdedor_serie,
        )

        cambiar_estado(
            perdedor_serie,
            "clasificado"
        )

    else:

        cambiar_estado(
            perdedor_serie,
            "eliminado"
        )


def recalcular_serie(partida):

    bracket = partida.bracket
    torneo = bracket.torneo

    victorias_necesarias = (
        bracket.mejor_de // 2
    ) + 1

    rondas = list(
        Partida.objects
        .filter(
            bracket=bracket,
            numero=partida.numero,
        )
        .order_by("ronda")
    )

    victorias = {}

    for ronda in rondas:

        resultado = getattr(
            ronda,
            "resultado",
            None
        )

        if resultado is None:

            if ronda.estado == "finalizada":

                if ronda.fecha_hora:
                    ronda.estado = "programada"
                else:
                    ronda.estado = "pendiente"

                ronda.save(
                    update_fields=["estado"]
                )

            continue

        if ronda.estado != "finalizada":

            ronda.estado = "finalizada"

            ronda.save(
                update_fields=["estado"]
            )

        participaciones = obtener_participaciones(
            ronda
        )

        if len(participaciones) != 2:
            continue

        participante1 = next(
            (
                participacion
                for participacion in participaciones
                if participacion.posicion == 1
            ),
            None,
        )

        participante2 = next(
            (
                participacion
                for participacion in participaciones
                if participacion.posicion == 2
            ),
            None,
        )

        if (
            participante1 is None
            or participante2 is None
        ):
            continue

        clave1 = obtener_clave_participante(
            participante1,
            torneo.tipo_participacion
        )

        clave2 = obtener_clave_participante(
            participante2,
            torneo.tipo_participacion
        )

        victorias.setdefault(clave1, 0)
        victorias.setdefault(clave2, 0)

        if (
            resultado.marcador_participante1
            > resultado.marcador_participante2
        ):
            victorias[clave1] += 1

        else:
            victorias[clave2] += 1

    if torneo.tipo_participacion == "individual":

        participaciones_serie = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=bracket,
                partida__numero=partida.numero,
            )
        )

    else:

        participaciones_serie = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=bracket,
                partida__numero=partida.numero,
            )
        )

    participaciones_serie.update(
        estado="pendiente"
    )

    ganador_serie = None

    for participante_id, cantidad in victorias.items():

        if cantidad >= victorias_necesarias:
            ganador_serie = participante_id
            break

    if ganador_serie is None:

        sincronizar_avance_serie(
            partida,
            None
        )

        return

    for ronda in rondas:

        resultado = getattr(
            ronda,
            "resultado",
            None
        )

        if resultado is None:

            ronda.estado = "cancelada"

            ronda.save(
                update_fields=["estado"]
            )

    if bracket.tipo == "eliminacion_doble":

        procesar_avance_eliminacion_doble(
            partida,
            ganador_serie
        )

        return


    if bracket.tipo != "eliminacion_simple":
        return

    if es_serie_final(partida):

        finalizar_torneo(
            partida,
            ganador_serie
        )

        return

    if torneo.tipo_participacion == "individual":

        participaciones_serie.filter(
            jugador_id=ganador_serie
        ).update(
            estado="clasificado"
        )

        participaciones_serie.exclude(
            jugador_id=ganador_serie
        ).update(
            estado="eliminado"
        )

    else:

        participaciones_serie.filter(
            equipo_id=ganador_serie
        ).update(
            estado="clasificado"
        )

        participaciones_serie.exclude(
            equipo_id=ganador_serie
        ).update(
            estado="eliminado"
        )

    sincronizar_avance_serie(
        partida,
        ganador_serie
    )


def procesar_resultado(resultado):

    partida = resultado.partida
    torneo = partida.bracket.torneo

    bracket = partida.bracket

    if bracket.estado != "finalizado":
        bracket.estado = "en_curso"
        bracket.save(
            update_fields=["estado"]
        )

    if torneo.estado not in (
        "finalizado",
        "cancelado",
    ):
        torneo.estado = "en_curso"
        torneo.save(
            update_fields=["estado"]
        )

    partida.estado = "finalizada"
    partida.save(
        update_fields=["estado"]
    )

    participaciones = obtener_participaciones(
        partida
    )

    if torneo.tipo_participacion == "individual":

        for participacion in participaciones:
            recalcular_estadistica_jugador(
                participacion.jugador
            )

    else:

        for participacion in participaciones:
            recalcular_estadistica_equipo(
                participacion.equipo
            )

    recalcular_serie(partida)


def revertir_resultado(partida):

    torneo = partida.bracket.torneo

    participaciones = obtener_participaciones(
        partida
    )

    if partida.fecha_hora:
        partida.estado = "programada"
    else:
        partida.estado = "pendiente"

    partida.save(
        update_fields=["estado"]
    )

    if torneo.tipo_participacion == "individual":

        for participacion in participaciones:
            recalcular_estadistica_jugador(
                participacion.jugador
            )

    else:

        for participacion in participaciones:
            recalcular_estadistica_equipo(
                participacion.equipo
            )

    recalcular_serie(partida)