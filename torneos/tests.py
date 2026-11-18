from django.test import TestCase
from django.urls import reverse
from datetime import timedelta
from django.utils import timezone
from unittest.mock import patch

from usuarios.models import (
    Equipo,
    Estadistica,
    Jugador,
    Rol,
    Usuario,
)

from .models import (
    Bracket,
    Inscripcion,
    ParticipacionEquipoPartida,
    ParticipacionPartida,
    Partida,
    Prediccion,
    Resultado,
    Torneo,
    Videojuego,
)

from .services import (
    generar_bracket_eliminacion_doble,
    generar_bracket_eliminacion_simple,
    generar_prediccion,
)
class AccesoPublicoTests(TestCase):

    def test_dashboard_es_publico(self):

        response = self.client.get(
            reverse("torneos:dashboard")
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_lista_torneos_es_publica(self):

        response = self.client.get(
            reverse("torneos:lista_torneos")
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_ranking_es_publico(self):

        response = self.client.get(
            reverse("torneos:ranking")
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_mi_perfil_requiere_login(self):

        response = self.client.get(
            reverse("torneos:mi_perfil")
        )

        self.assertEqual(
            response.status_code,
            302,
        )


    def test_mis_torneos_requiere_login(self):

        response = self.client.get(
            reverse("torneos:mis_torneos")
        )

        self.assertEqual(
            response.status_code,
            302,
        )


    def test_mis_enfrentamientos_requiere_login(
        self
    ):

        response = self.client.get(
            reverse(
                "torneos:mis_enfrentamientos"
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )


    def test_mi_equipo_requiere_login(self):

        response = self.client.get(
            reverse("torneos:mi_equipo")
        )

        self.assertEqual(
            response.status_code,
            302,
        )


class AccesoJugadorTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion=(
                "Usuario jugador de prueba."
            ),
        )

        self.usuario = Usuario.objects.create_user(
            username="jugador_test",
            email="jugador_test@example.com",
            password="PruebaSegura123!",
            rol=self.rol_jugador,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

        self.jugador = Jugador.objects.create(
            usuario=self.usuario,
            alias="TestPlayer",
            pais="Puerto Rico",
        )


    def test_jugador_puede_iniciar_sesion(self):

        login_correcto = self.client.login(
            username="jugador_test",
            password="PruebaSegura123!",
        )

        self.assertTrue(
            login_correcto
        )


    def test_jugador_puede_ver_mi_perfil(self):

        self.client.login(
            username="jugador_test",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse("torneos:mi_perfil")
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_jugador_puede_ver_mis_torneos(
        self
    ):

        self.client.login(
            username="jugador_test",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse("torneos:mis_torneos")
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_jugador_puede_ver_mi_equipo(self):

        self.client.login(
            username="jugador_test",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse("torneos:mi_equipo")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

class RegistroJugadorTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )


    def test_registro_jugador_crea_usuario_y_perfil(
        self
    ):

        response = self.client.post(
            reverse(
                "torneos:registro_jugador"
            ),
            {
                "username": "nuevo_jugador",
                "email": "nuevo@example.com",
                "alias": "NuevoPlayer",
                "pais": "Puerto Rico",
                "password1": "PruebaSegura123!",
                "password2": "PruebaSegura123!",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        usuario = Usuario.objects.get(
            username="nuevo_jugador"
        )

        self.assertEqual(
            usuario.email,
            "nuevo@example.com",
        )

        self.assertFalse(
            usuario.is_staff
        )

        self.assertFalse(
            usuario.is_superuser
        )

        self.assertEqual(
            usuario.rol.nombre,
            "Jugador",
        )

        jugador = Jugador.objects.get(
            usuario=usuario
        )

        self.assertEqual(
            jugador.alias,
            "NuevoPlayer",
        )

        self.assertEqual(
            jugador.pais,
            "Puerto Rico",
        )


    def test_registro_rechaza_username_duplicado(
        self
    ):

        Usuario.objects.create_user(
            username="existente",
            email="primero@example.com",
            password="PruebaSegura123!",
            rol=self.rol_jugador,
        )

        response = self.client.post(
            reverse(
                "torneos:registro_jugador"
            ),
            {
                "username": "existente",
                "email": "segundo@example.com",
                "alias": "Jugador2",
                "pais": "Puerto Rico",
                "password1": "PruebaSegura123!",
                "password2": "PruebaSegura123!",
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            Usuario.objects.filter(
                username="existente"
            ).count(),
            1,
        )


    def test_registro_rechaza_email_duplicado(
        self
    ):

        Usuario.objects.create_user(
            username="primero",
            email="repetido@example.com",
            password="PruebaSegura123!",
            rol=self.rol_jugador,
        )

        response = self.client.post(
            reverse(
                "torneos:registro_jugador"
            ),
            {
                "username": "segundo",
                "email": "repetido@example.com",
                "alias": "Jugador2",
                "pais": "Puerto Rico",
                "password1": "PruebaSegura123!",
                "password2": "PruebaSegura123!",
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertFalse(
            Usuario.objects.filter(
                username="segundo"
            ).exists()
        )


    def test_registro_rechaza_passwords_distintos(
        self
    ):

        response = self.client.post(
            reverse(
                "torneos:registro_jugador"
            ),
            {
                "username": "jugador_password",
                "email": "password@example.com",
                "alias": "PasswordPlayer",
                "pais": "Puerto Rico",
                "password1": "PruebaSegura123!",
                "password2": "OtraSegura456!",
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertFalse(
            Usuario.objects.filter(
                username="jugador_password"
            ).exists()
        )

class PermisosUsuarioTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.usuario_jugador = (
            Usuario.objects.create_user(
                username="jugador_normal",
                email="normal@example.com",
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
                is_staff=False,
                is_superuser=False,
            )
        )

        self.jugador = Jugador.objects.create(
            usuario=self.usuario_jugador,
            alias="NormalPlayer",
            pais="Puerto Rico",
        )


    def test_jugador_no_es_staff(self):

        self.assertFalse(
            self.usuario_jugador.is_staff
        )

        self.assertFalse(
            self.usuario_jugador.is_superuser
        )


    def test_jugador_no_puede_acceder_admin(
        self
    ):

        self.client.login(
            username="jugador_normal",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse("admin:index")
        )

        self.assertNotEqual(
            response.status_code,
            200,
        )


    def test_jugador_puede_usar_area_personal(
        self
    ):

        self.client.login(
            username="jugador_normal",
            password="PruebaSegura123!",
        )

        rutas = [
            "torneos:mi_perfil",
            "torneos:mis_torneos",
            "torneos:mis_enfrentamientos",
            "torneos:mi_equipo",
        ]

        for ruta in rutas:

            response = self.client.get(
                reverse(ruta)
            )

            self.assertEqual(
                response.status_code,
                200,
            )

class InscripcionIndividualTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.organizador = Usuario.objects.create_user(
            username="organizador_test",
            email="organizador@example.com",
            password="PruebaSegura123!",
            is_active=True,
            is_staff=True,
        )

        self.usuario = Usuario.objects.create_user(
            username="jugador_inscripcion",
            email="inscripcion@example.com",
            password="PruebaSegura123!",
            rol=self.rol_jugador,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

        self.jugador = Jugador.objects.create(
            usuario=self.usuario,
            alias="InscripcionPlayer",
            pais="Puerto Rico",
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Test",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.organizador,
            nombre="Torneo Individual Test",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=8,
            estado="inscripciones_abiertas",
            tipo_participacion="individual",
        )


    def iniciar_sesion(self):

        return self.client.login(
            username="jugador_inscripcion",
            password="PruebaSegura123!",
        )


    def test_jugador_puede_inscribirse(
        self
    ):

        self.iniciar_sesion()

        response = self.client.post(
            reverse(
                "torneos:inscribirse_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            Inscripcion.objects.count(),
            1,
        )

        inscripcion = (
            Inscripcion.objects.first()
        )

        self.assertEqual(
            inscripcion.jugador,
            self.jugador,
        )

        self.assertIsNone(
            inscripcion.equipo
        )

        self.assertEqual(
            inscripcion.estado,
            "pendiente",
        )


    def test_no_permite_inscripcion_duplicada(
        self
    ):

        self.iniciar_sesion()

        url = reverse(
            "torneos:inscribirse_torneo",
            kwargs={
                "torneo_id": (
                    self.torneo.id_torneo_pk
                )
            },
        )

        self.client.post(url)
        self.client.post(url)

        self.assertEqual(
            Inscripcion.objects.filter(
                torneo=self.torneo,
                jugador=self.jugador,
            ).count(),
            1,
        )


    def test_espectador_no_puede_inscribirse(
        self
    ):

        response = self.client.post(
            reverse(
                "torneos:inscribirse_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Inscripcion.objects.exists()
        )


    def test_solo_inscripciones_abiertas_permite_registro(
        self
    ):

        self.iniciar_sesion()

        estados_bloqueados = [
            "borrador",
            "en_curso",
            "finalizado",
            "cancelado",
        ]

        for estado in estados_bloqueados:

            with self.subTest(
                estado=estado
            ):

                self.torneo.estado = estado

                self.torneo.save(
                    update_fields=["estado"]
                )

                response = self.client.post(
                    reverse(
                        "torneos:inscribirse_torneo",
                        kwargs={
                            "torneo_id": (
                                self.torneo
                                .id_torneo_pk
                            )
                        },
                    )
                )

                self.assertEqual(
                    response.status_code,
                    302,
                )

                self.assertFalse(
                    Inscripcion.objects.filter(
                        torneo=self.torneo,
                        jugador=self.jugador,
                    ).exists()
                )


    def test_jugador_puede_cancelar_inscripcion_pendiente(
        self
    ):

        self.iniciar_sesion()

        Inscripcion.objects.create(
            torneo=self.torneo,
            jugador=self.jugador,
            estado="pendiente",
        )

        response = self.client.post(
            reverse(
                "torneos:cancelar_inscripcion",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Inscripcion.objects.filter(
                torneo=self.torneo,
                jugador=self.jugador,
            ).exists()
        )


    def test_jugador_puede_cancelar_inscripcion_aprobada(
        self
    ):

        self.iniciar_sesion()

        Inscripcion.objects.create(
            torneo=self.torneo,
            jugador=self.jugador,
            estado="aprobada",
        )

        self.client.post(
            reverse(
                "torneos:cancelar_inscripcion",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertFalse(
            Inscripcion.objects.filter(
                torneo=self.torneo,
                jugador=self.jugador,
            ).exists()
        )


    def test_no_puede_cancelar_si_torneo_esta_en_curso(
        self
    ):

        self.iniciar_sesion()

        inscripcion = (
            Inscripcion.objects.create(
                torneo=self.torneo,
                jugador=self.jugador,
                estado="aprobada",
            )
        )

        self.torneo.estado = "en_curso"

        self.torneo.save(
            update_fields=["estado"]
        )

        response = self.client.post(
            reverse(
                "torneos:cancelar_inscripcion",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertTrue(
            Inscripcion.objects.filter(
                pk=inscripcion.pk
            ).exists()
        )

class InscripcionEquipoTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.organizador = Usuario.objects.create_user(
            username="organizador_equipo",
            email="organizador_equipo@example.com",
            password="PruebaSegura123!",
            is_active=True,
            is_staff=True,
        )

        self.equipo = Equipo.objects.create(
            nombre="Equipo Test",
        )

        self.usuario1 = Usuario.objects.create_user(
            username="miembro1",
            email="miembro1@example.com",
            password="PruebaSegura123!",
            rol=self.rol_jugador,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

        self.jugador1 = Jugador.objects.create(
            usuario=self.usuario1,
            equipo=self.equipo,
            alias="MiembroUno",
            pais="Puerto Rico",
        )

        self.usuario2 = Usuario.objects.create_user(
            username="miembro2",
            email="miembro2@example.com",
            password="PruebaSegura123!",
            rol=self.rol_jugador,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

        self.jugador2 = Jugador.objects.create(
            usuario=self.usuario2,
            equipo=self.equipo,
            alias="MiembroDos",
            pais="Puerto Rico",
        )

        self.usuario_sin_equipo = (
            Usuario.objects.create_user(
                username="sin_equipo",
                email="sin_equipo@example.com",
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
                is_staff=False,
                is_superuser=False,
            )
        )

        self.jugador_sin_equipo = (
            Jugador.objects.create(
                usuario=self.usuario_sin_equipo,
                alias="SinEquipo",
                pais="Puerto Rico",
            )
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Equipos Test",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.organizador,
            nombre="Torneo Equipos Test",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=8,
            estado="inscripciones_abiertas",
            tipo_participacion="equipos",
        )


    def iniciar_sesion_miembro1(self):

        return self.client.login(
            username="miembro1",
            password="PruebaSegura123!",
        )


    def test_miembro_puede_inscribir_equipo(
        self
    ):

        self.iniciar_sesion_miembro1()

        response = self.client.post(
            reverse(
                "torneos:inscribirse_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            Inscripcion.objects.count(),
            1,
        )

        inscripcion = (
            Inscripcion.objects.first()
        )

        self.assertEqual(
            inscripcion.equipo,
            self.equipo,
        )

        self.assertIsNone(
            inscripcion.jugador
        )

        self.assertEqual(
            inscripcion.estado,
            "pendiente",
        )


    def test_otro_miembro_no_duplica_inscripcion(
        self
    ):

        self.iniciar_sesion_miembro1()

        url = reverse(
            "torneos:inscribirse_torneo",
            kwargs={
                "torneo_id": (
                    self.torneo.id_torneo_pk
                )
            },
        )

        self.client.post(url)

        self.client.logout()

        self.client.login(
            username="miembro2",
            password="PruebaSegura123!",
        )

        self.client.post(url)

        self.assertEqual(
            Inscripcion.objects.filter(
                torneo=self.torneo,
                equipo=self.equipo,
            ).count(),
            1,
        )


    def test_jugador_sin_equipo_no_puede_inscribirse(
        self
    ):

        self.client.login(
            username="sin_equipo",
            password="PruebaSegura123!",
        )

        response = self.client.post(
            reverse(
                "torneos:inscribirse_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Inscripcion.objects.exists()
        )


    def test_espectador_no_puede_inscribir_equipo(
        self
    ):

        response = self.client.post(
            reverse(
                "torneos:inscribirse_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Inscripcion.objects.exists()
        )


    def test_miembro_puede_cancelar_inscripcion_equipo(
        self
    ):

        self.iniciar_sesion_miembro1()

        Inscripcion.objects.create(
            torneo=self.torneo,
            equipo=self.equipo,
            estado="pendiente",
        )

        response = self.client.post(
            reverse(
                "torneos:cancelar_inscripcion",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Inscripcion.objects.filter(
                torneo=self.torneo,
                equipo=self.equipo,
            ).exists()
        )


    def test_otro_miembro_ve_misma_inscripcion(
        self
    ):

        Inscripcion.objects.create(
            torneo=self.torneo,
            equipo=self.equipo,
            estado="aprobada",
        )

        self.client.login(
            username="miembro2",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse(
                "torneos:detalle_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.context[
                "inscripcion_usuario"
            ].equipo,
            self.equipo,
        )

        self.assertEqual(
            response.context[
                "inscripcion_usuario"
            ].estado,
            "aprobada",
        )

    def test_equipo_no_puede_inscribirse_si_torneo_esta_en_curso(
        self
    ):

        self.iniciar_sesion_miembro1()

        self.torneo.estado = "en_curso"

        self.torneo.save(
            update_fields=["estado"]
        )

        response = self.client.post(
            reverse(
                "torneos:inscribirse_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Inscripcion.objects.filter(
                torneo=self.torneo,
                equipo=self.equipo,
            ).exists()
        )


    def test_equipo_no_puede_cancelar_si_torneo_esta_en_curso(
        self
    ):

        self.iniciar_sesion_miembro1()

        inscripcion = (
            Inscripcion.objects.create(
                torneo=self.torneo,
                equipo=self.equipo,
                estado="aprobada",
            )
        )

        self.torneo.estado = "en_curso"

        self.torneo.save(
            update_fields=["estado"]
        )

        response = self.client.post(
            reverse(
                "torneos:cancelar_inscripcion",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertTrue(
            Inscripcion.objects.filter(
                pk=inscripcion.pk
            ).exists()
        )

class BracketEliminacionSimpleTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.organizador = Usuario.objects.create_user(
            username="organizador_bracket",
            email="organizador_bracket@example.com",
            password="PruebaSegura123!",
            is_active=True,
            is_staff=True,
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Bracket Test",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.organizador,
            nombre="Torneo Bracket Simple",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=4,
            estado="inscripciones_abiertas",
            tipo_participacion="individual",
        )

        self.jugadores = []

        for numero in range(1, 5):

            usuario = Usuario.objects.create_user(
                username=f"jugador_bracket_{numero}",
                email=(
                    f"jugador_bracket_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
            )

            jugador = Jugador.objects.create(
                usuario=usuario,
                alias=f"Jugador{numero}",
                pais="Puerto Rico",
            )

            self.jugadores.append(
                jugador
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                jugador=jugador,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_simple",
            mejor_de=3,
        )


    def generar_bracket(self):

        generar_bracket_eliminacion_simple(
            self.bracket
        )

    def completar_serie_2_0(
        self,
        numero_serie,
        posicion_ganador=0,
    ):

        partidas = list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=numero_serie,
            )
            .order_by("ronda")
        )

        participantes = list(
            ParticipacionPartida.objects
            .filter(
                partida=partidas[0]
            )
            .select_related("jugador")
            .order_by("posicion")
        )

        ganador = (
            participantes[
                posicion_ganador
            ].jugador
        )

        if posicion_ganador == 0:

            marcador1 = 1
            marcador2 = 0

        else:

            marcador1 = 0
            marcador2 = 1

        Resultado.objects.create(
            partida=partidas[0],
            marcador_participante1=marcador1,
            marcador_participante2=marcador2,
        )

        Resultado.objects.create(
            partida=partidas[1],
            marcador_participante1=marcador1,
            marcador_participante2=marcador2,
        )

        return ganador


    def test_bracket_crea_nueve_partidas_bo3(
        self
    ):

        self.generar_bracket()

        cantidad = Partida.objects.filter(
            bracket=self.bracket
        ).count()

        self.assertEqual(
            cantidad,
            9,
        )


    def test_bracket_crea_tres_series(
        self
    ):

        self.generar_bracket()

        numeros = set(
            Partida.objects
            .filter(
                bracket=self.bracket
            )
            .values_list(
                "numero",
                flat=True,
            )
        )

        self.assertEqual(
            numeros,
            {1, 2, 3},
        )


    def test_cada_serie_tiene_tres_rondas(
        self
    ):

        self.generar_bracket()

        for numero_serie in [
            1,
            2,
            3,
        ]:

            with self.subTest(
                serie=numero_serie
            ):

                cantidad = (
                    Partida.objects
                    .filter(
                        bracket=self.bracket,
                        numero=numero_serie,
                    )
                    .count()
                )

                self.assertEqual(
                    cantidad,
                    3,
                )


    def test_semifinales_tienen_participantes(
        self
    ):

        self.generar_bracket()

        semifinales = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero__in=[1, 2],
            )
        )

        for partida in semifinales:

            with self.subTest(
                partida=partida.pk
            ):

                cantidad = (
                    ParticipacionPartida.objects
                    .filter(
                        partida=partida
                    )
                    .count()
                )

                self.assertEqual(
                    cantidad,
                    2,
                )


    def test_final_inicia_sin_participantes(
        self
    ):

        self.generar_bracket()

        participaciones_final = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
            )
            .count()
        )

        self.assertEqual(
            participaciones_final,
            0,
        )

    def test_ganador_2_0_avanza_a_final(
        self
    ):

        self.generar_bracket()

        partidas_serie = list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
            )
            .order_by("ronda")
        )

        primera_partida = partidas_serie[0]

        participantes = list(
            ParticipacionPartida.objects
            .filter(
                partida=primera_partida
            )
            .select_related("jugador")
            .order_by("posicion")
        )

        jugador_ganador = (
            participantes[0].jugador
        )

        Resultado.objects.create(
            partida=partidas_serie[0],
            marcador_participante1=1,
            marcador_participante2=0,
        )

        Resultado.objects.create(
            partida=partidas_serie[1],
            marcador_participante1=1,
            marcador_participante2=0,
        )

        partidas_serie[2].refresh_from_db()

        self.assertEqual(
            partidas_serie[2].estado,
            "cancelada",
        )

        partidas_final = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=3,
            )
            .order_by("ronda")
        )

        for partida_final in partidas_final:

            with self.subTest(
                ronda=partida_final.ronda
            ):

                participaciones = (
                    ParticipacionPartida.objects
                    .filter(
                        partida=partida_final,
                        jugador=jugador_ganador,
                    )
                )

                self.assertEqual(
                    participaciones.count(),
                    1,
                )

    def test_serie_finalizada_actualiza_estado_participantes(
        self
    ):

        self.generar_bracket()

        partidas_serie = list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
            )
            .order_by("ronda")
        )

        participantes = list(
            ParticipacionPartida.objects
            .filter(
                partida=partidas_serie[0]
            )
            .select_related("jugador")
            .order_by("posicion")
        )

        ganador = participantes[0].jugador
        perdedor = participantes[1].jugador

        Resultado.objects.create(
            partida=partidas_serie[0],
            marcador_participante1=1,
            marcador_participante2=0,
        )

        Resultado.objects.create(
            partida=partidas_serie[1],
            marcador_participante1=1,
            marcador_participante2=0,
        )

        estados_ganador = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=1,
                jugador=ganador,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        estados_perdedor = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=1,
                jugador=perdedor,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        self.assertIn(
            "clasificado",
            estados_ganador,
        )

        self.assertIn(
            "eliminado",
            estados_perdedor,
        )

    def test_torneo_completo_determina_campeon(
        self
    ):

        self.generar_bracket()

        ganador_semifinal_1 = (
            self.completar_serie_2_0(
                numero_serie=1,
                posicion_ganador=0,
            )
        )

        ganador_semifinal_2 = (
            self.completar_serie_2_0(
                numero_serie=2,
                posicion_ganador=0,
            )
        )

        participantes_final = list(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
            )
            .select_related("jugador")
            .order_by("posicion")
        )

        self.assertEqual(
            len(participantes_final),
            2,
        )

        jugadores_final = {
            participacion.jugador
            for participacion
            in participantes_final
        }

        self.assertEqual(
            jugadores_final,
            {
                ganador_semifinal_1,
                ganador_semifinal_2,
            },
        )

        campeon = (
            self.completar_serie_2_0(
                numero_serie=3,
                posicion_ganador=0,
            )
        )

        self.torneo.refresh_from_db()
        self.bracket.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "finalizado",
        )

        self.assertEqual(
            self.bracket.estado,
            "finalizado",
        )

        estados_campeon = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                jugador=campeon,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        self.assertIn(
            "campeon",
            estados_campeon,
        )

    def test_campeon_actualiza_estadisticas_torneo(
        self
    ):

        self.generar_bracket()

        self.completar_serie_2_0(
            numero_serie=1,
            posicion_ganador=0,
        )

        self.completar_serie_2_0(
            numero_serie=2,
            posicion_ganador=0,
        )

        campeon = (
            self.completar_serie_2_0(
                numero_serie=3,
                posicion_ganador=0,
            )
        )

        estadistica = (
            Estadistica.objects.get(
                jugador=campeon
            )
        )

        self.assertEqual(
            estadistica.torneos_ganados,
            1,
        )

        self.assertEqual(
            estadistica.mejor_posicion,
            1,
        )

class BracketEliminacionSimpleEquipoTests(TestCase):

    def setUp(self):

        self.organizador = Usuario.objects.create_user(
            username="organizador_bracket_equipo",
            email="organizador_bracket_equipo@example.com",
            password="PruebaSegura123!",
            is_active=True,
            is_staff=True,
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Bracket Equipos",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.organizador,
            nombre="Torneo Bracket Equipos",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=4,
            estado="inscripciones_abiertas",
            tipo_participacion="equipos",
        )

        self.equipos = []

        for numero in range(1, 5):

            equipo = Equipo.objects.create(
                nombre=f"Equipo Bracket {numero}",
            )

            self.equipos.append(
                equipo
            )

            usuario = Usuario.objects.create_user(
                username=f"miembro_equipo_{numero}",
                email=(
                    f"miembro_equipo_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
            )

            Jugador.objects.create(
                usuario=usuario,
                equipo=equipo,
                alias=f"Miembro{numero}",
                pais="Puerto Rico",
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                equipo=equipo,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_simple",
            mejor_de=3,
        )


    def generar_bracket(self):

        generar_bracket_eliminacion_simple(
            self.bracket
        )


    def test_bracket_equipos_crea_nueve_partidas(
        self
    ):

        self.generar_bracket()

        cantidad = Partida.objects.filter(
            bracket=self.bracket
        ).count()

        self.assertEqual(
            cantidad,
            9,
        )


    def test_semifinales_equipos_tienen_dos_participantes(
        self
    ):

        self.generar_bracket()

        semifinales = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero__in=[1, 2],
            )
        )

        for partida in semifinales:

            with self.subTest(
                partida=partida.pk
            ):

                cantidad = (
                    ParticipacionEquipoPartida.objects
                    .filter(
                        partida=partida
                    )
                    .count()
                )

                self.assertEqual(
                    cantidad,
                    2,
                )


    def completar_serie_2_0(
        self,
        numero_serie,
    ):

        partidas = list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=numero_serie,
            )
            .order_by("ronda")
        )

        Resultado.objects.create(
            partida=partidas[0],
            marcador_participante1=1,
            marcador_participante2=0,
        )

        Resultado.objects.create(
            partida=partidas[1],
            marcador_participante1=1,
            marcador_participante2=0,
        )


    def test_ganadores_equipos_avanzan_a_final(
        self
    ):

        self.generar_bracket()

        self.completar_serie_2_0(
            numero_serie=1
        )

        self.completar_serie_2_0(
            numero_serie=2
        )

        participaciones_final = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
            )
        )

        self.assertEqual(
            participaciones_final.count(),
            2,
        )


    def test_torneo_equipos_completo_finaliza(
        self
    ):

        self.generar_bracket()

        self.completar_serie_2_0(
            numero_serie=1
        )

        self.completar_serie_2_0(
            numero_serie=2
        )

        self.completar_serie_2_0(
            numero_serie=3
        )

        self.torneo.refresh_from_db()
        self.bracket.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "finalizado",
        )

        self.assertEqual(
            self.bracket.estado,
            "finalizado",
        )

        campeones = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                estado="campeon",
            )
            .values_list(
                "equipo_id",
                flat=True,
            )
            .distinct()
        )

        self.assertEqual(
            campeones.count(),
            1,
        )

class BracketEliminacionDobleTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.organizador = Usuario.objects.create_user(
            username="organizador_doble",
            email="organizador_doble@example.com",
            password="PruebaSegura123!",
            is_active=True,
            is_staff=True,
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Doble Eliminacion",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.organizador,
            nombre="Torneo Doble Eliminacion",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=4,
            estado="inscripciones_abiertas",
            tipo_participacion="individual",
        )

        self.jugadores = []

        for numero in range(1, 5):

            usuario = Usuario.objects.create_user(
                username=f"jugador_doble_{numero}",
                email=(
                    f"jugador_doble_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
            )

            jugador = Jugador.objects.create(
                usuario=usuario,
                alias=f"DoblePlayer{numero}",
                pais="Puerto Rico",
            )

            self.jugadores.append(
                jugador
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                jugador=jugador,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_doble",
            mejor_de=3,
        )


    def generar_bracket(self):

        generar_bracket_eliminacion_doble(
            self.bracket
        )


    def completar_serie_2_0(
        self,
        numero_serie,
        posicion_ganador=0,
    ):

        partidas = list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=numero_serie,
            )
            .order_by("ronda")
        )

        participantes = list(
            ParticipacionPartida.objects
            .filter(
                partida=partidas[0]
            )
            .select_related("jugador")
            .order_by("posicion")
        )

        ganador = (
            participantes[
                posicion_ganador
            ].jugador
        )

        perdedor = (
            participantes[
                1 - posicion_ganador
            ].jugador
        )

        if posicion_ganador == 0:

            marcador1 = 1
            marcador2 = 0

        else:

            marcador1 = 0
            marcador2 = 1

        Resultado.objects.create(
            partida=partidas[0],
            marcador_participante1=marcador1,
            marcador_participante2=marcador2,
        )

        Resultado.objects.create(
            partida=partidas[1],
            marcador_participante1=marcador1,
            marcador_participante2=marcador2,
        )

        return ganador, perdedor

    def completar_serie_con_ganador(
        self,
        numero_serie,
        jugador_ganador,
    ):

        partidas = list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=numero_serie,
            )
            .order_by("ronda")
        )

        participantes = list(
            ParticipacionPartida.objects
            .filter(
                partida=partidas[0]
            )
            .select_related("jugador")
            .order_by("posicion")
        )

        self.assertEqual(
            len(participantes),
            2,
        )

        if (
            participantes[0].jugador
            == jugador_ganador
        ):

            marcador1 = 1
            marcador2 = 0
            perdedor = participantes[1].jugador

        else:

            self.assertEqual(
                participantes[1].jugador,
                jugador_ganador,
            )

            marcador1 = 0
            marcador2 = 1
            perdedor = participantes[0].jugador

        Resultado.objects.create(
            partida=partidas[0],
            marcador_participante1=marcador1,
            marcador_participante2=marcador2,
        )

        Resultado.objects.create(
            partida=partidas[1],
            marcador_participante1=marcador1,
            marcador_participante2=marcador2,
        )

        return perdedor

    def test_doble_eliminacion_crea_21_partidas(
        self
    ):

        self.generar_bracket()

        cantidad = Partida.objects.filter(
            bracket=self.bracket
        ).count()

        self.assertEqual(
            cantidad,
            21,
        )

    def test_doble_eliminacion_crea_siete_series(
        self
    ):

        self.generar_bracket()

        numeros = set(
            Partida.objects
            .filter(
                bracket=self.bracket
            )
            .values_list(
                "numero",
                flat=True,
            )
        )

        self.assertEqual(
            numeros,
            {
                1,
                2,
                3,
                4,
                5,
                6,
                7,
            },
        )

    def test_doble_eliminacion_crea_secciones_correctas(
        self
    ):

        self.generar_bracket()

        winners = set(
            Partida.objects
            .filter(
                bracket=self.bracket,
                seccion_bracket="winners",
            )
            .values_list(
                "numero",
                flat=True,
            )
        )

        losers = set(
            Partida.objects
            .filter(
                bracket=self.bracket,
                seccion_bracket="losers",
            )
            .values_list(
                "numero",
                flat=True,
            )
        )

        grand_final = set(
            Partida.objects
            .filter(
                bracket=self.bracket,
                seccion_bracket="grand_final",
            )
            .values_list(
                "numero",
                flat=True,
            )
        )

        self.assertEqual(
            winners,
            {1, 2, 3},
        )

        self.assertEqual(
            losers,
            {4, 5},
        )

        self.assertEqual(
            grand_final,
            {6, 7},
        )

    def test_perdedor_winners_baja_a_losers(
        self
    ):

        self.generar_bracket()

        ganador, perdedor = (
            self.completar_serie_2_0(
                numero_serie=1,
                posicion_ganador=0,
            )
        )

        ganador_en_winners = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
                jugador=ganador,
            )
            .exists()
        )

        perdedor_en_losers = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=4,
                partida__ronda=1,
                jugador=perdedor,
            )
            .exists()
        )

        self.assertTrue(
            ganador_en_winners
        )

        self.assertTrue(
            perdedor_en_losers
        )

    def test_primera_derrota_no_elimina_jugador(
        self
    ):

        self.generar_bracket()

        ganador, perdedor = (
            self.completar_serie_2_0(
                numero_serie=1,
                posicion_ganador=0,
            )
        )

        estados_perdedor = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                jugador=perdedor,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        self.assertNotEqual(
            estados_perdedor,
            {"eliminado"},
        )

        self.assertTrue(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=4,
                jugador=perdedor,
            )
            .exists()
        )

    def test_grand_final_sin_reset_finaliza_torneo(
        self
    ):

        self.generar_bracket()

        ganador_1, perdedor_1 = (
            self.completar_serie_2_0(
                numero_serie=1,
                posicion_ganador=0,
            )
        )

        ganador_2, perdedor_2 = (
            self.completar_serie_2_0(
                numero_serie=2,
                posicion_ganador=0,
            )
        )

        # Winners Final.
        self.completar_serie_con_ganador(
            numero_serie=3,
            jugador_ganador=ganador_1,
        )

        campeon_winners = ganador_1
        perdedor_winners_final = ganador_2

        # Primera serie de Losers.
        self.completar_serie_con_ganador(
            numero_serie=4,
            jugador_ganador=perdedor_1,
        )

        # Losers Final.
        self.completar_serie_con_ganador(
            numero_serie=5,
            jugador_ganador=perdedor_winners_final,
        )

        campeon_losers = (
            perdedor_winners_final
        )

        participantes_grand_final = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=6,
                partida__ronda=1,
            )
            .values_list(
                "jugador_id",
                flat=True,
            )
        )

        self.assertEqual(
            participantes_grand_final,
            {
                campeon_winners.pk,
                campeon_losers.pk,
            },
        )

        # El campeón de Winners gana la Grand Final.
        self.completar_serie_con_ganador(
            numero_serie=6,
            jugador_ganador=campeon_winners,
        )

        self.torneo.refresh_from_db()
        self.bracket.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "finalizado",
        )

        self.assertEqual(
            self.bracket.estado,
            "finalizado",
        )

        estados_campeon = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                jugador=campeon_winners,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        self.assertIn(
            "campeon",
            estados_campeon,
        )

    def test_grand_final_reset_se_activa(
        self
    ):

        self.generar_bracket()

        ganador_1, perdedor_1 = (
            self.completar_serie_2_0(
                numero_serie=1,
                posicion_ganador=0,
            )
        )

        ganador_2, perdedor_2 = (
            self.completar_serie_2_0(
                numero_serie=2,
                posicion_ganador=0,
            )
        )

        # Winners Final.
        self.completar_serie_con_ganador(
            numero_serie=3,
            jugador_ganador=ganador_1,
        )

        campeon_winners = ganador_1
        perdedor_winners_final = ganador_2

        # Primera ronda de Losers.
        self.completar_serie_con_ganador(
            numero_serie=4,
            jugador_ganador=perdedor_1,
        )

        # Losers Final.
        self.completar_serie_con_ganador(
            numero_serie=5,
            jugador_ganador=perdedor_winners_final,
        )

        campeon_losers = (
            perdedor_winners_final
        )

        # Esta vez gana el jugador proveniente
        # de Losers.
        self.completar_serie_con_ganador(
            numero_serie=6,
            jugador_ganador=campeon_losers,
        )

        self.torneo.refresh_from_db()

        # Todavía no debe finalizar.
        self.assertNotEqual(
            self.torneo.estado,
            "finalizado",
        )

        participantes_reset = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=7,
                partida__ronda=1,
            )
            .values_list(
                "jugador_id",
                flat=True,
            )
        )

        self.assertEqual(
            participantes_reset,
            {
                campeon_winners.pk,
                campeon_losers.pk,
            },
        )

    def test_grand_final_reset_determina_campeon(
        self
    ):

        self.generar_bracket()

        ganador_1, perdedor_1 = (
            self.completar_serie_2_0(
                numero_serie=1,
                posicion_ganador=0,
            )
        )

        ganador_2, perdedor_2 = (
            self.completar_serie_2_0(
                numero_serie=2,
                posicion_ganador=0,
            )
        )

        self.completar_serie_con_ganador(
            numero_serie=3,
            jugador_ganador=ganador_1,
        )

        campeon_winners = ganador_1
        perdedor_winners_final = ganador_2

        self.completar_serie_con_ganador(
            numero_serie=4,
            jugador_ganador=perdedor_1,
        )

        self.completar_serie_con_ganador(
            numero_serie=5,
            jugador_ganador=perdedor_winners_final,
        )

        campeon_losers = (
            perdedor_winners_final
        )

        # Losers gana la primera Grand Final.
        self.completar_serie_con_ganador(
            numero_serie=6,
            jugador_ganador=campeon_losers,
        )

        # Winners gana el Reset.
        self.completar_serie_con_ganador(
            numero_serie=7,
            jugador_ganador=campeon_winners,
        )

        self.torneo.refresh_from_db()
        self.bracket.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "finalizado",
        )

        self.assertEqual(
            self.bracket.estado,
            "finalizado",
        )

        estados_campeon = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                jugador=campeon_winners,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        self.assertIn(
            "campeon",
            estados_campeon,
        )

        estadistica = Estadistica.objects.get(
            jugador=campeon_winners
        )

        self.assertEqual(
            estadistica.torneos_ganados,
            1,
        )

        self.assertEqual(
            estadistica.mejor_posicion,
            1,
        )

