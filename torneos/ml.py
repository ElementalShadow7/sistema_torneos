import joblib
import pandas as pd

from django.conf import settings

# Importa los modelos de aprendizaje automático
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

# Importa las métricas utilizadas para evaluar los modelos
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
)

# Importa herramientas para preparar los modelos
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# Importa el modelo de estadísticas
from usuarios.models import Estadistica

# Importa los modelos relacionados con partidas y resultados
from .models import (
    Resultado,
    ParticipacionPartida,
    ParticipacionEquipoPartida,
)

# Define la cantidad mínima de muestras para entrenar modelos
MINIMO_MUESTRAS = 30

# Define el nombre del modelo Random Forest para jugadores
NOMBRE_MODELO_RF_JUGADOR = (
    "Random_Forest_Jugador_v1"
)

# Define el nombre del modelo Random Forest para equipos
NOMBRE_MODELO_RF_EQUIPO = (
    "Random_Forest_Equipo_v1"
)

# Define la carpeta donde se almacenan los modelos entrenados
DIRECTORIO_MODELOS = (
    settings.BASE_DIR / "ml_models"
)

# Define las variables utilizadas por los modelos
COLUMNAS_MODELO = [
    "diferencia_tasa",
    "diferencia_experiencia",
    "diferencia_victorias",
    "diferencia_derrotas",
]


# Crea un historial inicial para cada participante
def crear_historial_vacio():
    return {
        "victorias": 0,
        "derrotas": 0,
        "partidas": 0,
    }


# Calcula la tasa histórica de victorias
def calcular_tasa_historica(historial):

    victorias = historial["victorias"]
    partidas = historial["partidas"]

    return (
        (victorias + 1)
        / (partidas + 2)
    ) * 100


# Construye el conjunto de datos histórico
def construir_dataset_historico(
    tipo_participacion
):

    # Valida el tipo de participación
    if tipo_participacion not in (
        "individual",
        "equipos",
    ):
        raise ValueError(
            "El tipo de participación debe ser "
            "'individual' o 'equipos'."
        )

    # Obtiene todos los resultados registrados
    resultados = list(
        Resultado.objects
        .select_related(
            "partida__bracket__torneo"
        )
        .all()
    )

    # Organiza los resultados en orden cronológico
    resultados.sort(
        key=lambda resultado: (
            resultado.partida.fecha_hora
            or resultado.fecha_registro,
            resultado.id_resultado_pk,
        )
    )

    # Almacena el historial de cada participante
    historiales = {}

    # Almacena las filas utilizadas para el conjunto de datos
    filas = []

    # Recorre los resultados históricos
    for resultado in resultados:

        partida = resultado.partida
        torneo = partida.bracket.torneo

        # Ignora resultados de otro tipo de participación
        if (
            torneo.tipo_participacion
            != tipo_participacion
        ):
            continue

        # Obtiene los jugadores de una partida individual
        if tipo_participacion == "individual":

            participaciones = list(
                ParticipacionPartida.objects
                .filter(partida=partida)
                .order_by("posicion")
            )

        # Obtiene los equipos de una partida por equipos
        else:

            participaciones = list(
                ParticipacionEquipoPartida.objects
                .filter(partida=partida)
                .order_by("posicion")
            )

        # Verifica que existan dos participantes
        if len(participaciones) != 2:
            continue

        # Obtiene el primer participante
        participante1 = next(
            (
                participacion
                for participacion in participaciones
                if participacion.posicion == 1
            ),
            None,
        )

        # Obtiene el segundo participante
        participante2 = next(
            (
                participacion
                for participacion in participaciones
                if participacion.posicion == 2
            ),
            None,
        )

        # Ignora partidas con participantes incompletos
        if (
            participante1 is None
            or participante2 is None
        ):
            continue

        # Obtiene los identificadores de los jugadores
        if tipo_participacion == "individual":

            id1 = participante1.jugador_id
            id2 = participante2.jugador_id

        # Obtiene los identificadores de los equipos
        else:

            id1 = participante1.equipo_id
            id2 = participante2.equipo_id

        # Inicializa el historial del primer participante
        if id1 not in historiales:
            historiales[id1] = (
                crear_historial_vacio()
            )

        # Inicializa el historial del segundo participante
        if id2 not in historiales:
            historiales[id2] = (
                crear_historial_vacio()
            )

        historial1 = historiales[id1]
        historial2 = historiales[id2]

        # Calcula la tasa histórica del primer participante
        tasa1 = calcular_tasa_historica(
            historial1
        )

        # Calcula la tasa histórica del segundo participante
        tasa2 = calcular_tasa_historica(
            historial2
        )

        # Construye una fila con los datos previos al enfrentamiento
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

            # Indica si ganó el primer participante
            "gano_participante1": (
                1
                if (
                    resultado.marcador_participante1
                    > resultado.marcador_participante2
                )
                else 0
            ),
        }

        # Añade la fila al conjunto de datos
        filas.append(fila)

        # Actualiza el historial después de crear la fila
        historial1["partidas"] += 1
        historial2["partidas"] += 1

        # Actualiza victorias y derrotas según el resultado
        if (
            resultado.marcador_participante1
            > resultado.marcador_participante2
        ):

            historial1["victorias"] += 1
            historial2["derrotas"] += 1

        else:

            historial2["victorias"] += 1
            historial1["derrotas"] += 1

    # Convierte los datos históricos en un DataFrame
    return pd.DataFrame(filas)


