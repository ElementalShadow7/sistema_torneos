import joblib
import pandas as pd

from django.conf import settings

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
)

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from usuarios.models import Estadistica

from .models import (
    Resultado,
    ParticipacionPartida,
    ParticipacionEquipoPartida,
)

MINIMO_MUESTRAS = 30

NOMBRE_MODELO_RF_JUGADOR = (
    "Random_Forest_Jugador_v1"
)

NOMBRE_MODELO_RF_EQUIPO = (
    "Random_Forest_Equipo_v1"
)

DIRECTORIO_MODELOS = (
    settings.BASE_DIR / "ml_models"
)

COLUMNAS_MODELO = [
    "diferencia_tasa",
    "diferencia_experiencia",
    "diferencia_victorias",
    "diferencia_derrotas",
]


def crear_historial_vacio():
    return {
        "victorias": 0,
        "derrotas": 0,
        "partidas": 0,
    }


def calcular_tasa_historica(historial):

    victorias = historial["victorias"]
    partidas = historial["partidas"]

    return (
        (victorias + 1)
        / (partidas + 2)
    ) * 100


def construir_dataset_historico(
    tipo_participacion
):

    if tipo_participacion not in (
        "individual",
        "equipos",
    ):
        raise ValueError(
            "El tipo de participación debe ser "
            "'individual' o 'equipos'."
        )

    resultados = list(
        Resultado.objects
        .select_related(
            "partida__bracket__torneo"
        )
        .all()
    )

    resultados.sort(
        key=lambda resultado: (
            resultado.partida.fecha_hora
            or resultado.fecha_registro,
            resultado.id_resultado_pk,
        )
    )

    historiales = {}
    filas = []

    for resultado in resultados:

        partida = resultado.partida
        torneo = partida.bracket.torneo

        if (
            torneo.tipo_participacion
            != tipo_participacion
        ):
            continue

        if tipo_participacion == "individual":

            participaciones = list(
                ParticipacionPartida.objects
                .filter(partida=partida)
                .order_by("posicion")
            )

        else:

            participaciones = list(
                ParticipacionEquipoPartida.objects
                .filter(partida=partida)
                .order_by("posicion")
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

        if tipo_participacion == "individual":

            id1 = participante1.jugador_id
            id2 = participante2.jugador_id

        else:

            id1 = participante1.equipo_id
            id2 = participante2.equipo_id

        if id1 not in historiales:
            historiales[id1] = (
                crear_historial_vacio()
            )

        if id2 not in historiales:
            historiales[id2] = (
                crear_historial_vacio()
            )

        historial1 = historiales[id1]
        historial2 = historiales[id2]

        tasa1 = calcular_tasa_historica(
            historial1
        )

        tasa2 = calcular_tasa_historica(
            historial2
        )

        fila = {
            "resultado_id": (
                resultado.id_resultado_pk
            ),

            "participante1_id": id1,

            "participante2_id": id2,

            "victorias_previas_p1": (
                historial1["victorias"]
            ),

            "victorias_previas_p2": (
                historial2["victorias"]
            ),

            "derrotas_previas_p1": (
                historial1["derrotas"]
            ),

            "derrotas_previas_p2": (
                historial2["derrotas"]
            ),

            "partidas_previas_p1": (
                historial1["partidas"]
            ),

            "partidas_previas_p2": (
                historial2["partidas"]
            ),

            "tasa_victorias_p1": tasa1,

            "tasa_victorias_p2": tasa2,

            "diferencia_tasa": (
                tasa1 - tasa2
            ),

            "diferencia_experiencia": (
                historial1["partidas"]
                - historial2["partidas"]
            ),

            "diferencia_victorias": (
                historial1["victorias"]
                - historial2["victorias"]
            ),

            "diferencia_derrotas": (
                historial1["derrotas"]
                - historial2["derrotas"]
            ),

            "gano_participante1": (
                1
                if (
                    resultado.marcador_participante1
                    > resultado.marcador_participante2
                )
                else 0
            ),
        }

        filas.append(fila)

        # Actualizamos el historial solamente
        # DESPUÉS de crear la fila.
        historial1["partidas"] += 1
        historial2["partidas"] += 1

        if (
            resultado.marcador_participante1
            > resultado.marcador_participante2
        ):

            historial1["victorias"] += 1
            historial2["derrotas"] += 1

        else:

            historial2["victorias"] += 1
            historial1["derrotas"] += 1

    return pd.DataFrame(filas)

def preparar_datos_modelo(df):

    datos = df.copy()

    datos["diferencia_victorias"] = (
        datos["victorias_previas_p1"]
        - datos["victorias_previas_p2"]
    )

    datos["diferencia_derrotas"] = (
        datos["derrotas_previas_p1"]
        - datos["derrotas_previas_p2"]
    )

    X = datos[COLUMNAS_MODELO]

    y = datos[
        "gano_participante1"
    ]

    return X, y

def calcular_metricas_modelo(
    y_real,
    y_predicha,
    probabilidades,
):

    probabilidades_dos_clases = [
        [
            1 - probabilidad,
            probabilidad,
        ]
        for probabilidad in probabilidades
    ]


    matriz = confusion_matrix(
        y_real,
        y_predicha,
        labels=[0, 1],
    )

    verdaderos_negativos = int(
        matriz[0][0]
    )

    falsos_positivos = int(
        matriz[0][1]
    )

    falsos_negativos = int(
        matriz[1][0]
    )

    verdaderos_positivos = int(
        matriz[1][1]
    )


    return {
        "exactitud": float(
            accuracy_score(
                y_real,
                y_predicha,
            )
        ),

        "precision": float(
            precision_score(
                y_real,
                y_predicha,
                zero_division=0,
            )
        ),

        "recall": float(
            recall_score(
                y_real,
                y_predicha,
                zero_division=0,
            )
        ),

        "f1": float(
            f1_score(
                y_real,
                y_predicha,
                zero_division=0,
            )
        ),

        "brier": float(
            brier_score_loss(
                y_real,
                probabilidades,
            )
        ),

        "log_loss": float(
            log_loss(
                y_real,
                probabilidades_dos_clases,
                labels=[0, 1],
            )
        ),

        "matriz_confusion": {
            "verdaderos_negativos": (
                verdaderos_negativos
            ),
            "falsos_positivos": (
                falsos_positivos
            ),
            "falsos_negativos": (
                falsos_negativos
            ),
            "verdaderos_positivos": (
                verdaderos_positivos
            ),
        },
    }


def crear_modelo_random_forest():
    return RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )

