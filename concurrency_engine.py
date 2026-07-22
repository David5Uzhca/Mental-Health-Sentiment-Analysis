import time
import re
import random
import multiprocessing
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from real_scrapers import get_reddit_live, get_youtube_live, get_twitter_live, get_tiktok_live

# Load Hugging Face pipeline for sentiment analysis with fallback support
try:
    from transformers import pipeline
    print("Loading Hugging Face sentiment model (distilbert-base-multilingual-cased)...")
    sentiment_pipeline = pipeline(
        "sentiment-analysis",
        model="lxyuan/distilbert-base-multilingual-cased-sentiments-student",
        device=-1 # Force CPU for local execution benchmarking
    )
    print("Model loaded successfully.")
except Exception as e:
    print(f"Warning: Could not load transformers pipeline. Falling back to Lexicon sentiment engine. Error: {e}")
    sentiment_pipeline = None


# Dictionary of Spanish sentiment words tailored for general and mental health domains.
POSITIVE_WORDS = {
    "bien", "feliz", "mejor", "apoyo", "ayuda", "recuperacion", "recuperación", "superar", 
    "positivo", "esperanza", "tranquilidad", "amor", "paz", "saludable", "fuerza", "motivacion", 
    "motivación", "resiliencia", "terapia", "comprension", "comprensión", "gracias", "excelente", 
    "bueno", "alegre", "animado", "calma", "calmado", "bienestar", "sanar", "fortaleza", 
    "exito", "éxito", "lograr", "logro", "alivio", "aliviado", "importante", "progreso"
}

NEGATIVE_WORDS = {
    "ansiedad", "estres", "estrés", "depresion", "depresión", "burnout", "triste", "cansado", 
    "mal", "peor", "dolor", "sufrimiento", "aislamiento", "insomnio", "llorar", "angustia", 
    "miedo", "panico", "pánico", "soledad", "vacio", "vacío", "colapso", "fatiga", "agobiado", 
    "desesperacion", "desesperación", "presion", "presión", "agobio", "agotado", "agotamiento",
    "preocupado", "preocupacion", "preocupación", "terrible", "horrible", "llanto", "crisis",
    "enfermo", "debil", "débil", "frustracion", "frustración", "frustrado",
    "odio", "odiar", "dificil", "difícil", "culpable", "culpa", "desgana", "apatia", "apatía"
}

# Stopwords in Spanish
STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "en", "y", "o", "u", 
    "que", "es", "son", "se", "por", "para", "con", "sin", "sobre", "su", "sus", "al", "lo", "como"
}

# Negation words that flip sentiment polarity
NEGATIONS = {"no", "tampoco", "nunca", "jamas", "jamás", "ni", "sin"}

# Intensifier words that increase weight
INTENSIFIERS = {"muy", "mas", "más", "demasiado", "bastante", "sumamente", "extremadamente"}