# Prepara las variables utilizadas para entrenar los modelos
def preparar_datos_modelo(df):

    # Crea una copia de los datos
    datos = df.copy()

    # Calcula la diferencia de victorias
    datos["diferencia_victorias"] = (
        datos["victorias_previas_p1"]
        - datos["victorias_previas_p2"]
    )

    # Calcula la diferencia de derrotas
    datos["diferencia_derrotas"] = (
        datos["derrotas_previas_p1"]
        - datos["derrotas_previas_p2"]
    )

    # Define las variables de entrada
    X = datos[COLUMNAS_MODELO]

    # Define la variable que se desea predecir
    y = datos[
        "gano_participante1"
    ]

    return X, y


# Calcula las métricas utilizadas para evaluar un modelo
def calcular_metricas_modelo(
    y_real,
    y_predicha,
    probabilidades,
):

    # Prepara las probabilidades para ambas clases
    probabilidades_dos_clases = [
        [
            1 - probabilidad,
            probabilidad,
        ]
        for probabilidad in probabilidades
    ]

    # Calcula la matriz de confusión
    matriz = confusion_matrix(
        y_real,
        y_predicha,
        labels=[0, 1],
    )

    # Obtiene los valores de la matriz de confusión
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

    # Devuelve las métricas de evaluación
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


# Crea el modelo Random Forest utilizado por el sistema
def crear_modelo_random_forest():

    return RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )


# Calcula la probabilidad utilizando el baseline estadístico
def calcular_probabilidad_baseline_fila(
    fila
):

    # Obtiene las victorias históricas de ambos participantes
    victorias1 = float(
        fila["victorias_previas_p1"]
    )

    victorias2 = float(
        fila["victorias_previas_p2"]
    )

    # Obtiene las partidas históricas de ambos participantes
    partidas1 = float(
        fila["partidas_previas_p1"]
    )

    partidas2 = float(
        fila["partidas_previas_p2"]
    )

    # Calcula la tasa del primer participante
    tasa1 = (
        (victorias1 + 1)
        / (partidas1 + 2)
    )

    # Calcula la tasa del segundo participante
    tasa2 = (
        (victorias2 + 1)
        / (partidas2 + 2)
    )

    suma_tasas = tasa1 + tasa2

    # Devuelve una probabilidad neutral si no existen datos suficientes
    if suma_tasas <= 0:
        return 0.5

    # Calcula la probabilidad relativa del primer participante
    return (
        tasa1
        / suma_tasas
    )