def calcular_probabilidad_baseline_fila(
    fila
):

    victorias1 = float(
        fila["victorias_previas_p1"]
    )

    victorias2 = float(
        fila["victorias_previas_p2"]
    )

    partidas1 = float(
        fila["partidas_previas_p1"]
    )

    partidas2 = float(
        fila["partidas_previas_p2"]
    )


    tasa1 = (
        (victorias1 + 1)
        / (partidas1 + 2)
    )

    tasa2 = (
        (victorias2 + 1)
        / (partidas2 + 2)
    )


    suma_tasas = tasa1 + tasa2

    if suma_tasas <= 0:
        return 0.5


    return (
        tasa1
        / suma_tasas
    )

def entrenar_y_comparar_modelos(
    tipo_participacion,
    minimo_muestras=MINIMO_MUESTRAS,
):

    df = construir_dataset_historico(
        tipo_participacion
    )

    if len(df) < minimo_muestras:
        return {
            "estado": "datos_insuficientes",
            "tipo": tipo_participacion,
            "muestras": len(df),
            "minimo": minimo_muestras,
        }

    X = df[
        COLUMNAS_MODELO
    ]

    y = df[
        "gano_participante1"
    ]

    corte = int(
        len(df) * 0.80
    )

    X_entrenamiento = X.iloc[:corte]
    X_prueba = X.iloc[corte:]

    y_entrenamiento = y.iloc[:corte]
    y_prueba = y.iloc[corte:]

    df_prueba = df.iloc[
        corte:
    ]

    cantidad_clase_0_prueba = int(
        (y_prueba == 0).sum()
    )

    cantidad_clase_1_prueba = int(
        (y_prueba == 1).sum()
    )

    if (
        y_entrenamiento.nunique() < 2
        or y_prueba.nunique() < 2
    ):
        return {
            "estado": "datos_insuficientes_clases",
            "tipo": tipo_participacion,
            "muestras": len(df),
            "muestras_entrenamiento": len(
                X_entrenamiento
            ),
            "muestras_prueba": len(
                X_prueba
            ),
        }

    prob_baseline = [
        calcular_probabilidad_baseline_fila(
            fila
        )
        for _, fila
        in df_prueba.iterrows()
    ]


    pred_baseline = [
        1
        if probabilidad >= 0.5
        else 0
        for probabilidad
        in prob_baseline
    ]


    metricas_baseline = (
        calcular_metricas_modelo(
            y_prueba,
            pred_baseline,
            prob_baseline,
        )
    )

    modelo_logistico = Pipeline(
        [
            (
                "escalador",
                StandardScaler(),
            ),
            (
                "clasificador",
                LogisticRegression(
                    max_iter=1000,
                    random_state=42,
                ),
            ),
        ]
    )

    modelo_logistico.fit(
        X_entrenamiento,
        y_entrenamiento,
    )

    pred_logistica = (
        modelo_logistico.predict(
            X_prueba
        )
    )

    prob_logistica = (
        modelo_logistico.predict_proba(
            X_prueba
        )[:, 1]
    )

    metricas_logistica = (
        calcular_metricas_modelo(
            y_prueba,
            pred_logistica,
            prob_logistica,
        )
    )


    modelo_random_forest = (
        crear_modelo_random_forest()
    )

    modelo_random_forest.fit(
        X_entrenamiento,
        y_entrenamiento,
    )

    pred_random_forest = (
        modelo_random_forest.predict(
            X_prueba
        )
    )

    prob_random_forest = (
        modelo_random_forest.predict_proba(
            X_prueba
        )[:, 1]
    )

    metricas_random_forest = (
        calcular_metricas_modelo(
            y_prueba,
            pred_random_forest,
            prob_random_forest,
        )
    )


    if tipo_participacion == "individual":

        nombre_logistico = (
            "Regresion_Logistica_Jugador_v1"
        )

        nombre_random_forest = (
            NOMBRE_MODELO_RF_JUGADOR
        )

    else:

        nombre_logistico = (
            "Regresion_Logistica_Equipo_v1"
        )

        nombre_random_forest = (
            NOMBRE_MODELO_RF_EQUIPO
        )


    DIRECTORIO_MODELOS.mkdir(
        parents=True,
        exist_ok=True,
    )

    ruta_logistico = (
        DIRECTORIO_MODELOS
        / f"{nombre_logistico}.joblib"
    )

    ruta_random_forest = (
        DIRECTORIO_MODELOS
        / f"{nombre_random_forest}.joblib"
    )


    paquete_logistico = {
        "modelo": modelo_logistico,
        "tipo": tipo_participacion,
        "nombre": nombre_logistico,
        "columnas": COLUMNAS_MODELO,
        "metricas": metricas_logistica,
        "metricas_baseline": (
            metricas_baseline
        ),
        "muestras_entrenamiento": len(
            X_entrenamiento
        ),
        "muestras_prueba": len(
            X_prueba
        ),
        "clase_0_prueba": (
            cantidad_clase_0_prueba
        ),

        "clase_1_prueba": (
            cantidad_clase_1_prueba
        ),
    }

    paquete_random_forest = {
        "modelo": modelo_random_forest,
        "tipo": tipo_participacion,
        "nombre": nombre_random_forest,
        "columnas": COLUMNAS_MODELO,
        "metricas": metricas_random_forest,
        "metricas_baseline": (
            metricas_baseline
        ),
        "muestras_entrenamiento": len(
            X_entrenamiento
        ),
        "muestras_prueba": len(
            X_prueba
        ),
        "clase_0_prueba": (
            cantidad_clase_0_prueba
        ),

        "clase_1_prueba": (
            cantidad_clase_1_prueba
        ),
    }


    joblib.dump(
        paquete_logistico,
        ruta_logistico,
    )

    joblib.dump(
        paquete_random_forest,
        ruta_random_forest,
    )


    return {
        "estado": "entrenado",
        "tipo": tipo_participacion,
        "muestras": len(df),
        "muestras_entrenamiento": len(
            X_entrenamiento
        ),

        "muestras_prueba": len(
            X_prueba
        ),

        "clase_0_prueba": (
            cantidad_clase_0_prueba
        ),

        "clase_1_prueba": (
            cantidad_clase_1_prueba
        ),

        "baseline_estadistico": {
            "modelo": (
                "Baseline_Estadistico_v1"
            ),
            "metricas": (
                metricas_baseline
            ),
        },

        "regresion_logistica": {
            "modelo": nombre_logistico,
            "metricas": metricas_logistica,
            "ruta": str(
                ruta_logistico
            ),
        },
        "random_forest": {
            "modelo": nombre_random_forest,
            "metricas": metricas_random_forest,
            "ruta": str(
                ruta_random_forest
            ),
        },
    }

