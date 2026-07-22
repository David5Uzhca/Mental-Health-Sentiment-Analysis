# Mental Health Sentiment Analysis

Proyecto final de análisis de sentimientos aplicado a salud mental en redes sociales, con un backend en FastAPI y un motor de procesamiento concurrente para comparar ejecución secuencial, con hilos y con procesos.

## Descripción

Esta aplicación extrae y analiza publicaciones reales o simuladas de plataformas sociales como Reddit, YouTube, TikTok y X en torno a temas de salud mental. Luego, clasifica el sentimiento del contenido en positivo, negativo o neutro mediante un modelo NLP o un lexicón en español.

El proyecto está diseñado para demostrar técnicas de:

- Extracción de datos de APIs y scraping ligero.
- Procesamiento de texto y análisis de sentimiento.
- Computación concurrente con `ThreadPoolExecutor` y `ProcessPoolExecutor`.
- Benchmark de rendimiento para comparar `sequential`, `threads` y `processes`.

## Estructura del proyecto

- `main.py`: servidor FastAPI con endpoints para análisis, benchmark y configuración.
- `concurrency_engine.py`: motor de procesamiento que ejecuta extracción y análisis en distintos modos de concurrencia.
- `real_scrapers.py`: funciones de obtención de datos desde Reddit, YouTube, X/Twitter y TikTok.
- `static/`: frontend estático con interfaz visual y controles de análisis.
- `requirements.txt`: dependencias del proyecto.
- `.gitignore`: exclusiones de Git para archivos temporales, entornos y credenciales.

## Características

- Extracción de contenido desde plataformas sociales reales.
- Detección de sentimiento en español.
- Modo de ejecución secuencial, con hilos y con procesos.
- Medición de tiempos de extracción y NLP.
- Benchmark automático para evaluar speedup y eficiencia.
- API REST para integración con el frontend.

## Requisitos

- Python 3.11+ recomendado
- `pip` instalado

## Instalación

1. Clona el repositorio:

```powershell
git clone https://github.com/David5Uzhca/Mental-Health-Sentiment-Analysis.git
cd Mental-Health-Sentiment-Analysis
```

2. Crea un entorno virtual:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

3. Instala dependencias:

```powershell
pip install -r requirements.txt
```

## Configuración opcional

Crea un archivo `.env` en la raíz para añadir credenciales de APIs opcionales:

```ini
YOUTUBE_API_KEY=tu_api_key_de_youtube
TWITTER_BEARER_TOKEN=tu_bearer_token_de_twitter
TIKTOK_SESSION_ID=tu_sessionid_de_tiktok
```

> Si no se configuran las credenciales, el motor usará datos simulados y el scraping público disponible.

## Uso

Inicia la aplicación con:

```powershell
python main.py
```

Al ejecutarse, la API estará disponible en:

- `http://127.0.0.1:8000/`

### Endpoints principales

- `GET /api/analyze`
  - Parámetros:
    - `query`: término de búsqueda
    - `strategy`: `sequential`, `threads`, `processes`
    - `limit`: posts por plataforma
    - `workers`: número de hilos o procesos

- `GET /api/benchmark`
  - Parámetros:
    - `query`: término de búsqueda
    - `limit`: posts por plataforma

- `GET /api/config`
  - Devuelve el estado de configuración de las APIs.

- `POST /api/config`
  - Guarda credenciales en `.env`.

## Ejemplo de uso

Solicitar análisis con 4 workers en modo threads:

```powershell
curl "http://127.0.0.1:8000/api/analyze?query=ansiedad%20laboral&strategy=threads&limit=10&workers=4"
```

Ejecutar benchmark:

```powershell
curl "http://127.0.0.1:8000/api/benchmark?query=depresion&limit=10"
```

## Notas importantes

- El análisis de sentimiento usa un pipeline de Hugging Face si está disponible; de lo contrario, utiliza un lexicón en español.
- El parámetro `workers` controla cuántos hilos o procesos concurrentes se usan. Más workers puede acelerar el procesamiento, pero también aumenta el uso de CPU.
- El proyecto incluye un frontend estático en `static/` que consume la API.

## Contribuciones

Este repositorio puede extenderse añadiendo nuevos scrapers, mejorando el análisis de sentimiento o añadiendo visualizaciones avanzadas en el frontend.

## Licencia

Este proyecto no incluye una licencia explícita en el repositorio actual. Añade una licencia según tus necesidades si quieres compartirlo públicamente.