# Entrena y compara los métodos predictivos disponibles
def entrenar_y_comparar_modelos(
    tipo_participacion,
    minimo_muestras=MINIMO_MUESTRAS,
):

    # Construye el conjunto de datos histórico
    df = construir_dataset_historico(
        tipo_participacion
    )

    # Verifica que existan suficientes muestras para entrenar
    if len(df) < minimo_muestras:
        return {
            "estado": "datos_insuficientes",
            "tipo": tipo_participacion,
            "muestras": len(df),
            "minimo": minimo_muestras,
        }

    # Define las variables de entrada del modelo
    X = df[
        COLUMNAS_MODELO
    ]

    # Define la variable que se desea predecir
    y = df[
        "gano_participante1"
    ]

    # Divide cronológicamente los datos en 80% entrenamiento y 20% prueba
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

    # Cuenta las clases presentes en el conjunto de prueba
    cantidad_clase_0_prueba = int(
        (y_prueba == 0).sum()
    )

    cantidad_clase_1_prueba = int(
        (y_prueba == 1).sum()
    )

    # Verifica que entrenamiento y prueba contengan las clases necesarias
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

    # Calcula las probabilidades del baseline estadístico
    prob_baseline = [
        calcular_probabilidad_baseline_fila(
            fila
        )
        for _, fila
        in df_prueba.iterrows()
    ]


    # Convierte las probabilidades del baseline en clases predichas
    pred_baseline = [
        1
        if probabilidad >= 0.5
        else 0
        for probabilidad
        in prob_baseline
    ]


    # Evalúa el desempeño del baseline estadístico
    metricas_baseline = (
        calcular_metricas_modelo(
            y_prueba,
            pred_baseline,
            prob_baseline,
        )
    )

    # Configura el modelo de Regresión Logística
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

    # Entrena el modelo de Regresión Logística
    modelo_logistico.fit(
        X_entrenamiento,
        y_entrenamiento,
    )

    # Genera predicciones con Regresión Logística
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

    # Calcula las métricas de Regresión Logística
    metricas_logistica = (
        calcular_metricas_modelo(
            y_prueba,
            pred_logistica,
            prob_logistica,
        )
    )


    # Crea el modelo Random Forest
    modelo_random_forest = (
        crear_modelo_random_forest()
    )

    # Entrena el modelo Random Forest
    modelo_random_forest.fit(
        X_entrenamiento,
        y_entrenamiento,
    )

    # Genera predicciones con Random Forest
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

    # Calcula las métricas de Random Forest
    metricas_random_forest = (
        calcular_metricas_modelo(
            y_prueba,
            pred_random_forest,
            prob_random_forest,
        )
    )


    # Define los nombres de los modelos según el tipo de participación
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


    # Crea el directorio de modelos si no existe
    DIRECTORIO_MODELOS.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Define las rutas donde se guardarán los modelos
    ruta_logistico = (
        DIRECTORIO_MODELOS
        / f"{nombre_logistico}.joblib"
    )

    ruta_random_forest = (
        DIRECTORIO_MODELOS
        / f"{nombre_random_forest}.joblib"
    )


    # Prepara la información que se guardará con cada modelo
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


    # Guarda los modelos entrenados en archivos Joblib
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

# Selecciona el mejor método según las métricas obtenidas
def seleccionar_mejor_modelo(
    resultado_comparacion
):

    # Verifica que exista un resultado de comparación válido
    if not resultado_comparacion:
        return None


    if (
        resultado_comparacion.get(
            "estado"
        )
        != "entrenado"
    ):
        return None


    # Prepara la lista de métodos candidatos
    candidatos = []


    # Define los métodos que participarán en la comparación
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


    # Recorre y normaliza los candidatos disponibles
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


    # Verifica que exista al menos un candidato válido
    if not candidatos:
        return None


    # Selecciona el método con menor Brier, menor Log Loss y mayor exactitud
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

# Selecciona el mejor modelo disponible entre los archivos guardados
def seleccionar_mejor_modelo_guardado(
    tipo_participacion
):

    # Determina los modelos correspondientes al tipo de participación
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


    # Prepara la lista de modelos candidatos
    candidatos_ml = []

    candidato_baseline = None


    # Revisa los modelos guardados en el directorio
    for nombre_modelo in nombres_modelos:

        ruta = (
            DIRECTORIO_MODELOS
            / f"{nombre_modelo}.joblib"
        )

        # Ignora modelos que todavía no hayan sido guardados
        if not ruta.exists():
            continue


        # Carga el paquete del modelo entrenado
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

        # Calcula la cantidad total de muestras utilizadas
        muestras_totales = (
            muestras_entrenamiento
            + muestras_prueba
        )


        # Descarta modelos sin métricas válidas
        if metricas is None:
            continue

        if (
            muestras_totales
            < MINIMO_MUESTRAS
        ):
            continue


        # Añade el modelo de aprendizaje automático como candidato
        candidato_ml = dict(
            paquete
        )

        candidato_ml[
            "es_baseline"
        ] = False

        candidatos_ml.append(
            candidato_ml
        )


        # Recupera las métricas del baseline guardadas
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


    # Combina los modelos de ML con el baseline estadístico
    candidatos = list(
        candidatos_ml
    )

    if candidato_baseline is not None:

        candidatos.append(
            candidato_baseline
        )


    # Verifica que exista al menos un candidato disponible
    if not candidatos:
        return None


    # Selecciona el candidato con mejores métricas de probabilidad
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