def seleccionar_mejor_modelo(
    resultado_comparacion
):

    if not resultado_comparacion:
        return None


    if (
        resultado_comparacion.get(
            "estado"
        )
        != "entrenado"
    ):
        return None


    candidatos = []


    configuracion_candidatos = [
        (
            "baseline_estadistico",
            True,
        ),
        (
            "regresion_logistica",
            False,
        ),
        (
            "random_forest",
            False,
        ),
    ]


    for (
        clave,
        es_baseline,
    ) in configuracion_candidatos:

        candidato = (
            resultado_comparacion.get(
                clave
            )
        )

        if not candidato:
            continue


        metricas = candidato.get(
            "metricas"
        )

        if not metricas:
            continue


        candidato_normalizado = dict(
            candidato
        )

        candidato_normalizado[
            "es_baseline"
        ] = es_baseline

        candidatos.append(
            candidato_normalizado
        )


    if not candidatos:
        return None


    mejor = min(
        candidatos,
        key=lambda candidato: (
            candidato["metricas"][
                "brier"
            ],
            candidato["metricas"][
                "log_loss"
            ],
            -candidato["metricas"][
                "exactitud"
            ],
        ),
    )


    return mejor

def seleccionar_mejor_modelo_guardado(
    tipo_participacion
):

    if tipo_participacion == "individual":

        nombres_modelos = [
            "Regresion_Logistica_Jugador_v1",
            NOMBRE_MODELO_RF_JUGADOR,
        ]

    elif tipo_participacion == "equipos":

        nombres_modelos = [
            "Regresion_Logistica_Equipo_v1",
            NOMBRE_MODELO_RF_EQUIPO,
        ]

    else:

        raise ValueError(
            "El tipo de participación debe ser "
            "'individual' o 'equipos'."
        )


    candidatos_ml = []

    candidato_baseline = None


    for nombre_modelo in nombres_modelos:

        ruta = (
            DIRECTORIO_MODELOS
            / f"{nombre_modelo}.joblib"
        )

        if not ruta.exists():
            continue


        paquete = joblib.load(
            ruta
        )

        metricas = paquete.get(
            "metricas"
        )

        muestras_entrenamiento = (
            paquete.get(
                "muestras_entrenamiento",
                0,
            )
        )

        muestras_prueba = (
            paquete.get(
                "muestras_prueba",
                0,
            )
        )

        muestras_totales = (
            muestras_entrenamiento
            + muestras_prueba
        )


        if metricas is None:
            continue

        if (
            muestras_totales
            < MINIMO_MUESTRAS
        ):
            continue


        candidato_ml = dict(
            paquete
        )

        candidato_ml[
            "es_baseline"
        ] = False

        candidatos_ml.append(
            candidato_ml
        )


        if candidato_baseline is None:

            metricas_baseline = (
                paquete.get(
                    "metricas_baseline"
                )
            )

            if metricas_baseline:

                candidato_baseline = {
                    "modelo": None,
                    "tipo": (
                        tipo_participacion
                    ),
                    "nombre": (
                        "Baseline_Estadistico_v1"
                    ),
                    "metricas": (
                        metricas_baseline
                    ),
                    "muestras_entrenamiento": (
                        muestras_entrenamiento
                    ),
                    "muestras_prueba": (
                        muestras_prueba
                    ),
                    "clase_0_prueba": (
                        paquete.get(
                            "clase_0_prueba",
                            0,
                        )
                    ),
                    "clase_1_prueba": (
                        paquete.get(
                            "clase_1_prueba",
                            0,
                        )
                    ),
                    "es_baseline": True,
                }


    candidatos = list(
        candidatos_ml
    )

    if candidato_baseline is not None:

        candidatos.append(
            candidato_baseline
        )


    if not candidatos:
        return None


    mejor = min(
        candidatos,
        key=lambda candidato: (
            candidato["metricas"][
                "brier"
            ],
            candidato["metricas"][
                "log_loss"
            ],
            -candidato["metricas"][
                "exactitud"
            ],
        ),
    )


    return mejor