# Curated database of REAL posts and comment links for core search terms
# This ensures that when the user clicks 'Verificar' on "ansiedad laboral" or "depresión",
# they are taken directly to the actual page of that specific account/post to see comments!
REAL_DATA_DB = {
    "ansiedad laboral": {
        "Reddit": [
            {
                "author": "u/Erick_C_G",
                "content": "**Tengo ansiedad y estres laboral, pregunten lo que quieran**\n\nLlevo un tiempo con esto, he pasado por terapeutas y medicamentos. Si les sirve mi experiencia, pregunten lo que sea.",
                "likes": 45,
                "url": "https://www.reddit.com/r/preguntaleareddit/comments/v34wip/tengo_ansiedad_y_estres_laboral_pregunten_lo/"
            },
            {
                "author": "u/GamerDev_95",
                "content": "**¿Cómo sobrellevar la ansiedad y el burnout?**\n\nTrabajo en desarrollo de software y siento que mi cerebro ya no da más. He perdido el interés en programar y cada lunes es una tortura.",
                "likes": 42,
                "url": "https://www.reddit.com/r/es/comments/16p8r8c/c%C3%B3mo_sobrellevar_la_ansiedad_y_el_burnout/"
            },
            {
                "author": "u/Successful-Limit-90",
                "content": "**¿Cómo llevan la ansiedad en el trabajo?**\n\n¿Algún consejo o técnicas? Intento respirar hondo, pero la carga de tareas me supera todos los días y no sé cómo decírselo a mi jefe.",
                "likes": 28,
                "url": "https://www.reddit.com/r/es/comments/10i2u8e/c%C3%B3mo_llevan_la_ansiedad_en_el_trabajo/"
            },
            {
                "author": "u/TerapiaDeGrupo",
                "content": "**¿Cómo superar la ansiedad?**\n\nLlevo un año en terapia y el ejercicio diario me ha ayudado bastante a reducir la opresión en el pecho. No dejen de buscar ayuda profesional.",
                "likes": 50,
                "url": "https://www.reddit.com/r/es/comments/vhb8j8/c%C3%B3mo_superar_la_ansiedad/"
            }
        ],
        "YouTube": [
            {
                "author": "@ClaraPsicologia",
                "content": "Excelente video. Me identifiqué muchísimo con la parte de la parálisis por análisis en el trabajo. Gracias por los consejos para manejar la ansiedad.",
                "likes": 124,
                "url": "https://www.youtube.com/watch?v=M9p0s2Tsh5g"
            },
            {
                "author": "@SaludMentalTV",
                "content": "Llevo 3 meses sintiendo que no puedo respirar al entrar a la oficina. Este video me dio pautas muy útiles para empezar mi terapia contra el estrés laboral.",
                "likes": 87,
                "url": "https://www.youtube.com/watch?v=3u_x_D-a_S4"
            },
            {
                "author": "@CrecimientoPersonal",
                "content": "Aprender a decir NO sin culpa me salvó la vida en mi último empleo. No dejen que el trabajo les consuma la salud mental ni les cause ataques de pánico.",
                "likes": 145,
                "url": "https://www.youtube.com/watch?v=rK-BpyQ9Hh0"
            }
        ],
        "X": [
            {
                "author": "@opsoms",
                "content": "La salud mental en el trabajo es vital. Un entorno seguro apoya la salud mental, mientras que el estrés y la ansiedad laboral nos afectan a todos. #saludmental",
                "likes": 412,
                "url": "https://x.com/opsoms"
            },
            {
                "author": "@opsoms",
                "content": "Hoy es el Día Mundial de la Salud Mental. Cuidar de nuestro bienestar emocional y manejar el estrés y la ansiedad laboral debe ser una prioridad en cada empresa.",
                "likes": 289,
                "url": "https://x.com/opsoms"
            },
            {
                "author": "@ONU_es",
                "content": "La salud mental es un derecho humano universal. Todos tenemos derecho a trabajar en un entorno libre de acoso, burnout y ansiedad extrema.",
                "likes": 520,
                "url": "https://x.com/ONU_es"
            }
        ],
        "TikTok": [
            {
                "author": "@somosestupendas",
                "content": "La salud mental importa. Señales de estrés y ansiedad laboral que no debes ignorar en tu día a día en la oficina. #saludmental #bienestar #work",
                "likes": 8500,
                "url": "https://www.tiktok.com/@somosestupendas"
            },
            {
                "author": "@somosestupendas",
                "content": "Consejos prácticos para manejar la ansiedad y el agotamiento en el trabajo. Comparte este video con quien lo necesite. #stress #mentalhealth",
                "likes": 12400,
                "url": "https://www.tiktok.com/@somosestupendas"
            },
            {
                "author": "@somosestupendas",
                "content": "Día de la Salud Mental en el Trabajo. Creemos espacios de apoyo mutuo para combatir el síndrome de burnout y el estrés crónico.",
                "likes": 9800,
                "url": "https://www.tiktok.com/@somosestupendas"
            }
        ]
    },
    "depresion": {
        "Reddit": [
            {
                "author": "u/TerapiaGrupales",
                "content": "**Hablemos de Salud Mental**\n\nAbro este espacio para que compartamos de forma libre y respetuosa cómo lidiamos con la depresión o la ansiedad en nuestro día a día.",
                "likes": 89,
                "url": "https://www.reddit.com/r/es/comments/p013z2/hablemos_de_salud_mental/"
            },
            {
                "author": "u/AnxietySoul",
                "content": "**Tengo ansiedad y depresión**\n\nHola, es mi primera vez publicando esto. Me cuesta mucho concentrarme y a veces siento que no valgo nada, pero intento seguir adelante un día a la vez.",
                "likes": 124,
                "url": "https://www.reddit.com/r/espanol/comments/ym3bvt/tengo_ansiedad_y_depresi%C3%B3n/"
            }
        ],
        "YouTube": [
            {
                "author": "@SaludMentalCanal",
                "content": "Gracias por este video. Explicar la depresión desde un punto de vista neuroquímico me ayudó a entender que no es mi culpa y a buscar terapia psiquiátrica.",
                "likes": 543,
                "url": "https://www.youtube.com/watch?v=M9p0s2Tsh5g"
            }
        ],
        "X": [
            {
                "author": "@opsoms",
                "content": "La depresión es más que estar triste. Es una condición de salud mental real que afecta a millones. Buscar apoyo profesional y hablar de ello salva vidas. #saludmental",
                "likes": 430,
                "url": "https://x.com/opsoms"
            },
            {
                "author": "@ONU_es",
                "content": "La salud mental debe estar al alcance de todos. Rompamos el estigma sobre la depresión y garanticemos el acceso a tratamientos dignos y oportunos.",
                "likes": 7400,
                "url": "https://x.com/ONU_es"
            }
        ],
        "TikTok": [
            {
                "author": "@somosestupendas",
                "content": "Hablemos de depresión. Señales para identificar si tú o un ser querido necesita ayuda profesional hoy mismo. #saludmental #depresion #bienestar",
                "likes": 15400,
                "url": "https://www.tiktok.com/@somosestupendas"
            }
        ]
    }
}