# Genera una predicción utilizando el mejor modelo disponible
def predecir_con_mejor_modelo(
    partida
):

    # Obtiene el tipo de participación de la partida
    tipo_participacion = (
        partida.bracket.torneo
        .tipo_participacion
    )

    # Obtiene el mejor modelo guardado disponible
    paquete = (
        seleccionar_mejor_modelo_guardado(
            tipo_participacion
        )
    )

    # Finaliza si no existe un modelo disponible
    if paquete is None:
        return None


    # Delega al baseline cuando fue seleccionado como mejor método
    if paquete.get(
        "es_baseline",
        False,
    ):
        return None


    # Construye las características actuales de la partida
    caracteristicas = (
        construir_caracteristicas_actuales(
            partida
        )
    )

    if caracteristicas is None:
        return None


    # Obtiene el modelo entrenado
    modelo = paquete[
        "modelo"
    ]

    # Calcula las probabilidades para ambos participantes
    probabilidades = (
        modelo.predict_proba(
            caracteristicas
        )[0]
    )


    # Identifica el orden de las clases del modelo
    clases = list(
        modelo.classes_
    )

    indice_clase_1 = (
        clases.index(1)
    )

    # Convierte las probabilidades a porcentajes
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


    # Devuelve las probabilidades y el modelo utilizado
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

# Entrena y guarda un modelo de Regresión Logística
def entrenar_modelo_logistico(
    tipo_participacion,
    minimo_muestras=MINIMO_MUESTRAS
):

    # Valida el tipo de participación
    if tipo_participacion not in (
        "individual",
        "equipos",
    ):
        raise ValueError(
            "El tipo de participación debe ser "
            "'individual' o 'equipos'."
        )

    # Construye el conjunto de datos para el entrenamiento
    df = construir_dataset_historico(
        tipo_participacion
    )

    # Calcula la cantidad total de muestras disponibles
    cantidad_muestras = len(df)

    # Detiene el entrenamiento si no existen suficientes muestras
    if cantidad_muestras < minimo_muestras:

        # Devuelve un resumen del entrenamiento
        return {
            "estado": "datos_insuficientes",
            "tipo": tipo_participacion,
            "muestras": cantidad_muestras,
            "minimo": minimo_muestras,
            "modelo_guardado": False,
        }

    # Verifica que el conjunto de datos contenga ambas clases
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

    # Prepara las variables de entrada y salida
    X, y = preparar_datos_modelo(
        df
    )

    # Divide cronológicamente los datos en entrenamiento y prueba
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

    # Verifica que el conjunto de entrenamiento contenga ambas clases
    if y_entrenamiento.nunique() < 2:

        return {
            "estado": (
                "clases_insuficientes_entrenamiento"
            ),
            "tipo": tipo_participacion,
            "muestras": cantidad_muestras,
            "modelo_guardado": False,
        }

    # Configura el pipeline de Regresión Logística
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

    # Entrena el modelo con los datos históricos
    modelo.fit(
        X_entrenamiento,
        y_entrenamiento
    )

    # Genera predicciones sobre el conjunto de prueba
    predicciones = modelo.predict(
        X_prueba
    )

    # Calcula la exactitud obtenida en la prueba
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

    # Crea el directorio de modelos si no existe
    DIRECTORIO_MODELOS.mkdir(
        parents=True,
        exist_ok=True
    )

    # Define la ruta donde se guardará el modelo
    ruta_modelo = (
        DIRECTORIO_MODELOS
        / f"{nombre_modelo}.joblib"
    )

    # Prepara el modelo y sus metadatos para guardarlos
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

    # Guarda el modelo entrenado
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