def predecir_con_mejor_modelo(
    partida
):

    tipo_participacion = (
        partida.bracket.torneo
        .tipo_participacion
    )

    paquete = (
        seleccionar_mejor_modelo_guardado(
            tipo_participacion
        )
    )

    if paquete is None:
        return None


    if paquete.get(
        "es_baseline",
        False,
    ):
        return None


    caracteristicas = (
        construir_caracteristicas_actuales(
            partida
        )
    )

    if caracteristicas is None:
        return None


    modelo = paquete[
        "modelo"
    ]

    probabilidades = (
        modelo.predict_proba(
            caracteristicas
        )[0]
    )


    clases = list(
        modelo.classes_
    )

    indice_clase_1 = (
        clases.index(1)
    )

    probabilidad1 = round(
        float(
            probabilidades[
                indice_clase_1
            ]
        ) * 100,
        2,
    )

    probabilidad2 = round(
        100 - probabilidad1,
        2,
    )


    return {
        "probabilidad_participante1": (
            probabilidad1
        ),
        "probabilidad_participante2": (
            probabilidad2
        ),
        "modelo_utilizado": paquete[
            "nombre"
        ],
    }

def entrenar_modelo_logistico(
    tipo_participacion,
    minimo_muestras=MINIMO_MUESTRAS
):

    if tipo_participacion not in (
        "individual",
        "equipos",
    ):
        raise ValueError(
            "El tipo de participación debe ser "
            "'individual' o 'equipos'."
        )

    df = construir_dataset_historico(
        tipo_participacion
    )

    cantidad_muestras = len(df)

    if cantidad_muestras < minimo_muestras:

        return {
            "estado": "datos_insuficientes",
            "tipo": tipo_participacion,
            "muestras": cantidad_muestras,
            "minimo": minimo_muestras,
            "modelo_guardado": False,
        }

    if (
        df["gano_participante1"]
        .nunique()
        < 2
    ):

        return {
            "estado": "clases_insuficientes",
            "tipo": tipo_participacion,
            "muestras": cantidad_muestras,
            "modelo_guardado": False,
        }

    X, y = preparar_datos_modelo(
        df
    )

    indice_corte = int(
        len(df) * 0.80
    )

    X_entrenamiento = (
        X.iloc[:indice_corte]
    )

    X_prueba = (
        X.iloc[indice_corte:]
    )

    y_entrenamiento = (
        y.iloc[:indice_corte]
    )

    y_prueba = (
        y.iloc[indice_corte:]
    )

    if y_entrenamiento.nunique() < 2:

        return {
            "estado": (
                "clases_insuficientes_entrenamiento"
            ),
            "tipo": tipo_participacion,
            "muestras": cantidad_muestras,
            "modelo_guardado": False,
        }

    modelo = Pipeline(
        [
            (
                "escalador",
                StandardScaler()
            ),
            (
                "clasificador",
                LogisticRegression(
                    max_iter=1000,
                    random_state=42,
                )
            ),
        ]
    )

    modelo.fit(
        X_entrenamiento,
        y_entrenamiento
    )

    predicciones = modelo.predict(
        X_prueba
    )

    exactitud = accuracy_score(
        y_prueba,
        predicciones
    )

    if (
        tipo_participacion
        == "individual"
    ):
        nombre_modelo = (
            "Regresion_Logistica_Jugador_v1"
        )

    else:
        nombre_modelo = (
            "Regresion_Logistica_Equipo_v1"
        )

    DIRECTORIO_MODELOS.mkdir(
        parents=True,
        exist_ok=True
    )

    ruta_modelo = (
        DIRECTORIO_MODELOS
        / f"{nombre_modelo}.joblib"
    )

    paquete_modelo = {
        "modelo": modelo,
        "nombre": nombre_modelo,
        "tipo_participacion": (
            tipo_participacion
        ),
        "columnas": COLUMNAS_MODELO,
        "muestras_totales": (
            cantidad_muestras
        ),
        "muestras_entrenamiento": (
            len(X_entrenamiento)
        ),
        "muestras_prueba": (
            len(X_prueba)
        ),
        "exactitud_prueba": (
            float(exactitud)
        ),
    }

    joblib.dump(
        paquete_modelo,
        ruta_modelo
    )

    return {
        "estado": "entrenado",
        "tipo": tipo_participacion,
        "modelo": nombre_modelo,
        "muestras": cantidad_muestras,
        "muestras_entrenamiento": (
            len(X_entrenamiento)
        ),
        "muestras_prueba": (
            len(X_prueba)
        ),
        "exactitud": (
            round(
                float(exactitud),
                4
            )
        ),
        "ruta": str(ruta_modelo),
        "modelo_guardado": True,
    }

