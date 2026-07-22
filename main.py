from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os

from concurrency_engine import run_sequential, run_threads, run_processes, run_benchmark

app = FastAPI(
    title="Análisis de Salud Mental en Redes Sociales con Computación Paralela",
    description="Backend API para extraer, preprocesar y clasificar sentimientos de comentarios de redes sociales de forma paralela."
)

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Endpoint for executing a single analysis run
@app.get("/api/analyze")
def analyze(
    query: str = Query(..., description="Término de búsqueda relacionado con salud mental (ej. ansiedad, burnout)"),
    strategy: str = Query("sequential", description="Estrategia de concurrencia a utilizar: sequential, threads, processes"),
    limit: int = Query(10, description="Número de posts a extraer por red social"),
    workers: int = Query(4, description="Número de trabajadores concurrentes a utilizar (hilos o procesos)")
):
    if strategy not in ["sequential", "threads", "processes"]:
        raise HTTPException(status_code=400, detail="Estrategia inválida. Use: sequential, threads o processes.")
        
    if limit < 1 or limit > 50:
        raise HTTPException(status_code=400, detail="El límite por plataforma debe estar entre 1 y 50.")
        
    if workers < 1 or workers > 16:
        raise HTTPException(status_code=400, detail="El número de trabajadores debe estar entre 1 y 16.")

    try:
        if strategy == "threads":
            data = run_threads(query, limit, workers)
        elif strategy == "processes":
            data = run_processes(query, limit, workers)
        else:
            data = run_sequential(query, limit)
            
        return {
            "execution_mode": data["execution_mode"],
            "extract_time": round(data["extract_time"], 4),
            "nlp_time": round(data["nlp_time"], 4),
            "total_time": round(data["total_time"], 4),
            "workers": data["workers"],
            "count": len(data["results"]),
            "results": data["results"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error ejecutando el procesamiento: {str(e)}")

# API Endpoint for running the performance benchmark suite
@app.get("/api/benchmark")
def benchmark(
    query: str = Query(..., description="Término de búsqueda sobre salud mental"),
    limit: int = Query(10, description="Número de posts a extraer por red social")
):
    if limit < 1 or limit > 50:
        raise HTTPException(status_code=400, detail="El límite por plataforma debe estar entre 1 y 50.")
        
    try:
        benchmark_results = run_benchmark(query, limit)
        return benchmark_results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en la ejecución del benchmark: {str(e)}")

from pydantic import BaseModel

class ConfigData(BaseModel):
    youtube_key: str | None = None
    twitter_token: str | None = None
    tiktok_session: str | None = None

@app.get("/api/config")
def get_config():
    # Reload environment in case .env was edited manually
    from dotenv import load_dotenv
    load_dotenv()
    return {
        "youtube_configured": bool(os.getenv("YOUTUBE_API_KEY")),
        "twitter_configured": bool(os.getenv("TWITTER_BEARER_TOKEN")),
        "tiktok_configured": bool(os.getenv("TIKTOK_SESSION_ID")),
        "reddit_configured": True # Reddit uses public JSON scraping, always active!
    }

@app.post("/api/config")
def update_config(data: ConfigData):
    try:
        env_lines = []
        if os.path.exists(".env"):
            with open(".env", "r") as f:
                env_lines = f.readlines()
                
        env_dict = {}
        for line in env_lines:
            if "=" in line:
                k, v = line.strip().split("=", 1)
                env_dict[k.strip()] = v.strip()
                
        if data.youtube_key is not None:
            env_dict["YOUTUBE_API_KEY"] = data.youtube_key
        if data.twitter_token is not None:
            env_dict["TWITTER_BEARER_TOKEN"] = data.twitter_token
        if data.tiktok_session is not None:
            env_dict["TIKTOK_SESSION_ID"] = data.tiktok_session
            
        with open(".env", "w") as f:
            for k, v in env_dict.items():
                f.write(f"{k}={v}\n")
                
        # Update current process environment
        if "YOUTUBE_API_KEY" in env_dict: os.environ["YOUTUBE_API_KEY"] = env_dict["YOUTUBE_API_KEY"]
        if "TWITTER_BEARER_TOKEN" in env_dict: os.environ["TWITTER_BEARER_TOKEN"] = env_dict["TWITTER_BEARER_TOKEN"]
        if "TIKTOK_SESSION_ID" in env_dict: os.environ["TIKTOK_SESSION_ID"] = env_dict["TIKTOK_SESSION_ID"]
        
        return {"status": "success", "message": "Credenciales guardadas y recargadas correctamente."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error guardando configuración: {str(e)}")

# Create static directory if not exists
os.makedirs("static", exist_ok=True)

# Mount the static directory for frontend assets
app.mount("/static", StaticFiles(directory="static"), name="static")

# Route to serve the frontend main page
@app.get("/")
def read_root():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    # Execute with reload for development
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
