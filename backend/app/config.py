import os
from pathlib import Path
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "PolicyVision AI"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    
    # Storage and paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    FILE_CACHE_DIR: Path = BASE_DIR / "file_cache"
    FONTS_DIR: Path = BASE_DIR / "fonts"
    CHROMA_PERSIST_DIR: Path = BASE_DIR / "chroma_data"
    
    # Backends
    SESSION_BACKEND: str = "memory"  # "memory" or "redis"
    REDIS_URL: str = "redis://localhost:6379/0"
    LLM_BACKEND: str = os.getenv("LLM_BACKEND", "groq")  # "groq", "heuristic", "llama_cpp", "transformers"
    IMAGE_BACKEND: str = "canvas"  # "canvas", "gemini", or "cloudflare"
    ENABLE_OCR: bool = False
    
    # Google Gemini Nano Banana Image Configs
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_IMAGE_MODEL: str = os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")
    GEMINI_IMAGE_FALLBACK_MODELS: list[str] = [
        "gemini-3.1-flash-image-preview",
        "gemini-2.5-flash-image",
    ]
    
    # Groq API Configs
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    
    # Cloudflare Workers AI Configs (FLUX.2 [dev] primary + Llama 3.3 70B & Llama 4 Scout)
    CF_ACCOUNT_ID: str = os.getenv("CF_ACCOUNT_ID", "")
    CF_API_TOKEN: str = os.getenv("CF_API_TOKEN", "")
    CF_IMAGE_MODEL: str = os.getenv("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-2-dev")
    CF_IMAGE_FALLBACK_MODELS: list[str] = [
        "@cf/black-forest-labs/flux-2-klein-9b",
        "@cf/leonardo/lucid-origin",
    ]
    CF_PLANNER_MODEL: str = os.getenv("CF_PLANNER_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")
    CF_VISION_MODEL: str = os.getenv("CF_VISION_MODEL", "@cf/meta/llama-4-scout-17b-16e-instruct")
    
    # Model configs
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    LLM_MODEL_PATH: str = "models/llama-3.1-8b-instruct.Q4_K_M.gguf"
    
    # Limits & Timeouts
    MAX_FILE_SIZE_BYTES: int = 50 * 1024 * 1024  # 50 MB
    MAX_PDF_PAGES: int = 100
    MIN_TEXT_CHARS: int = 50
    MAX_TEXT_CHARS: int = 5000
    
    PDF_PROCESS_TIMEOUT_SEC: int = 60
    INDEXING_TIMEOUT_SEC: int = 30
    LLM_EXTRACTION_TIMEOUT_SEC: int = 120
    LLM_SIMPLIFY_TIMEOUT_SEC: int = 15
    LLM_TRANSLATION_TIMEOUT_SEC: int = 20
    LLM_QA_TIMEOUT_SEC: int = 25
    IMAGE_GEN_TIMEOUT_SEC: int = 120
    ZIP_EXPORT_TIMEOUT_SEC: int = 30
    
    SESSION_INACTIVITY_HOURS: int = 4
    QA_INACTIVITY_MINUTES: int = 30
    MAX_QA_HISTORY: int = 10
    
    class Config:
        env_file = [str(Path(__file__).resolve().parent.parent / ".env"), ".env"]
        extra = "ignore"

settings = Settings()
os.makedirs(settings.FILE_CACHE_DIR, exist_ok=True)
os.makedirs(settings.FONTS_DIR, exist_ok=True)