def obtener_nombre_modelo(tipo_participacion):

    if tipo_participacion == "individual":
        return "Regresion_Logistica_Jugador_v1"

    if tipo_participacion == "equipos":
        return "Regresion_Logistica_Equipo_v1"

    raise ValueError(
        "Tipo de participación no válido."
    )


def obtener_ruta_modelo(tipo_participacion):

    nombre_modelo = obtener_nombre_modelo(
        tipo_participacion
    )

    return (
        DIRECTORIO_MODELOS
        / f"{nombre_modelo}.joblib"
    )


def cargar_modelo_logistico(
    tipo_participacion
):

    ruta_modelo = obtener_ruta_modelo(
        tipo_participacion
    )

    if not ruta_modelo.exists():
        return None

    return joblib.load(
        ruta_modelo
    )

def calcular_tasa_actual(
    estadistica
):

    if estadistica is None:
        return 50.0

    victorias = (
        estadistica.victorias
    )

    partidas = (
        estadistica.partidas_jugadas
    )

    return (
        (victorias + 1)
        / (partidas + 2)
    ) * 100

def construir_caracteristicas_actuales(
    partida
):

    torneo = partida.bracket.torneo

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
        raise ValueError(
            "La partida debe tener exactamente "
            "dos participantes."
        )

    participante1 = next(
        (
            p
            for p in participaciones
            if p.posicion == 1
        ),
        None,
    )

    participante2 = next(
        (
            p
            for p in participaciones
            if p.posicion == 2
        ),
        None,
    )

    if (
        participante1 is None
        or participante2 is None
    ):
        raise ValueError(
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

    victorias1 = (
        estadistica1.victorias
        if estadistica1
        else 0
    )

    victorias2 = (
        estadistica2.victorias
        if estadistica2
        else 0
    )

    derrotas1 = (
        estadistica1.derrotas
        if estadistica1
        else 0
    )

    derrotas2 = (
        estadistica2.derrotas
        if estadistica2
        else 0
    )

    partidas1 = (
        estadistica1.partidas_jugadas
        if estadistica1
        else 0
    )

    partidas2 = (
        estadistica2.partidas_jugadas
        if estadistica2
        else 0
    )

    tasa1 = calcular_tasa_actual(
        estadistica1
    )

    tasa2 = calcular_tasa_actual(
        estadistica2
    )

    fila = {
        "diferencia_tasa": (
            tasa1 - tasa2
        ),

        "diferencia_experiencia": (
            partidas1 - partidas2
        ),

        "diferencia_victorias": (
            victorias1 - victorias2
        ),

        "diferencia_derrotas": (
            derrotas1 - derrotas2
        ),
    }

    return pd.DataFrame(
        [fila],
        columns=COLUMNAS_MODELO
    )

def predecir_con_modelo_logistico(
    partida
):

    tipo_participacion = (
        partida.bracket.torneo
        .tipo_participacion
    )

    paquete = cargar_modelo_logistico(
        tipo_participacion
    )

    if paquete is None:
        return None

    modelo = paquete["modelo"]

    X = construir_caracteristicas_actuales(
        partida
    )

    probabilidades = modelo.predict_proba(
        X
    )[0]

    clasificador = (
        modelo.named_steps[
            "clasificador"
        ]
    )

    clases = list(
        clasificador.classes_
    )

    indice_participante1 = (
        clases.index(1)
    )

    probabilidad1 = (
        probabilidades[
            indice_participante1
        ]
        * 100
    )

    probabilidad2 = (
        100 - probabilidad1
    )

    return {
        "probabilidad_participante1": (
            round(probabilidad1, 2)
        ),

        "probabilidad_participante2": (
            round(probabilidad2, 2)
        ),

        "modelo_utilizado": (
            paquete["nombre"]
        ),
    }