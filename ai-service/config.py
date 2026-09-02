"""Configuration generale du moteur DataLensAI.

Une seule source de verite : charge le .env, expose les chemins, les parametres
du LLM et les clients Groq (sync pour le CLI, async pour FastAPI).
"""
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from groq import AsyncGroq, Groq
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = BASE_DIR / "prompts"
SOURCES_DIR = BASE_DIR / "sources"
CACHE_DIR = BASE_DIR / ".cache"

# Priorite : ai-service/.env (le plus specifique) puis .env racine du projet
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")


class LLMSettings(BaseModel):
    """Parametres du LLM Groq (model, temperature, tailles, retries)."""
    model: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.0"))
    max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))
    comprehension_max_tokens: int = int(os.getenv("LLM_COMPREHENSION_MAX_TOKENS", "512"))
    max_retries: int = int(os.getenv("LLM_MAX_RETRIES", "5"))
    timeout: float = float(os.getenv("LLM_TIMEOUT", "60"))
    # Effort de raisonnement des modeles gpt-oss : low evite que la reflexion cachée
    # ne consomme le budget de tokens au detriment du JSON produit.
    reasoning_effort: str = os.getenv("LLM_REASONING_EFFORT", "low")


class Settings(BaseModel):
    """Configuration globale : cles, chemins, parametres du pipeline."""
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    llm: LLMSettings = LLMSettings()
    max_web_pages: int = int(os.getenv("MAX_WEB_PAGES", "5"))
    max_search_results: int = int(os.getenv("MAX_SEARCH_RESULTS", "10"))
    http_timeout: float = float(os.getenv("HTTP_TIMEOUT", "20"))
    http_max_retries: int = int(os.getenv("HTTP_MAX_RETRIES", "3"))
    max_data_points: int = int(os.getenv("MAX_DATA_POINTS", "100"))
    estimation_allowed: bool = os.getenv("ESTIMATION_ALLOWED", "true").lower() == "true"
    min_source_score: float = float(os.getenv("MIN_SOURCE_SCORE", "5"))

    @property
    def has_api_key(self) -> bool:
        return bool(self.groq_api_key)


settings = Settings()


def sync_client() -> Groq:
    """Client Groq synchrone (utilise par le CLI)."""
    if not settings.has_api_key:
        raise RuntimeError("GROQ_API_KEY manquante dans ai-service/.env")
    return Groq(api_key=settings.groq_api_key)


def async_client() -> AsyncGroq:
    """Client Groq asynchrone (utilise par l API FastAPI)."""
    if not settings.has_api_key:
        raise RuntimeError("GROQ_API_KEY manquante dans ai-service/.env")
    return AsyncGroq(api_key=settings.groq_api_key)


def today() -> str:
    """Date du jour pour injection dynamique dans les prompts."""
    return datetime.now().strftime("%d/%m/%Y")


def ensure_dirs() -> None:
    """Cree les dossiers necessaires (logs, cache) s ils n existent pas."""
    for path in (CACHE_DIR, Path("logs")):
        path.mkdir(parents=True, exist_ok=True)