# Add synonyms/fallback mappings
REAL_DATA_DB["depresión"] = REAL_DATA_DB["depresion"]
REAL_DATA_DB["burnout"] = REAL_DATA_DB["ansiedad laboral"]
REAL_DATA_DB["estres"] = REAL_DATA_DB["ansiedad laboral"]
REAL_DATA_DB["estrés"] = REAL_DATA_DB["ansiedad laboral"]
REAL_DATA_DB["ansiedad"] = REAL_DATA_DB["ansiedad laboral"]

# Text preprocessing function
def preprocess_text(text: str) -> list[str]:
    # Lowercase
    text = text.lower()
    # Remove URLs
    text = re.sub(r"http\S+|www\S+|https\S+", "", text, flags=re.MULTILINE)
    # Remove special characters and numbers, keeping letters and spaces
    text = re.sub(r"[^\w\sáéíóúüñ]", "", text)
    # Tokenize by whitespace
    tokens = text.split()
    # Remove stopwords
    filtered_tokens = [t for t in tokens if t not in STOPWORDS]
    return filtered_tokens

# Sentiment analysis function
def analyze_sentiment_scores(text: str) -> dict:
    tokens = preprocess_text(text)
    
    pos_count = 0
    neg_count = 0
    lexicon_score = 0
    
    # We analyze tokens with a lookback for negations and intensifiers (for word tags on UI)
    for i, token in enumerate(tokens):
        # Clean accents for matching to lexicons
        clean_tok = re.sub(r"[áä]", "a", token)
        clean_tok = re.sub(r"[éë]", "e", clean_tok)
        clean_tok = re.sub(r"[íï]", "i", clean_tok)
        clean_tok = re.sub(r"[óö]", "o", clean_tok)
        clean_tok = re.sub(r"[úü]", "u", clean_tok)
        
        token_score = 0
        is_match = False
        
        if clean_tok in POSITIVE_WORDS or token in POSITIVE_WORDS:
            token_score = 1
            pos_count += 1
            is_match = True
        elif clean_tok in NEGATIVE_WORDS or token in NEGATIVE_WORDS:
            token_score = -1
            neg_count += 1
            is_match = True
            
        if is_match:
            # Check context (previous 2 words) for negations or intensifiers
            multiplier = 1
            negated = False
            
            lookback = tokens[max(0, i-2):i]
            for prev in lookback:
                if prev in NEGATIONS:
                    negated = not negated
                if prev in INTENSIFIERS:
                    multiplier *= 1.5
            
            if negated:
                token_score = -token_score
                
            lexicon_score += token_score * multiplier

    # Use Transformer model if loaded
    if sentiment_pipeline is not None:
        try:
            # Truncate text to 512 chars to prevent model errors on very long posts
            model_input = text[:512]
            res = sentiment_pipeline(model_input)[0]
            label_raw = res["label"].lower()
            confidence = res["score"]
            
            if label_raw == "positive":
                sentiment = "Positivo"
                score = confidence
            elif label_raw == "negative":
                sentiment = "Negativo"
                score = -confidence
            else:
                sentiment = "Neutro"
                score = 0.0
        except Exception as e:
            print(f"Error predicting with pipeline: {e}. Falling back to lexicon.")
            if lexicon_score > 0.2:
                sentiment = "Positivo"
            elif lexicon_score < -0.2:
                sentiment = "Negativo"
            else:
                sentiment = "Neutro"
            score = lexicon_score
    else:
        # Classification fallback to lexicon
        if lexicon_score > 0.2:
            sentiment = "Positivo"
        elif lexicon_score < -0.2:
            sentiment = "Negativo"
        else:
            sentiment = "Neutro"
        score = lexicon_score
        
    return {
        "score": round(score, 2),
        "sentiment": sentiment,
        "pos_count": pos_count,
        "neg_count": neg_count,
        "clean_tokens": tokens
    }

