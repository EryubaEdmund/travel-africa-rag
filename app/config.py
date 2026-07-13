"""
Central configuration for the Travel Africa RAG Assistant.

All secrets / tunables come from environment variables (see .env.example).
Nothing here requires a paid API key to run -- the app degrades gracefully
to free/local options when a key is missing.
"""
import os
from dotenv import load_dotenv

load_dotenv()  # reads a local .env file if present


class Settings:
    # --- General ---
    APP_NAME: str = "Travel Africa RAG Assistant"
    DATA_DIR: str = os.getenv("DATA_DIR", "data")
    RAW_DATA_PATH: str = os.path.join(DATA_DIR, "hotels_raw.json")
    CLEAN_DATA_PATH: str = os.path.join(DATA_DIR, "hotels_clean.json")
    SEED_DATA_PATH: str = os.path.join(DATA_DIR, "hotels_seed.json")

    # --- Embeddings (free, local, no key needed) ---
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    # --- Vector store (Chroma, free, local, persisted to disk) ---
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "data/chroma_store")
    CHROMA_COLLECTION: str = os.getenv("CHROMA_COLLECTION", "hotels")

    # --- LLM answer generation (pluggable, free-tier friendly) ---
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1/chat/completions"

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_BASE_URL: str = "https://api.openai.com/v1/chat/completions"

    # --- Enrichment (free, no key needed) ---
    NOMINATIM_URL: str = "https://nominatim.openstreetmap.org/search"
    NOMINATIM_USER_AGENT: str = os.getenv(
        "NOMINATIM_USER_AGENT", "travel-africa-rag-student-project (contact: you@example.com)"
    )
    NOMINATIM_MIN_DELAY_SECONDS: float = 1.1

    EXCHANGE_RATE_URL: str = "https://api.exchangerate.host/latest"

    # --- Scraping etiquette ---
    SCRAPER_USER_AGENT: str = os.getenv(
        "SCRAPER_USER_AGENT", "travel-africa-rag-student-project/1.0 (educational use)"
    )
    SCRAPER_DELAY_SECONDS: float = float(os.getenv("SCRAPER_DELAY_SECONDS", "1.5"))
    SCRAPER_TIMEOUT_SECONDS: int = 15


settings = Settings()