class BracketEliminacionDobleEquipoTests(TestCase):

    def setUp(self):

        self.organizador = Usuario.objects.create_user(
            username="organizador_doble_equipo",
            email="organizador_doble_equipo@example.com",
            password="PruebaSegura123!",
            is_active=True,
            is_staff=True,
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Doble Equipos",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.organizador,
            nombre="Torneo Doble Equipos",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=4,
            estado="inscripciones_abiertas",
            tipo_participacion="equipos",
        )

        self.equipos = []

        for numero in range(1, 5):

            equipo = Equipo.objects.create(
                nombre=f"Equipo Doble {numero}",
            )

            self.equipos.append(
                equipo
            )

            usuario = Usuario.objects.create_user(
                username=f"miembro_doble_{numero}",
                email=(
                    f"miembro_doble_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
            )

            Jugador.objects.create(
                usuario=usuario,
                equipo=equipo,
                alias=f"MiembroDoble{numero}",
                pais="Puerto Rico",
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                equipo=equipo,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_doble",
            mejor_de=3,
        )


    def generar_bracket(self):

        generar_bracket_eliminacion_doble(
            self.bracket
        )


    def completar_serie_2_0(
        self,
        numero_serie,
    ):

        partidas = list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=numero_serie,
            )
            .order_by("ronda")
        )

        Resultado.objects.create(
            partida=partidas[0],
            marcador_participante1=1,
            marcador_participante2=0,
        )

        Resultado.objects.create(
            partida=partidas[1],
            marcador_participante1=1,
            marcador_participante2=0,
        )


    def test_doble_equipos_crea_21_partidas(
        self
    ):

        self.generar_bracket()

        cantidad = Partida.objects.filter(
            bracket=self.bracket
        ).count()

        self.assertEqual(
            cantidad,
            21,
        )


    def test_doble_equipos_crea_secciones(
        self
    ):

        self.generar_bracket()

        secciones = set(
            Partida.objects
            .filter(
                bracket=self.bracket
            )
            .values_list(
                "seccion_bracket",
                flat=True,
            )
        )

        self.assertIn(
            "winners",
            secciones,
        )

        self.assertIn(
            "losers",
            secciones,
        )

        self.assertIn(
            "grand_final",
            secciones,
        )


    def test_perdedor_equipo_baja_a_losers(
        self
    ):

        self.generar_bracket()

        primera_partida = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
            )
            .order_by("ronda")
            .first()
        )

        participantes = list(
            ParticipacionEquipoPartida.objects
            .filter(
                partida=primera_partida
            )
            .select_related("equipo")
            .order_by("posicion")
        )

        ganador = participantes[0].equipo
        perdedor = participantes[1].equipo

        self.completar_serie_2_0(
            numero_serie=1
        )

        ganador_sigue_winners = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                equipo=ganador,
            )
            .exists()
        )

        perdedor_baja_losers = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=4,
                equipo=perdedor,
            )
            .exists()
        )

        self.assertTrue(
            ganador_sigue_winners
        )

        self.assertTrue(
            perdedor_baja_losers
        )