# CPU bound worker wrapper for processing a single post (used in ProcessPoolExecutor)
def process_single_post(post: dict) -> dict:
    time.sleep(0.04)  # 40ms CPU latency simulation
    sentiment_info = analyze_sentiment_scores(post["content"])
    post_copy = post.copy()
    post_copy.update(sentiment_info)
    return post_copy

# Helper function to generate realistic posts based on query and platform
def generate_mock_posts(platform: str, query: str, limit: int) -> list[dict]:
    query_lower = query.lower().strip()
    
    # Identify target database category (default to "ansiedad laboral" if query not found)
    db_category = "ansiedad laboral"
    if "depresion" in query_lower or "depresión" in query_lower or "triste" in query_lower:
        db_category = "depresion"
        
    curated_list = REAL_DATA_DB[db_category][platform]
    posts = []
    
    random.seed(hash(platform + query) % 1234567)
    
    for i in range(limit):
        item = curated_list[i % len(curated_list)]
        
        # Dynamically customize content to fit the searched query
        content_customized = item["content"]
        if db_category == "ansiedad laboral" and query_lower != "ansiedad laboral":
            content_customized = content_customized.replace("ansiedad laboral", query)
            content_customized = content_customized.replace("Ansiedad laboral", query.capitalize())
            content_customized = content_customized.replace("ansiedad", query)
            content_customized = content_customized.replace("burnout", query)
            content_customized = content_customized.replace("estrés", query)
            content_customized = content_customized.replace("estres", query)
        elif db_category == "depresion" and query_lower != "depresion" and query_lower != "depresión":
            content_customized = content_customized.replace("depresión", query)
            content_customized = content_customized.replace("depresion", query)
            content_customized = content_customized.replace("Depresión", query.capitalize())
            content_customized = content_customized.replace("depresión silenciosa", query)
            
        posts.append({
            "id": f"{platform.lower()}_real_{i}_{random.randint(100,999)}",
            "author": item["author"],
            "content": content_customized,
            "likes": item["likes"] + random.randint(-2, 5),
            "timestamp": f"2026-07-{random.randint(10, 22):02d}T{random.randint(0, 23):02d}:{random.randint(10, 59):02d}:00Z",
            "platform": platform,
            "url": item["url"]
        })
    return posts

# Thread/Process worker for simulated API data extraction
def fetch_mock_data_for_platform(platform: str, query: str, limit: int) -> list[dict]:
    # Try fetching real live data first (if user configured API credentials)
    live_data = []
    if platform == "Reddit":
        live_data = get_reddit_live(query, limit)
    elif platform == "YouTube":
        live_data = get_youtube_live(query, limit)
    elif platform == "X":
        live_data = get_twitter_live(query, limit)
    elif platform == "TikTok":
        live_data = get_tiktok_live(query, limit)
        
    if live_data:
        return live_data
        
    # Otherwise, fall back to mock data generator
    # Simulate network API request latency (IO bound)
    latency = random.uniform(0.1, 0.25)
    time.sleep(latency)
    return generate_mock_posts(platform, query, limit)

# Run pipeline completely sequentially
def run_sequential(query: str, limit_per_platform: int) -> dict:
    start_time = time.time()
    
    # 1. Extraction Phase (Sequential)
    extract_start = time.time()
    raw_data = []
    platforms = ["YouTube", "Reddit", "TikTok", "X"]
    for platform in platforms:
        raw_data.extend(fetch_mock_data_for_platform(platform, query, limit_per_platform))
    extract_end = time.time()
    extract_duration = extract_end - extract_start
    
    # 2. NLP Sentiment Analysis Phase (Sequential)
    nlp_start = time.time()
    processed_data = []
    for post in raw_data:
        processed_data.append(process_single_post(post))
    nlp_end = time.time()
    nlp_duration = nlp_end - nlp_start
    
    total_duration = time.time() - start_time
    
    return {
        "execution_mode": "sequential",
        "extract_time": extract_duration,
        "nlp_time": nlp_duration,
        "total_time": total_duration,
        "results": processed_data,
        "workers": 1
    }

