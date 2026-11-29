# Sistema de Información para la Gestión de Torneos de Videojuegos Competitivos

Sistema web desarrollado para facilitar la organización y administración de torneos de videojuegos competitivos. La aplicación permite gestionar usuarios, videojuegos, torneos, inscripciones, brackets, partidas, resultados, estadísticas y predicciones de probabilidad de victoria mediante técnicas de aprendizaje automático.

El sistema fue desarrollado como proyecto académico utilizando Python, Django y MySQL.

---

## Archivos principales del proyecto

Los siguientes archivos contienen algunos de los componentes principales de la aplicación:

| Archivo | Descripción |
|---|---|
| [`views.py`](torneos/views.py) | Contiene las vistas y la lógica relacionada con la interacción de los usuarios, administración de torneos, estadísticas, resultados y funciones de inteligencia artificial. |
| [`services.py`](torneos/services.py) | Contiene la lógica de negocio utilizada para generar brackets, procesar resultados, actualizar el progreso de los participantes y recalcular estadísticas. |
| [`ml.py`](torneos/ml.py) | Implementa la construcción del conjunto de datos histórico, entrenamiento, evaluación, selección y utilización de los modelos predictivos. |
| [`models.py`](torneos/models.py) | Define las entidades principales del sistema, sus relaciones, restricciones y reglas de validación. |
| [`tests.py`](torneos/tests.py) | Contiene las pruebas automatizadas utilizadas para validar las principales funcionalidades del sistema. |

---

## Funcionalidades principales

- Registro y autenticación de usuarios.
- Administración de roles y perfiles.
- Gestión de videojuegos.
- Creación y administración de torneos.
- Torneos individuales y por equipos.
- Inscripción y validación de participantes.
- Generación automática de brackets.
- Eliminación simple y eliminación doble.
- Series al mejor de 1, 3 o 5 partidas.
- Registro de resultados.
- Avance automático de participantes.
- Determinación automática del campeón.
- Historial y estadísticas de jugadores y equipos.
- Dashboard de estadísticas.
- Consulta pública de torneos, brackets y resultados.
- Predicción de probabilidades de victoria mediante aprendizaje automático.

---

## Tecnologías utilizadas

### Backend

- Python
- Django
- MySQL

### Frontend

- HTML
- CSS
- JavaScript
- Bootstrap
- Chart.js

### Inteligencia Artificial y análisis de datos

- Pandas
- Scikit-learn
- Joblib

### Herramientas de desarrollo

- Visual Studio Code
- Git
- GitHub

---

## Arquitectura general

La aplicación utiliza una arquitectura web organizada en diferentes capas:

**Usuario → Interfaz Web → Aplicación Django → Base de Datos MySQL**

La interfaz web permite a los usuarios interactuar con las distintas funcionalidades del sistema. Django procesa las solicitudes, aplica las reglas de negocio y se comunica con la base de datos MySQL.

El módulo de aprendizaje automático se encuentra integrado en el backend de la aplicación.

---

## Gestión de torneos

El sistema permite administrar torneos con participación:

- Individual.
- Por equipos.

Los torneos pueden utilizar los siguientes formatos:

- Eliminación simple.
- Eliminación doble.

También pueden configurarse series:

- Mejor de 1.
- Mejor de 3.
- Mejor de 5.

El sistema genera automáticamente las partidas correspondientes y actualiza el avance de los participantes a medida que se registran los resultados.

---

## Módulo de Inteligencia Artificial

El sistema incorpora un módulo de aprendizaje automático para estimar la probabilidad de victoria de los participantes antes de registrar el resultado de una partida.

Los modelos utilizados son:

- Regresión Logística.
- Random Forest.
- Baseline estadístico.

Las predicciones utilizan información histórica relacionada con:

- Tasa de victorias.
- Cantidad de partidas jugadas.
- Victorias anteriores.
- Derrotas anteriores.
- Experiencia competitiva.

Los datos son organizados cronológicamente para evitar utilizar información futura durante el entrenamiento.

El conjunto histórico se divide aproximadamente en:

- 80 % para entrenamiento.
- 20 % para evaluación.

Para evaluar los modelos se utilizan métricas como:

- Accuracy.
- Precision.
- Recall.
- F1 Score.
- Brier Score.
- Log Loss.
- Matriz de confusión.

El sistema selecciona el modelo de mejor desempeño considerando principalmente el Brier Score, seguido del Log Loss y la exactitud.

---

## Estadísticas

El sistema mantiene estadísticas tanto para jugadores como para equipos, incluyendo:

- Partidas jugadas.
- Victorias.
- Derrotas.
- Tasa de victorias.
- Torneos jugados.
- Torneos ganados.
- Mejor posición obtenida.

La información puede consultarse mediante las vistas de estadísticas y el dashboard del sistema.

---

## Pruebas automatizadas

El proyecto contiene una suite de pruebas automatizadas desarrollada con las herramientas de testing de Django.

Las pruebas incluyen validaciones relacionadas con:

- Acceso público y autenticado.
- Registro de jugadores.
- Permisos.
- Inscripciones individuales.
- Inscripciones por equipos.
- Eliminación simple.
- Eliminación doble.
- Registro de resultados.
- Avance de participantes.
- Estadísticas.
- Administración de torneos.
- Inteligencia artificial.

La versión final del sistema fue validada mediante:

**94 pruebas automatizadas ejecutadas exitosamente.**

Para ejecutar las pruebas:

```bash
python manage.py test
```

---

## Ejecución del sistema

Con el entorno virtual y la base de datos MySQL previamente configurados, el servidor de desarrollo puede iniciarse mediante:

```bash
python manage.py runserver
```

Posteriormente, la aplicación puede consultarse desde el navegador utilizando la dirección proporcionada por Django.

---

## Base de datos

El sistema utiliza una base de datos relacional MySQL.

Entre las principales entidades se encuentran:

- Rol
- Usuario
- Jugador
- Equipo
- Videojuego
- Torneo
- Inscripción
- Bracket
- Partida
- Participación de jugador
- Participación de equipo
- Resultado
- Estadística
- Predicción

---

## Versión del proyecto

**Versión funcional final: v1.0**

La versión funcional fue completada y validada mediante las pruebas automatizadas del sistema. Los cambios posteriores a esta versión corresponden principalmente a documentación y comentarios descriptivos añadidos al código fuente.

---

## Propósito académico

Este proyecto fue desarrollado con fines académicos como parte de un proyecto de Sistemas de Información.

Su propósito es demostrar el análisis, diseño e implementación de un sistema de información capaz de centralizar y automatizar la administración de torneos de videojuegos competitivos.