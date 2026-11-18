from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from usuarios.models import (
    Equipo,
    Jugador,
    Rol,
    Usuario,
)

from torneos.models import (
    Bracket,
    Inscripcion,
    ParticipacionEquipoPartida,
    Partida,
    Resultado,
    Torneo,
    Videojuego,
)

from torneos.services import (
    generar_bracket_eliminacion_simple,
)


class Command(BaseCommand):

    help = (
        "Crea datos históricos simulados de "
        "torneos por equipos para demostrar "
        "el módulo de IA."
    )


    @transaction.atomic
    def handle(self, *args, **options):

        if Torneo.objects.filter(
            nombre__startswith="[DEMO IA]"
        ).exists():

            self.stdout.write(
                self.style.WARNING(
                    (
                        "Ya existen torneos [DEMO IA]. "
                        "No se generaron datos nuevos."
                    )
                )
            )

            return


        rol_jugador = (
            Rol.objects
            .filter(
                nombre__iexact="Jugador"
            )
            .first()
        )

        if rol_jugador is None:

            rol_jugador = Rol.objects.create(
                nombre="Jugador",
                descripcion=(
                    "Usuario jugador del sistema."
                ),
            )


        organizador = (
            Usuario.objects
            .filter(
                username="demo_ia_admin"
            )
            .first()
        )

        if organizador is None:

            organizador = (
                Usuario.objects.create_user(
                    username="demo_ia_admin",
                    email=(
                        "demo_ia_admin@example.com"
                    ),
                    password=(
                        "DemoIA-NoUsar123!"
                    ),
                    is_active=True,
                    is_staff=True,
                )
            )


        videojuego, _ = (
            Videojuego.objects.get_or_create(
                nombre="[DEMO IA] Juego Equipos",
                defaults={
                    "genero": "Competitivo",
                    "plataforma": "PC",
                    "estado": "activo",
                },
            )
        )


        equipos = []

        for numero in range(1, 7):

            equipo, _ = (
                Equipo.objects.get_or_create(
                    nombre=(
                        f"[DEMO IA] Equipo {numero}"
                    )
                )
            )

            equipos.append(
                equipo
            )


            username = (
                f"demo_ia_jugador_{numero}"
            )

            usuario = (
                Usuario.objects
                .filter(
                    username=username
                )
                .first()
            )

            if usuario is None:

                usuario = (
                    Usuario.objects.create_user(
                        username=username,
                        email=(
                            f"{username}@example.com"
                        ),
                        password=(
                            "DemoIA-NoUsar123!"
                        ),
                        rol=rol_jugador,
                        is_active=True,
                    )
                )


            jugador = (
                Jugador.objects
                .filter(
                    usuario=usuario
                )
                .first()
            )

            if jugador is None:

                Jugador.objects.create(
                    usuario=usuario,
                    equipo=equipo,
                    alias=(
                        f"DemoPlayer{numero}"
                    ),
                    pais="Puerto Rico",
                )

            elif jugador.equipo_id != equipo.pk:

                jugador.equipo = equipo

                jugador.save(
                    update_fields=["equipo"]
                )


        ahora = timezone.now()


        participantes_torneos = [
            [
                equipos[0],
                equipos[1],
                equipos[2],
                equipos[3],
            ],
            [
                equipos[1],
                equipos[2],
                equipos[4],
                equipos[5],
            ],
            [
                equipos[0],
                equipos[2],
                equipos[3],
                equipos[5],
            ],
            [
                equipos[0],
                equipos[1],
                equipos[4],
                equipos[5],
            ],
        ]


        for indice, participantes in enumerate(
            participantes_torneos,
            start=1,
        ):

            torneo = Torneo.objects.create(
                videojuego=videojuego,
                organizador=organizador,
                nombre=(
                    f"[DEMO IA] Torneo Equipos "
                    f"{indice}"
                ),
                fecha_inicio=(
                    ahora
                    - timedelta(
                        days=(40 - indice * 7)
                    )
                ),
                fecha_fin=(
                    ahora
                    - timedelta(
                        days=(39 - indice * 7)
                    )
                ),
                modalidad="online",
                max_participantes=4,
                estado="en_curso",
                tipo_participacion="equipos",
            )


            for equipo in participantes:

                Inscripcion.objects.create(
                    torneo=torneo,
                    equipo=equipo,
                    estado="aprobada",
                )


            bracket = Bracket.objects.create(
                torneo=torneo,
                tipo="eliminacion_simple",
                mejor_de=3,
            )


            generar_bracket_eliminacion_simple(
                bracket
            )


            # Alternamos posiciones ganadoras para
            # generar resultados de ambas clases.
            patrones = [
                1 if (
                    indice + numero_serie
                ) % 2 == 0 else 2
                for numero_serie in (
                    1,
                    2,
                    3,
                )
            ]


            for numero_serie, posicion_ganadora in zip(
                (1, 2, 3),
                patrones,
            ):

                partidas = list(
                    Partida.objects
                    .filter(
                        bracket=bracket,
                        numero=numero_serie,
                    )
                    .order_by("ronda")
                )

                if len(partidas) < 2:
                    continue


                participaciones = list(
                    ParticipacionEquipoPartida.objects
                    .filter(
                        partida=partidas[0]
                    )
                    .order_by("posicion")
                )

                if len(participaciones) != 2:

                    raise RuntimeError(
                        (
                            "La serie no tiene "
                            "dos equipos disponibles."
                        )
                    )


                if posicion_ganadora == 1:

                    marcador1 = 1
                    marcador2 = 0

                else:

                    marcador1 = 0
                    marcador2 = 1


                Resultado.objects.create(
                    partida=partidas[0],
                    marcador_participante1=(
                        marcador1
                    ),
                    marcador_participante2=(
                        marcador2
                    ),
                )

                Resultado.objects.create(
                    partida=partidas[1],
                    marcador_participante1=(
                        marcador1
                    ),
                    marcador_participante2=(
                        marcador2
                    ),
                )


        cantidad_resultados = (
            Resultado.objects
            .filter(
                partida__bracket__torneo__nombre__startswith=(
                    "[DEMO IA]"
                )
            )
            .count()
        )


        self.stdout.write(
            self.style.SUCCESS(
                (
                    "Datos simulados creados "
                    "correctamente. "
                    f"Resultados generados: "
                    f"{cantidad_resultados}."
                )
            )
        )