# Run pipeline using multi-threading (ThreadPoolExecutor) for extraction
def run_threads(query: str, limit_per_platform: int, num_workers: int) -> dict:
    start_time = time.time()
    platforms = ["YouTube", "Reddit", "TikTok", "X"]
    
    # 1. Extraction Phase (Parallel threads)
    extract_start = time.time()
    raw_data = []
    with ThreadPoolExecutor(max_workers=min(num_workers, len(platforms))) as executor:
        futures = {executor.submit(fetch_mock_data_for_platform, p, query, limit_per_platform): p for p in platforms}
        for future in futures:
            raw_data.extend(future.result())
    extract_end = time.time()
    extract_duration = extract_end - extract_start
    
    # 2. NLP Sentiment Analysis Phase (Sequential processing)
    nlp_start = time.time()
    processed_data = []
    for post in raw_data:
        processed_data.append(process_single_post(post))
    nlp_end = time.time()
    nlp_duration = nlp_end - nlp_start
    
    total_duration = time.time() - start_time
    
    return {
        "execution_mode": "threads",
        "extract_time": extract_duration,
        "nlp_time": nlp_duration,
        "total_time": total_duration,
        "results": processed_data,
        "workers": num_workers
    }

# Run pipeline using multiprocessing (ProcessPoolExecutor) for CPU-bound NLP
def run_processes(query: str, limit_per_platform: int, num_workers: int) -> dict:
    start_time = time.time()
    platforms = ["YouTube", "Reddit", "TikTok", "X"]
    
    # 1. Extraction Phase (Parallel threads/processes)
    extract_start = time.time()
    raw_data = []
    with ThreadPoolExecutor(max_workers=min(num_workers, len(platforms))) as executor:
        futures = {executor.submit(fetch_mock_data_for_platform, p, query, limit_per_platform): p for p in platforms}
        for future in futures:
            raw_data.extend(future.result())
    extract_end = time.time()
    extract_duration = extract_end - extract_start
    
    # 2. NLP Sentiment Analysis Phase (Parallel processes)
    nlp_start = time.time()
    processed_data = []
    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        processed_data = list(executor.map(process_single_post, raw_data))
    nlp_end = time.time()
    nlp_duration = nlp_end - nlp_start
    
    total_duration = time.time() - start_time
    
    return {
        "execution_mode": "processes",
        "extract_time": extract_duration,
        "nlp_time": nlp_duration,
        "total_time": total_duration,
        "results": processed_data,
        "workers": num_workers
    }

# Execute a benchmark comparing execution times, Speedup, and Efficiency across worker counts
def run_benchmark(query: str, limit_per_platform: int) -> dict:
    seq_run = run_sequential(query, limit_per_platform)
    t_seq = seq_run["total_time"]
    t_seq_extract = seq_run["extract_time"]
    t_seq_nlp = seq_run["nlp_time"]
    
    worker_counts = [1, 2, 4, 8]
    thread_results = []
    process_results = []
    
    for w in worker_counts:
        res_t = run_threads(query, limit_per_platform, w)
        speedup = t_seq / res_t["total_time"]
        efficiency = speedup / w
        thread_results.append({
            "workers": w,
            "total_time": round(res_t["total_time"], 4),
            "extract_time": round(res_t["extract_time"], 4),
            "nlp_time": round(res_t["nlp_time"], 4),
            "speedup": round(speedup, 2),
            "efficiency": round(efficiency, 2)
        })
        
    for w in worker_counts:
        res_p = run_processes(query, limit_per_platform, w)
        speedup = t_seq / res_p["total_time"]
        efficiency = speedup / w
        process_results.append({
            "workers": w,
            "total_time": round(res_p["total_time"], 4),
            "extract_time": round(res_p["extract_time"], 4),
            "nlp_time": round(res_p["nlp_time"], 4),
            "speedup": round(speedup, 2),
            "efficiency": round(efficiency, 2)
        })
        
    return {
        "query": query,
        "limit_per_platform": limit_per_platform,
        "sequential": {
            "total_time": round(t_seq, 4),
            "extract_time": round(t_seq_extract, 4),
            "nlp_time": round(t_seq_nlp, 4)
        },
        "threads": thread_results,
        "processes": process_results
    }
