"""
Serveur FastAPI pour l'autocomplétion de code.
Ultra-rapide et optimisé pour la production.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import yaml
from pathlib import Path
import time
from loguru import logger
import sys

# Configuration du logging
logger.remove()
logger.add(sys.stderr, level="INFO")

# Imports locaux
from src.models.optimized_model import OptimizedCodeModel
from src.cache.completion_cache import CompletionCache
from src.inference.autocomplete_engine import AutocompleteEngine


# Modèles Pydantic
class CompletionRequest(BaseModel):
    """Requête de complétion."""
    prompt: str = Field(..., description="Code à compléter")
    language: str = Field(default="python", description="Langage de programmation")
    max_new_tokens: int = Field(default=64, ge=1, le=512)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    top_p: float = Field(default=0.95, ge=0.0, le=1.0)
    top_k: int = Field(default=50, ge=1, le=100)
    num_completions: int = Field(default=3, ge=1, le=10)
    max_lines: Optional[int] = Field(default=None, ge=1, le=50)


class CompletionResponse(BaseModel):
    """Réponse de complétion."""
    completions: List[str]
    cached: bool
    inference_time: float
    metadata: Dict[str, Any]


class HealthResponse(BaseModel):
    """Réponse de santé."""
    status: str
    model_info: Dict[str, Any]
    cache_stats: Dict[str, Any]
    uptime: float


# Initialisation de l'application
app = FastAPI(
    title="Code LLM API",
    description="API d'autocomplétion de code ultra-rapide",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Variables globales
model: Optional[OptimizedCodeModel] = None
cache: Optional[CompletionCache] = None
autocomplete: Optional[AutocompleteEngine] = None
config: Dict[str, Any] = {}
start_time: float = time.time()


@app.on_event("startup")
async def startup_event():
    """Initialisation au démarrage."""
    global model, cache, autocomplete, config

    logger.info("Démarrage du serveur d'autocomplétion...")

    # Charger la configuration
    config_path = Path("configs/model_config.yaml")
    if config_path.exists():
        with open(config_path) as f:
            config = yaml.safe_load(f)
        logger.info(f"Configuration chargée depuis {config_path}")
    else:
        # Configuration par défaut
        config = {
            "model": {
                "name": "Salesforce/codegen-350M-mono",
                "quantization": "int8",
                "device": "auto",
                "use_flash_attention": True,
                "max_new_tokens": 64,
                "temperature": 0.2,
                "top_p": 0.95,
                "top_k": 50,
                "num_return_sequences": 3,
            },
            "cache": {
                "enabled": True,
                "max_size": 1000,
                "ttl": 3600,
            },
        }
        logger.warning("Configuration par défaut utilisée")

    # Initialiser le modèle
    model_config = config.get("model", {})
    model = OptimizedCodeModel(
        model_name=model_config.get("name", "Salesforce/codegen-350M-mono"),
        quantization=model_config.get("quantization", "int8"),
        device=model_config.get("device", "auto"),
        use_flash_attention=model_config.get("use_flash_attention", True),
    )

    # Initialiser le cache
    cache_config = config.get("cache", {})
    cache = CompletionCache(
        enabled=cache_config.get("enabled", True),
        max_size=cache_config.get("max_size", 1000),
        ttl=cache_config.get("ttl", 3600),
    )

    # Initialiser le moteur d'autocomplétion
    autocomplete = AutocompleteEngine()

    logger.info("✓ Serveur prêt à recevoir des requêtes")


@app.post("/v1/completions", response_model=CompletionResponse)
async def create_completion(request: CompletionRequest) -> CompletionResponse:
    """
    Génère des complétions de code.

    Args:
        request: Paramètres de complétion

    Returns:
        Complétions générées avec métadonnées
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Modèle non initialisé")

    start_time_req = time.time()
    cached = False

    # Vérifier le cache
    cached_result = cache.get(
        prompt=request.prompt,
        max_new_tokens=request.max_new_tokens,
        temperature=request.temperature,
        top_p=request.top_p,
        top_k=request.top_k,
        num_return_sequences=request.num_completions,
    )

    if cached_result is not None:
        completions = cached_result
        cached = True
        logger.info("Complétion servie depuis le cache")
    else:
        # Générer les complétions
        completions = model.generate_completion(
            prompt=request.prompt,
            max_new_tokens=request.max_new_tokens,
            temperature=request.temperature,
            top_p=request.top_p,
            top_k=request.top_k,
            num_return_sequences=request.num_completions,
        )

        # Mettre en cache
        cache.set(
            prompt=request.prompt,
            max_new_tokens=request.max_new_tokens,
            temperature=request.temperature,
            top_p=request.top_p,
            top_k=request.top_k,
            num_return_sequences=request.num_completions,
            completions=completions,
        )

    # Ranking et post-processing
    candidates = autocomplete.rank_completions(
        completions=completions,
        context=request.prompt,
        language=request.language,
    )

    # Post-traitement
    final_completions = [
        autocomplete.post_process(
            candidate.text,
            max_lines=request.max_lines,
        )
        for candidate in candidates
    ]

    inference_time = time.time() - start_time_req

    return CompletionResponse(
        completions=final_completions,
        cached=cached,
        inference_time=inference_time,
        metadata={
            "num_candidates": len(candidates),
            "scores": [c.score for c in candidates],
        },
    )


@app.get("/v1/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Vérifie la santé du service.

    Returns:
        Informations sur le statut et les statistiques
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Service non prêt")

    return HealthResponse(
        status="healthy",
        model_info=model.get_model_info(),
        cache_stats=cache.get_stats(),
        uptime=time.time() - start_time,
    )


@app.get("/v1/stats")
async def get_stats() -> Dict[str, Any]:
    """
    Retourne les statistiques détaillées.

    Returns:
        Statistiques du modèle, cache et autocomplétion
    """
    return {
        "model": model.get_stats() if model else {},
        "cache": cache.get_stats() if cache else {},
        "autocomplete": autocomplete.get_stats() if autocomplete else {},
        "uptime": time.time() - start_time,
    }


@app.post("/v1/cache/clear")
async def clear_cache() -> Dict[str, str]:
    """Vide le cache."""
    if cache:
        cache.clear()
        return {"status": "success", "message": "Cache vidé"}
    return {"status": "error", "message": "Cache non disponible"}


@app.get("/")
async def root():
    """Page d'accueil."""
    return {
        "message": "Code LLM API - Autocomplétion ultra-rapide",
        "version": "1.0.0",
        "endpoints": {
            "completions": "/v1/completions",
            "health": "/v1/health",
            "stats": "/v1/stats",
            "docs": "/docs",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.inference.server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        workers=1,
    )