class PrediccionIATests(TestCase):

    def setUp(self):

        self.organizador = Usuario.objects.create_user(
            username="organizador_ia",
            email="organizador_ia@example.com",
            password="PruebaSegura123!",
            is_active=True,
            is_staff=True,
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego IA Test",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.organizador,
            nombre="Torneo IA Equipos",
            fecha_inicio=(
                ahora - timedelta(hours=1)
            ),
            fecha_fin=(
                ahora + timedelta(days=1)
            ),
            modalidad="online",
            max_participantes=4,
            estado="en_curso",
            tipo_participacion="equipos",
        )

        self.equipos = []

        for numero in range(1, 3):

            equipo = Equipo.objects.create(
                nombre=f"Equipo IA {numero}",
            )

            self.equipos.append(equipo)

            usuario = Usuario.objects.create_user(
                username=f"jugador_ia_{numero}",
                email=(
                    f"jugador_ia_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
            )

            Jugador.objects.create(
                usuario=usuario,
                equipo=equipo,
                alias=f"JugadorIA{numero}",
                pais="Puerto Rico",
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                equipo=equipo,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_simple",
            mejor_de=3,
        )

        generar_bracket_eliminacion_simple(
            self.bracket
        )


    @patch(
        "torneos.services.predecir_con_mejor_modelo",
        return_value=None,
    )
    def test_equipos_usa_baseline_si_no_hay_ml(
        self,
        mock_ml,
    ):

        partida = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )

        prediccion = generar_prediccion(
            partida
        )

        self.assertEqual(
            prediccion.modelo_utilizado,
            "Baseline_Estadistico_v1",
        )

        total = (
            prediccion.probabilidad_participante1
            + prediccion.probabilidad_participante2
        )

        self.assertAlmostEqual(
            float(total),
            100.0,
            places=2,
        )

        mock_ml.assert_called_once_with(
            partida
        )

    @patch(
        "torneos.views.seleccionar_mejor_modelo_guardado",
        return_value=None,
    )
    def test_administrador_puede_acceder_administracion_ia(
        self,
        mock_selector,
    ):

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse(
                "torneos:administracion_ia"
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_jugador_no_puede_acceder_administracion_ia(
        self
    ):

        self.client.login(
            username="jugador_ia_1",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse(
                "torneos:administracion_ia"
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

    @patch(
        "torneos.views.seleccionar_mejor_modelo_guardado",
        return_value=None,
    )
    @patch(
        "torneos.views.entrenar_y_comparar_modelos"
    )
    def test_administrador_puede_entrenar_modelos_desde_web(
        self,
        mock_entrenar,
        mock_selector,
    ):

        mock_entrenar.return_value = {
            "estado": "entrenado",
            "tipo": "individual",
            "muestras": 40,
            "muestras_entrenamiento": 32,
            "muestras_prueba": 8,
            "clase_0_prueba": 4,
            "clase_1_prueba": 4,

            "baseline_estadistico": {
                "modelo": (
                    "Baseline_Estadistico_v1"
                ),
                "metricas": {
                    "exactitud": 0.60,
                    "precision": 0.60,
                    "recall": 0.60,
                    "f1": 0.60,
                    "brier": 0.25,
                    "log_loss": 0.70,
                    "matriz_confusion": {
                        "verdaderos_negativos": 2,
                        "falsos_positivos": 2,
                        "falsos_negativos": 1,
                        "verdaderos_positivos": 3,
                    },
                },
            },

            "regresion_logistica": {
                "modelo": (
                    "Regresion_Logistica_Jugador_v1"
                ),
                "metricas": {
                    "exactitud": 0.75,
                    "precision": 0.80,
                    "recall": 0.70,
                    "f1": 0.74,
                    "brier": 0.15,
                    "log_loss": 0.40,
                    "matriz_confusion": {
                        "verdaderos_negativos": 3,
                        "falsos_positivos": 1,
                        "falsos_negativos": 1,
                        "verdaderos_positivos": 3,
                    },
                },
                "ruta": (
                    "modelo_logistico.joblib"
                ),
            },

            "random_forest": {
                "modelo": (
                    "Random_Forest_Jugador_v1"
                ),
                "metricas": {
                    "exactitud": 0.70,
                    "precision": 0.75,
                    "recall": 0.65,
                    "f1": 0.69,
                    "brier": 0.20,
                    "log_loss": 0.50,
                    "matriz_confusion": {
                        "verdaderos_negativos": 3,
                        "falsos_positivos": 1,
                        "falsos_negativos": 2,
                        "verdaderos_positivos": 2,
                    },
                },
                "ruta": (
                    "random_forest.joblib"
                ),
            },
        }

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )

        response = self.client.post(
            reverse(
                "torneos:administracion_ia"
            ),
            {
                "tipo_participacion": (
                    "individual"
                ),
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        mock_entrenar.assert_called_once_with(
            "individual"
        )

        self.assertIsNotNone(
            response.context[
                "comparacion"
            ]
        )

        self.assertEqual(
            response.context[
                "comparacion"
            ]["tipo"],
            "individual",
        )

    @patch(
        "torneos.services.predecir_con_mejor_modelo",
        return_value=None,
    )
    def test_administrador_genera_prediccion_desde_web(
        self,
        mock_ml,
    ):

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )

        partida = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )

        response = self.client.post(
            reverse(
                "torneos:generar_prediccion_web",
                kwargs={
                    "partida_id": (
                        partida.id_partida_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        prediccion = (
            Prediccion.objects.get(
                partida=partida
            )
        )

        self.assertEqual(
            prediccion.modelo_utilizado,
            "Baseline_Estadistico_v1",
        )

        total = (
            prediccion
            .probabilidad_participante1
            +
            prediccion
            .probabilidad_participante2
        )

        self.assertAlmostEqual(
            float(total),
            100.0,
            places=2,
        )

        mock_ml.assert_called_once_with(
            partida
        )

    def test_prediccion_sin_resultado_no_se_evalua(
        self,
    ):

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )

        partida = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )


        Prediccion.objects.create(
            partida=partida,
            probabilidad_participante1=70,
            probabilidad_participante2=30,
            modelo_utilizado=(
                "Baseline_Estadistico_v1"
            ),
        )


        response = self.client.get(
            reverse(
                "torneos:administracion_ia"
            )
        )


        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.context[
                "predicciones_evaluadas"
            ],
            0,
        )

        self.assertEqual(
            response.context[
                "aciertos_predicciones"
            ],
            0,
        )

        self.assertEqual(
            response.context[
                "exactitud_historica"
            ],
            0,
        )

        self.assertEqual(
            response.context[
                "rendimiento_modelos"
            ],
            [],
        )

    def test_prediccion_con_resultado_acertado(
        self,
    ):

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )

        partida = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )


        Prediccion.objects.create(
            partida=partida,
            probabilidad_participante1=70,
            probabilidad_participante2=30,
            modelo_utilizado=(
                "Baseline_Estadistico_v1"
            ),
        )


        Resultado.objects.create(
            partida=partida,
            marcador_participante1=1,
            marcador_participante2=0,
        )


        response = self.client.get(
            reverse(
                "torneos:administracion_ia"
            )
        )


        self.assertEqual(
            response.context[
                "predicciones_evaluadas"
            ],
            1,
        )

        self.assertEqual(
            response.context[
                "aciertos_predicciones"
            ],
            1,
        )

        self.assertAlmostEqual(
            response.context[
                "exactitud_historica"
            ],
            100.0,
        )

    def test_prediccion_con_resultado_incorrecto(
        self,
    ):

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )

        partida = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )


        Prediccion.objects.create(
            partida=partida,
            probabilidad_participante1=70,
            probabilidad_participante2=30,
            modelo_utilizado=(
                "Random_Forest_Equipo_v1"
            ),
        )


        Resultado.objects.create(
            partida=partida,
            marcador_participante1=0,
            marcador_participante2=1,
        )


        response = self.client.get(
            reverse(
                "torneos:administracion_ia"
            )
        )


        self.assertEqual(
            response.context[
                "predicciones_evaluadas"
            ],
            1,
        )

        self.assertEqual(
            response.context[
                "aciertos_predicciones"
            ],
            0,
        )

        self.assertAlmostEqual(
            response.context[
                "exactitud_historica"
            ],
            0.0,
        )

    def test_rendimiento_historico_se_agrupa_por_modelo(
        self,
    ):

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )


        partida_1 = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )

        partida_2 = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=2,
            )
            .first()
        )


        Prediccion.objects.create(
            partida=partida_1,
            probabilidad_participante1=70,
            probabilidad_participante2=30,
            modelo_utilizado=(
                "Baseline_Estadistico_v1"
            ),
        )

        Prediccion.objects.create(
            partida=partida_2,
            probabilidad_participante1=40,
            probabilidad_participante2=60,
            modelo_utilizado=(
                "Random_Forest_Equipo_v1"
            ),
        )


        Resultado.objects.create(
            partida=partida_1,
            marcador_participante1=1,
            marcador_participante2=0,
        )

        Resultado.objects.create(
            partida=partida_2,
            marcador_participante1=1,
            marcador_participante2=0,
        )


        response = self.client.get(
            reverse(
                "torneos:administracion_ia"
            )
        )


        self.assertEqual(
            response.context[
                "predicciones_evaluadas"
            ],
            2,
        )

        self.assertEqual(
            response.context[
                "aciertos_predicciones"
            ],
            1,
        )

        self.assertAlmostEqual(
            response.context[
                "exactitud_historica"
            ],
            50.0,
        )


        rendimiento = {
            elemento["modelo"]: elemento
            for elemento
            in response.context[
                "rendimiento_modelos"
            ]
        }


        self.assertIn(
            "Baseline_Estadistico_v1",
            rendimiento,
        )

        self.assertIn(
            "Random_Forest_Equipo_v1",
            rendimiento,
        )


        baseline = rendimiento[
            "Baseline_Estadistico_v1"
        ]

        random_forest = rendimiento[
            "Random_Forest_Equipo_v1"
        ]


        self.assertEqual(
            baseline["evaluadas"],
            1,
        )

        self.assertEqual(
            baseline["aciertos"],
            1,
        )

        self.assertAlmostEqual(
            baseline["exactitud"],
            100.0,
        )


        self.assertEqual(
            random_forest["evaluadas"],
            1,
        )

        self.assertEqual(
            random_forest["aciertos"],
            0,
        )

        self.assertAlmostEqual(
            random_forest["exactitud"],
            0.0,
        )

    def test_prediccion_posterior_al_resultado_no_se_evalua(
        self,
    ):

        self.client.login(
            username="organizador_ia",
            password="PruebaSegura123!",
        )


        partida = (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )


        prediccion = Prediccion.objects.create(
            partida=partida,
            probabilidad_participante1=70,
            probabilidad_participante2=30,
            modelo_utilizado=(
                "Baseline_Estadistico_v1"
            ),
        )


        resultado = Resultado.objects.create(
            partida=partida,
            marcador_participante1=1,
            marcador_participante2=0,
        )


        fecha_posterior = (
            resultado.fecha_registro
            + timedelta(seconds=1)
        )


        Prediccion.objects.filter(
            pk=prediccion.pk
        ).update(
            fecha_prediccion=fecha_posterior
        )


        response = self.client.get(
            reverse(
                "torneos:administracion_ia"
            )
        )


        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.context[
                "predicciones_evaluadas"
            ],
            0,
        )

        self.assertEqual(
            response.context[
                "aciertos_predicciones"
            ],
            0,
        )

        self.assertEqual(
            response.context[
                "exactitud_historica"
            ],
            0,
        )

        self.assertEqual(
            response.context[
                "rendimiento_modelos"
            ],
            [],
        )