# Obtiene el nombre del modelo según el tipo de participación
def obtener_nombre_modelo(tipo_participacion):

    # Devuelve el nombre correspondiente a jugadores
    if tipo_participacion == "individual":
        return "Regresion_Logistica_Jugador_v1"

    # Devuelve el nombre correspondiente a equipos
    if tipo_participacion == "equipos":
        return "Regresion_Logistica_Equipo_v1"

    raise ValueError(
        "Tipo de participación no válido."
    )


# Obtiene la ruta donde se almacena el modelo entrenado
def obtener_ruta_modelo(tipo_participacion):

    # Obtiene el nombre del modelo correspondiente
    nombre_modelo = obtener_nombre_modelo(
        tipo_participacion
    )

    # Construye la ruta del archivo del modelo
    return (
        DIRECTORIO_MODELOS
        / f"{nombre_modelo}.joblib"
    )


# Carga el modelo de Regresión Logística guardado
def cargar_modelo_logistico(
    tipo_participacion
):

    # Obtiene la ruta del modelo guardado
    ruta_modelo = obtener_ruta_modelo(
        tipo_participacion
    )

    # Comprueba si el archivo del modelo existe
    if not ruta_modelo.exists():
        return None

    # Carga el modelo guardado desde el archivo
    return joblib.load(
        ruta_modelo
    )

# Calcula la tasa de victorias actual de un participante
def calcular_tasa_actual(
    estadistica
):

    # Devuelve una tasa neutral cuando no existen estadísticas
    if estadistica is None:
        return 50.0

    # Obtiene las victorias acumuladas
    victorias = (
        estadistica.victorias
    )

    # Obtiene las partidas disputadas
    partidas = (
        estadistica.partidas_jugadas
    )

    # Calcula la tasa suavizada de victorias
    return (
        (victorias + 1)
        / (partidas + 2)
    ) * 100

# Construye las características actuales de una partida
def construir_caracteristicas_actuales(
    partida
):

    # Obtiene el torneo relacionado con la partida
    torneo = partida.bracket.torneo

    # Obtiene los participantes según el tipo de torneo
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

    # Verifica que la partida tenga exactamente dos participantes
    if len(participaciones) != 2:
        raise ValueError(
            "La partida debe tener exactamente "
            "dos participantes."
        )

    # Identifica al primer participante
    participante1 = next(
        (
            p
            for p in participaciones
            if p.posicion == 1
        ),
        None,
    )

    # Identifica al segundo participante
    participante2 = next(
        (
            p
            for p in participaciones
            if p.posicion == 2
        ),
        None,
    )

    # Verifica que ambos participantes estén disponibles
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

    # Obtiene victorias, derrotas y experiencia acumulada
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

    # Calcula las tasas actuales de victoria
    tasa1 = calcular_tasa_actual(
        estadistica1
    )

    tasa2 = calcular_tasa_actual(
        estadistica2
    )

    # Construye las diferencias utilizadas como variables del modelo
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

    # Devuelve las características en el formato esperado por el modelo
    return pd.DataFrame(
        [fila],
        columns=COLUMNAS_MODELO
    )

# Genera una predicción utilizando Regresión Logística
def predecir_con_modelo_logistico(
    partida
):

    # Obtiene el tipo de participación de la partida
    tipo_participacion = (
        partida.bracket.torneo
        .tipo_participacion
    )

    # Carga el modelo correspondiente al tipo de participación
    paquete = cargar_modelo_logistico(
        tipo_participacion
    )

    # Finaliza si todavía no existe un modelo entrenado
    if paquete is None:
        return None

    # Obtiene el modelo entrenado del paquete
    modelo = paquete["modelo"]

    # Construye las variables actuales de la partida
    X = construir_caracteristicas_actuales(
        partida
    )

    # Calcula las probabilidades para ambos participantes
    probabilidades = modelo.predict_proba(
        X
    )[0]

    # Obtiene el clasificador para identificar el orden de las clases
    clasificador = (
        modelo.named_steps[
            "clasificador"
        ]
    )

    clases = list(
        clasificador.classes_
    )

    # Identifica la clase asociada con la victoria del participante 1
    indice_participante1 = (
        clases.index(1)
    )

    # Convierte las probabilidades a porcentajes
    probabilidad1 = (
        probabilidades[
            indice_participante1
        ]
        * 100
    )

    probabilidad2 = (
        100 - probabilidad1
    )

    # Devuelve las probabilidades y el modelo utilizado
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