class AdministracionTorneosTests(TestCase):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.administrador = (
            Usuario.objects.create_user(
                username="admin_torneos",
                email="admin_torneos@example.com",
                password="PruebaSegura123!",
                is_active=True,
                is_staff=True,
            )
        )

        self.usuario_jugador = (
            Usuario.objects.create_user(
                username="jugador_panel",
                email="jugador_panel@example.com",
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
                is_staff=False,
                is_superuser=False,
            )
        )

        self.jugador = Jugador.objects.create(
            usuario=self.usuario_jugador,
            alias="JugadorPanel",
            pais="Puerto Rico",
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Administración",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )


    def iniciar_sesion_administrador(self):

        return self.client.login(
            username="admin_torneos",
            password="PruebaSegura123!",
        )


    def datos_torneo(
        self,
        tipo_participacion="individual",
        max_jugadores_equipo="",
    ):

        ahora = timezone.now()

        return {
            "videojuego": (
                self.videojuego.pk
            ),
            "nombre": "Torneo Administración",
            "descripcion": (
                "Torneo creado desde pruebas."
            ),
            "premio": "$500",
            "fecha_inicio": (
                ahora
                + timedelta(days=7)
            ).strftime(
                "%Y-%m-%dT%H:%M"
            ),
            "fecha_fin": (
                ahora
                + timedelta(days=8)
            ).strftime(
                "%Y-%m-%dT%H:%M"
            ),
            "modalidad": "online",
            "max_participantes": 8,
            "tipo_participacion": (
                tipo_participacion
            ),
            "max_jugadores_equipo": (
                max_jugadores_equipo
            ),
        }


    def test_administrador_puede_ver_panel_torneos(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.get(
            reverse(
                "torneos:administracion_torneos"
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_jugador_no_puede_ver_panel_torneos(
        self
    ):

        self.client.login(
            username="jugador_panel",
            password="PruebaSegura123!",
        )

        response = self.client.get(
            reverse(
                "torneos:administracion_torneos"
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )


    def test_administrador_crea_torneo_individual(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:"
                "crear_torneo_administracion"
            ),
            self.datos_torneo(),
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        torneo = Torneo.objects.get(
            nombre="Torneo Administración"
        )

        self.assertEqual(
            torneo.tipo_participacion,
            "individual",
        )

        self.assertEqual(
            torneo.estado,
            "borrador",
        )

        self.assertEqual(
            torneo.organizador,
            self.administrador,
        )

        self.assertIsNone(
            torneo.max_jugadores_equipo
        )


    def test_administrador_crea_torneo_equipos(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:"
                "crear_torneo_administracion"
            ),
            self.datos_torneo(
                tipo_participacion="equipos",
                max_jugadores_equipo=5,
            ),
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        torneo = Torneo.objects.get(
            nombre="Torneo Administración"
        )

        self.assertEqual(
            torneo.tipo_participacion,
            "equipos",
        )

        self.assertEqual(
            torneo.max_jugadores_equipo,
            5,
        )

        self.assertEqual(
            torneo.estado,
            "borrador",
        )


    def test_torneo_equipos_requiere_maximo_jugadores(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:"
                "crear_torneo_administracion"
            ),
            self.datos_torneo(
                tipo_participacion="equipos",
                max_jugadores_equipo="",
            ),
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertFalse(
            Torneo.objects.filter(
                nombre="Torneo Administración"
            ).exists()
        )

        self.assertIn(
            "max_jugadores_equipo",
            response.context["form"].errors,
        )

class FlujoAdministrativoTorneosTests(
    TestCase
):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.administrador = (
            Usuario.objects.create_user(
                username="admin_flujo",
                email="admin_flujo@example.com",
                password="PruebaSegura123!",
                is_active=True,
                is_staff=True,
            )
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Flujo Administrativo",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.administrador,
            nombre="Torneo Flujo Administrativo",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=8,
            estado="borrador",
            tipo_participacion="individual",
        )

        self.jugadores = []

        for numero in range(1, 6):

            usuario = Usuario.objects.create_user(
                username=f"flujo_jugador_{numero}",
                email=(
                    f"flujo_jugador_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
            )

            jugador = Jugador.objects.create(
                usuario=usuario,
                alias=f"FlujoJugador{numero}",
                pais="Puerto Rico",
            )

            self.jugadores.append(
                jugador
            )


    def iniciar_sesion_administrador(self):

        return self.client.login(
            username="admin_flujo",
            password="PruebaSegura123!",
        )


    def abrir_inscripciones_directamente(
        self
    ):

        self.torneo.estado = (
            "inscripciones_abiertas"
        )

        self.torneo.save(
            update_fields=["estado"]
        )


    def crear_inscripcion(
        self,
        jugador,
        estado="pendiente",
    ):

        return Inscripcion.objects.create(
            torneo=self.torneo,
            jugador=jugador,
            estado=estado,
        )


    def test_administrador_abre_inscripciones(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:"
                "abrir_inscripciones_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.torneo.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "inscripciones_abiertas",
        )


    def test_administrador_aprueba_inscripcion(
        self
    ):

        self.abrir_inscripciones_directamente()

        inscripcion = self.crear_inscripcion(
            self.jugadores[0]
        )

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:"
                "aprobar_inscripcion_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    ),
                    "inscripcion_id": (
                        inscripcion.id_inscripcion_pk
                    ),
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        inscripcion.refresh_from_db()

        self.assertEqual(
            inscripcion.estado,
            "aprobada",
        )


    def test_administrador_rechaza_inscripcion(
        self
    ):

        self.abrir_inscripciones_directamente()

        inscripcion = self.crear_inscripcion(
            self.jugadores[0]
        )

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:"
                "rechazar_inscripcion_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    ),
                    "inscripcion_id": (
                        inscripcion.id_inscripcion_pk
                    ),
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        inscripcion.refresh_from_db()

        self.assertEqual(
            inscripcion.estado,
            "cancelada",
        )


    def test_no_inicia_con_inscripciones_pendientes(
        self
    ):

        self.abrir_inscripciones_directamente()

        for jugador in self.jugadores[:4]:

            self.crear_inscripcion(
                jugador,
                estado="aprobada",
            )

        self.crear_inscripcion(
            self.jugadores[4],
            estado="pendiente",
        )

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:iniciar_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.torneo.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "inscripciones_abiertas",
        )


    def test_no_inicia_con_menos_de_cuatro_aprobados(
        self
    ):

        self.abrir_inscripciones_directamente()

        for jugador in self.jugadores[:3]:

            self.crear_inscripcion(
                jugador,
                estado="aprobada",
            )

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:iniciar_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.torneo.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "inscripciones_abiertas",
        )


    def test_inicia_con_cuatro_aprobados(
        self
    ):

        self.abrir_inscripciones_directamente()

        for jugador in self.jugadores[:4]:

            self.crear_inscripcion(
                jugador,
                estado="aprobada",
            )

        self.iniciar_sesion_administrador()

        response = self.client.post(
            reverse(
                "torneos:iniciar_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.torneo.refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "en_curso",
        )

class GeneracionBracketAdministracionTests(
    TestCase
):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.administrador = (
            Usuario.objects.create_user(
                username="admin_bracket_web",
                email=(
                    "admin_bracket_web"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
                is_staff=True,
            )
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Bracket Web",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.administrador,
            nombre="Torneo Bracket Web",
            fecha_inicio=(
                ahora + timedelta(days=7)
            ),
            fecha_fin=(
                ahora + timedelta(days=8)
            ),
            modalidad="online",
            max_participantes=4,
            estado="en_curso",
            tipo_participacion="individual",
        )

        self.jugadores = []

        for numero in range(1, 5):

            usuario = Usuario.objects.create_user(
                username=(
                    f"bracket_web_{numero}"
                ),
                email=(
                    f"bracket_web_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
            )

            jugador = Jugador.objects.create(
                usuario=usuario,
                alias=f"BracketWeb{numero}",
                pais="Puerto Rico",
            )

            self.jugadores.append(
                jugador
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                jugador=jugador,
                estado="aprobada",
            )


    def iniciar_sesion_administrador(self):

        return self.client.login(
            username="admin_bracket_web",
            password="PruebaSegura123!",
        )


    def url_generar_bracket(self):

        return reverse(
            "torneos:generar_bracket_torneo",
            kwargs={
                "torneo_id": (
                    self.torneo.id_torneo_pk
                )
            },
        )


    def test_administrador_puede_ver_generador(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.get(
            self.url_generar_bracket()
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_no_genera_bracket_si_torneo_no_esta_en_curso(
        self
    ):

        self.torneo.estado = (
            "inscripciones_abiertas"
        )

        self.torneo.save(
            update_fields=["estado"]
        )

        self.iniciar_sesion_administrador()

        response = self.client.post(
            self.url_generar_bracket(),
            {
                "tipo": "eliminacion_simple",
                "mejor_de": "3",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Bracket.objects.filter(
                torneo=self.torneo
            ).exists()
        )


    def test_genera_eliminacion_simple_bo3_desde_web(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.post(
            self.url_generar_bracket(),
            {
                "tipo": "eliminacion_simple",
                "mejor_de": "3",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        bracket = Bracket.objects.get(
            torneo=self.torneo
        )

        self.assertEqual(
            bracket.tipo,
            "eliminacion_simple",
        )

        self.assertEqual(
            bracket.mejor_de,
            3,
        )

        self.assertEqual(
            Partida.objects.filter(
                bracket=bracket
            ).count(),
            9,
        )


    def test_no_permite_generar_bracket_duplicado(
        self
    ):

        self.iniciar_sesion_administrador()

        datos = {
            "tipo": "eliminacion_simple",
            "mejor_de": "3",
        }

        self.client.post(
            self.url_generar_bracket(),
            datos,
        )

        self.client.post(
            self.url_generar_bracket(),
            datos,
        )

        self.assertEqual(
            Bracket.objects.filter(
                torneo=self.torneo
            ).count(),
            1,
        )

        bracket = Bracket.objects.get(
            torneo=self.torneo
        )

        self.assertEqual(
            Partida.objects.filter(
                bracket=bracket
            ).count(),
            9,
        )


    def test_genera_eliminacion_doble_bo3_desde_web(
        self
    ):

        self.iniciar_sesion_administrador()

        response = self.client.post(
            self.url_generar_bracket(),
            {
                "tipo": "eliminacion_doble",
                "mejor_de": "3",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        bracket = Bracket.objects.get(
            torneo=self.torneo
        )

        self.assertEqual(
            bracket.tipo,
            "eliminacion_doble",
        )

        self.assertEqual(
            bracket.mejor_de,
            3,
        )

        self.assertEqual(
            Partida.objects.filter(
                bracket=bracket
            ).count(),
            21,
        )

class RegistroResultadosAdministracionTests(
    TestCase
):

    def setUp(self):

        self.rol_jugador = Rol.objects.create(
            nombre="Jugador",
            descripcion="Rol de jugador.",
        )

        self.administrador = (
            Usuario.objects.create_user(
                username="admin_resultados",
                email=(
                    "admin_resultados"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
                is_staff=True,
            )
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Resultados Web",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.administrador,
            nombre="Torneo Resultados Web",
            fecha_inicio=(
                ahora - timedelta(hours=1)
            ),
            fecha_fin=(
                ahora + timedelta(days=1)
            ),
            modalidad="online",
            max_participantes=4,
            estado="en_curso",
            tipo_participacion="individual",
        )

        self.jugadores = []

        for numero in range(1, 5):

            usuario = Usuario.objects.create_user(
                username=(
                    f"resultado_web_{numero}"
                ),
                email=(
                    f"resultado_web_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                rol=self.rol_jugador,
                is_active=True,
            )

            jugador = Jugador.objects.create(
                usuario=usuario,
                alias=f"ResultadoWeb{numero}",
                pais="Puerto Rico",
            )

            self.jugadores.append(
                jugador
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                jugador=jugador,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_simple",
            mejor_de=3,
        )

        generar_bracket_eliminacion_simple(
            self.bracket
        )


    def iniciar_sesion_administrador(self):

        return self.client.login(
            username="admin_resultados",
            password="PruebaSegura123!",
        )


    def obtener_juegos_serie(
        self,
        numero_serie,
    ):

        return list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=numero_serie,
            )
            .order_by("ronda")
        )


    def registrar_resultado(
        self,
        partida,
        marcador1,
        marcador2,
    ):

        return self.client.post(
            reverse(
                "torneos:"
                "registrar_resultado_partida",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    ),
                    "partida_id": (
                        partida.id_partida_pk
                    ),
                },
            ),
            {
                "marcador_participante1": (
                    marcador1
                ),
                "marcador_participante2": (
                    marcador2
                ),
            },
        )


    def test_no_permite_juego_dos_antes_del_uno(
        self
    ):

        self.iniciar_sesion_administrador()

        juegos = self.obtener_juegos_serie(
            numero_serie=1
        )

        response = self.registrar_resultado(
            juegos[1],
            3,
            1,
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Resultado.objects.filter(
                partida=juegos[1]
            ).exists()
        )


    def test_registra_primer_juego_desde_web(
        self
    ):

        self.iniciar_sesion_administrador()

        juegos = self.obtener_juegos_serie(
            numero_serie=1
        )

        response = self.registrar_resultado(
            juegos[0],
            3,
            2,
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        resultado = Resultado.objects.get(
            partida=juegos[0]
        )

        self.assertEqual(
            resultado.marcador_participante1,
            3,
        )

        self.assertEqual(
            resultado.marcador_participante2,
            2,
        )


    def test_serie_2_0_cancela_tercer_juego(
        self
    ):

        self.iniciar_sesion_administrador()

        juegos = self.obtener_juegos_serie(
            numero_serie=1
        )

        self.registrar_resultado(
            juegos[0],
            3,
            1,
        )

        self.registrar_resultado(
            juegos[1],
            3,
            0,
        )

        juegos[2].refresh_from_db()

        self.assertEqual(
            juegos[2].estado,
            "cancelada",
        )

        self.assertFalse(
            Resultado.objects.filter(
                partida=juegos[2]
            ).exists()
        )

        participantes_final = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
            )
        )

        self.assertEqual(
            participantes_final.count(),
            1,
        )


    def test_serie_1_1_permite_tercer_juego(
        self
    ):

        self.iniciar_sesion_administrador()

        juegos = self.obtener_juegos_serie(
            numero_serie=1
        )

        self.registrar_resultado(
            juegos[0],
            3,
            1,
        )

        self.registrar_resultado(
            juegos[1],
            1,
            3,
        )

        self.assertFalse(
            Resultado.objects.filter(
                partida=juegos[2]
            ).exists()
        )

        response = self.registrar_resultado(
            juegos[2],
            4,
            2,
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertTrue(
            Resultado.objects.filter(
                partida=juegos[2]
            ).exists()
        )

        participantes_final = (
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
            )
        )

        self.assertEqual(
            participantes_final.count(),
            1,
        )


    def test_torneo_completo_desde_web_finaliza(
        self
    ):

        self.iniciar_sesion_administrador()

        # Semifinal 1: 2-0.
        juegos_serie_1 = (
            self.obtener_juegos_serie(
                numero_serie=1
            )
        )

        self.registrar_resultado(
            juegos_serie_1[0],
            3,
            1,
        )

        self.registrar_resultado(
            juegos_serie_1[1],
            3,
            0,
        )

        # Semifinal 2: 2-0.
        juegos_serie_2 = (
            self.obtener_juegos_serie(
                numero_serie=2
            )
        )

        self.registrar_resultado(
            juegos_serie_2[0],
            4,
            2,
        )

        self.registrar_resultado(
            juegos_serie_2[1],
            3,
            1,
        )

        # La final ya debe tener
        # dos participantes.
        participantes_final = list(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
            )
            .select_related("jugador")
            .order_by("posicion")
        )

        self.assertEqual(
            len(participantes_final),
            2,
        )

        campeon_esperado = (
            participantes_final[0].jugador
        )

        # Final: participante 1 gana 2-0.
        juegos_final = (
            self.obtener_juegos_serie(
                numero_serie=3
            )
        )

        self.registrar_resultado(
            juegos_final[0],
            5,
            2,
        )

        self.registrar_resultado(
            juegos_final[1],
            3,
            1,
        )

        self.torneo.refresh_from_db()
        self.bracket.refresh_from_db()
        juegos_final[2].refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "finalizado",
        )

        self.assertEqual(
            self.bracket.estado,
            "finalizado",
        )

        self.assertEqual(
            juegos_final[2].estado,
            "cancelada",
        )

        estados_campeon = set(
            ParticipacionPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                jugador=campeon_esperado,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        self.assertIn(
            "campeon",
            estados_campeon,
        )

        # Después de finalizar no se debe
        # poder registrar el juego cancelado.
        self.registrar_resultado(
            juegos_final[2],
            9,
            1,
        )

        self.assertFalse(
            Resultado.objects.filter(
                partida=juegos_final[2]
            ).exists()
        )

        # La vista pública debe mostrar
        # al campeón.
        response = self.client.get(
            reverse(
                "torneos:detalle_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertContains(
            response,
            "Campeón del torneo",
        )

        self.assertContains(
            response,
            campeon_esperado.alias,
        )

class RegistroResultadosEquiposAdministracionTests(
    TestCase
):

    def setUp(self):

        self.administrador = (
            Usuario.objects.create_user(
                username="admin_resultados_equipos",
                email=(
                    "admin_resultados_equipos"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
                is_staff=True,
            )
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego Resultados Equipos",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.administrador,
            nombre="Torneo Resultados Equipos",
            fecha_inicio=(
                ahora - timedelta(hours=1)
            ),
            fecha_fin=(
                ahora + timedelta(days=1)
            ),
            modalidad="online",
            max_participantes=4,
            estado="en_curso",
            tipo_participacion="equipos",
        )

        self.equipos = []

        for numero in range(1, 5):

            equipo = Equipo.objects.create(
                nombre=f"EquipoResultado{numero}"
            )

            self.equipos.append(
                equipo
            )

            usuario = Usuario.objects.create_user(
                username=(
                    f"resultado_equipo_{numero}"
                ),
                email=(
                    f"resultado_equipo_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
            )

            Jugador.objects.create(
                usuario=usuario,
                equipo=equipo,
                alias=f"MiembroResultado{numero}",
                pais="Puerto Rico",
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                equipo=equipo,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_simple",
            mejor_de=3,
        )

        generar_bracket_eliminacion_simple(
            self.bracket
        )


    def iniciar_sesion_administrador(self):

        return self.client.login(
            username="admin_resultados_equipos",
            password="PruebaSegura123!",
        )


    def obtener_juegos_serie(
        self,
        numero_serie,
    ):

        return list(
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=numero_serie,
            )
            .order_by("ronda")
        )


    def registrar_resultado(
        self,
        partida,
        marcador1,
        marcador2,
    ):

        return self.client.post(
            reverse(
                "torneos:"
                "registrar_resultado_partida",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    ),
                    "partida_id": (
                        partida.id_partida_pk
                    ),
                },
            ),
            {
                "marcador_participante1": (
                    marcador1
                ),
                "marcador_participante2": (
                    marcador2
                ),
            },
        )


    def test_registra_resultado_equipo_desde_web(
        self
    ):

        self.iniciar_sesion_administrador()

        juegos = self.obtener_juegos_serie(
            numero_serie=1
        )

        response = self.registrar_resultado(
            juegos[0],
            3,
            2,
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        resultado = Resultado.objects.get(
            partida=juegos[0]
        )

        self.assertEqual(
            resultado.marcador_participante1,
            3,
        )

        self.assertEqual(
            resultado.marcador_participante2,
            2,
        )


    def test_serie_equipos_2_0_cancela_tercer_juego(
        self
    ):

        self.iniciar_sesion_administrador()

        juegos = self.obtener_juegos_serie(
            numero_serie=1
        )

        self.registrar_resultado(
            juegos[0],
            3,
            1,
        )

        self.registrar_resultado(
            juegos[1],
            3,
            0,
        )

        juegos[2].refresh_from_db()

        self.assertEqual(
            juegos[2].estado,
            "cancelada",
        )

        self.assertFalse(
            Resultado.objects.filter(
                partida=juegos[2]
            ).exists()
        )

        participantes_final = (
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
            )
        )

        self.assertEqual(
            participantes_final.count(),
            1,
        )


    def test_torneo_equipos_completo_desde_web_finaliza(
        self
    ):

        self.iniciar_sesion_administrador()

        # Semifinal 1.
        juegos_serie_1 = (
            self.obtener_juegos_serie(
                numero_serie=1
            )
        )

        self.registrar_resultado(
            juegos_serie_1[0],
            3,
            1,
        )

        self.registrar_resultado(
            juegos_serie_1[1],
            3,
            0,
        )

        # Semifinal 2.
        juegos_serie_2 = (
            self.obtener_juegos_serie(
                numero_serie=2
            )
        )

        self.registrar_resultado(
            juegos_serie_2[0],
            4,
            2,
        )

        self.registrar_resultado(
            juegos_serie_2[1],
            3,
            1,
        )

        participantes_final = list(
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                partida__ronda=1,
            )
            .select_related("equipo")
            .order_by("posicion")
        )

        self.assertEqual(
            len(participantes_final),
            2,
        )

        campeon_esperado = (
            participantes_final[0].equipo
        )

        # Final.
        juegos_final = (
            self.obtener_juegos_serie(
                numero_serie=3
            )
        )

        self.registrar_resultado(
            juegos_final[0],
            5,
            2,
        )

        self.registrar_resultado(
            juegos_final[1],
            3,
            1,
        )

        self.torneo.refresh_from_db()
        self.bracket.refresh_from_db()
        juegos_final[2].refresh_from_db()

        self.assertEqual(
            self.torneo.estado,
            "finalizado",
        )

        self.assertEqual(
            self.bracket.estado,
            "finalizado",
        )

        self.assertEqual(
            juegos_final[2].estado,
            "cancelada",
        )

        estados_campeon = set(
            ParticipacionEquipoPartida.objects
            .filter(
                partida__bracket=self.bracket,
                partida__numero=3,
                equipo=campeon_esperado,
            )
            .values_list(
                "estado",
                flat=True,
            )
        )

        self.assertIn(
            "campeon",
            estados_campeon,
        )

        response = self.client.get(
            reverse(
                "torneos:detalle_torneo",
                kwargs={
                    "torneo_id": (
                        self.torneo.id_torneo_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertContains(
            response,
            "Campeón del torneo",
        )

        self.assertContains(
            response,
            campeon_esperado.nombre,
        )

class PrediccionIAFinalTests(TestCase):

    def setUp(self):

        self.administrador = (
            Usuario.objects.create_user(
                username="admin_ia_final",
                email="admin_ia_final@example.com",
                password="PruebaSegura123!",
                is_active=True,
                is_staff=True,
            )
        )

        self.videojuego = Videojuego.objects.create(
            nombre="Juego IA Final",
            genero="Competitivo",
            plataforma="PC",
            estado="activo",
        )

        ahora = timezone.now()

        self.torneo = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.administrador,
            nombre="Torneo IA Final Equipos",
            fecha_inicio=(
                ahora - timedelta(hours=1)
            ),
            fecha_fin=(
                ahora + timedelta(days=1)
            ),
            modalidad="online",
            max_participantes=2,
            estado="en_curso",
            tipo_participacion="equipos",
            max_jugadores_equipo=5,
        )

        self.equipos = []

        for numero in range(1, 3):

            equipo = Equipo.objects.create(
                nombre=f"Equipo IA Final {numero}",
            )

            self.equipos.append(
                equipo
            )

            usuario = Usuario.objects.create_user(
                username=f"ia_final_equipo_{numero}",
                email=(
                    f"ia_final_equipo_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
            )

            Jugador.objects.create(
                usuario=usuario,
                equipo=equipo,
                alias=f"MiembroIAFinal{numero}",
                pais="Puerto Rico",
            )

            Inscripcion.objects.create(
                torneo=self.torneo,
                equipo=equipo,
                estado="aprobada",
            )

        self.bracket = Bracket.objects.create(
            torneo=self.torneo,
            tipo="eliminacion_simple",
            mejor_de=3,
        )

        generar_bracket_eliminacion_simple(
            self.bracket
        )


    def obtener_primera_partida(self):

        return (
            Partida.objects
            .filter(
                bracket=self.bracket,
                numero=1,
                ronda=1,
            )
            .first()
        )


    @patch(
        "torneos.services.predecir_con_mejor_modelo",
        return_value={
            "probabilidad_participante1": 72,
            "probabilidad_participante2": 28,
            "modelo_utilizado": (
                "Random_Forest_Equipo_v1"
            ),
        },
    )
    def test_usa_prediccion_ml_si_modelo_disponible(
        self,
        mock_ml,
    ):

        partida = self.obtener_primera_partida()

        prediccion = generar_prediccion(
            partida
        )

        self.assertEqual(
            prediccion.modelo_utilizado,
            "Random_Forest_Equipo_v1",
        )

        self.assertAlmostEqual(
            float(
                prediccion
                .probabilidad_participante1
            ),
            72.0,
            places=2,
        )

        self.assertAlmostEqual(
            float(
                prediccion
                .probabilidad_participante2
            ),
            28.0,
            places=2,
        )

        self.assertAlmostEqual(
            float(
                prediccion
                .probabilidad_participante1
                +
                prediccion
                .probabilidad_participante2
            ),
            100.0,
            places=2,
        )

        mock_ml.assert_called_once_with(
            partida
        )


    def test_no_genera_prediccion_si_partida_ya_tiene_resultado(
        self
    ):

        self.client.login(
            username="admin_ia_final",
            password="PruebaSegura123!",
        )

        partida = self.obtener_primera_partida()

        Resultado.objects.create(
            partida=partida,
            marcador_participante1=1,
            marcador_participante2=0,
        )

        self.torneo.refresh_from_db()

        # BO3: un solo juego todavía
        # no debe finalizar el torneo.
        self.assertEqual(
            self.torneo.estado,
            "en_curso",
        )

        response = self.client.post(
            reverse(
                "torneos:generar_prediccion_web",
                kwargs={
                    "partida_id": (
                        partida.id_partida_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertFalse(
            Prediccion.objects.filter(
                partida=partida
            ).exists()
        )


    @patch(
        "torneos.services.predecir_con_mejor_modelo",
        return_value={
            "probabilidad_participante1": 64,
            "probabilidad_participante2": 36,
            "modelo_utilizado": (
                "Regresion_Logistica_Jugador_v1"
            ),
        },
    )
    def test_prediccion_ml_individual_desde_web(
        self,
        mock_ml,
    ):

        ahora = timezone.now()

        torneo_individual = Torneo.objects.create(
            videojuego=self.videojuego,
            organizador=self.administrador,
            nombre="Torneo IA Final Individual",
            fecha_inicio=(
                ahora - timedelta(hours=1)
            ),
            fecha_fin=(
                ahora + timedelta(days=1)
            ),
            modalidad="online",
            max_participantes=2,
            estado="en_curso",
            tipo_participacion="individual",
        )

        jugadores = []

        for numero in range(1, 3):

            usuario = Usuario.objects.create_user(
                username=(
                    f"ia_final_individual_{numero}"
                ),
                email=(
                    f"ia_final_individual_{numero}"
                    "@example.com"
                ),
                password="PruebaSegura123!",
                is_active=True,
            )

            jugador = Jugador.objects.create(
                usuario=usuario,
                alias=f"IAIndividual{numero}",
                pais="Puerto Rico",
            )

            jugadores.append(
                jugador
            )

            Inscripcion.objects.create(
                torneo=torneo_individual,
                jugador=jugador,
                estado="aprobada",
            )

        bracket_individual = (
            Bracket.objects.create(
                torneo=torneo_individual,
                tipo="eliminacion_simple",
                mejor_de=1,
            )
        )

        generar_bracket_eliminacion_simple(
            bracket_individual
        )

        partida = (
            Partida.objects
            .filter(
                bracket=bracket_individual,
                numero=1,
                ronda=1,
            )
            .first()
        )

        self.client.login(
            username="admin_ia_final",
            password="PruebaSegura123!",
        )

        response = self.client.post(
            reverse(
                "torneos:generar_prediccion_web",
                kwargs={
                    "partida_id": (
                        partida.id_partida_pk
                    )
                },
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        prediccion = Prediccion.objects.get(
            partida=partida
        )

        self.assertEqual(
            prediccion.modelo_utilizado,
            "Regresion_Logistica_Jugador_v1",
        )

        self.assertAlmostEqual(
            float(
                prediccion
                .probabilidad_participante1
            ),
            64.0,
            places=2,
        )

        self.assertAlmostEqual(
            float(
                prediccion
                .probabilidad_participante2
            ),
            36.0,
            places=2,
        )

        mock_ml.assert_called_once_with(
            partida
        )