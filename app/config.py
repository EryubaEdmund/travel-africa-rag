"""
Central configuration for the Travel Africa RAG Assistant.

All secrets / tunables come from environment variables (see .env.example).
Nothing here requires a paid API key to run — the app degrades gracefully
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
    # sentence-transformers model, downloaded once and cached locally.
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    # --- Vector store (Chroma, free, local, persisted to disk) ---
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "data/chroma_store")
    CHROMA_COLLECTION: str = os.getenv("CHROMA_COLLECTION", "hotels")

    # --- LLM answer generation (pluggable, free-tier friendly) ---
    # Priority order if multiple keys are set: GROQ -> OPENAI -> local fallback.
    # Groq offers a generous free tier and an OpenAI-compatible /chat/completions API.
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1/chat/completions"

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_BASE_URL: str = "https://api.openai.com/v1/chat/completions"

    # --- Enrichment (free, no key needed) ---
    # OpenStreetMap Nominatim — requires a descriptive User-Agent and rate limiting.
    NOMINATIM_URL: str = "https://nominatim.openstreetmap.org/search"
    NOMINATIM_USER_AGENT: str = os.getenv(
        "NOMINATIM_USER_AGENT", "travel-africa-rag-student-project (contact: you@example.com)"
    )
    NOMINATIM_MIN_DELAY_SECONDS: float = 1.1  # Nominatim usage policy: max 1 req/sec

    # Free currency conversion, no key required.
    EXCHANGE_RATE_URL: str = "https://api.exchangerate.host/latest"

    # --- Scraping etiquette ---
    SCRAPER_USER_AGENT: str = os.getenv(
        "SCRAPER_USER_AGENT", "travel-africa-rag-student-project/1.0 (educational use)"
    )
    SCRAPER_DELAY_SECONDS: float = float(os.getenv("SCRAPER_DELAY_SECONDS", "1.5"))
    SCRAPER_TIMEOUT_SECONDS: int = 15

    # --- Live hotel data source: OpenStreetMap Overpass API (free, no key) ---
    # This is a genuine public API (not HTML scraping), so robots.txt does not
    # apply. The public instances are shared and rate-limited, so requests
    # are throttled, retried with exponential backoff on 429/5xx, and
    # failed-over across multiple mirrors -- see scrape_overpass() in
    # app/scraping/scraper.py.
    # Full mirror list: https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances
    OVERPASS_URLS: list = [
        u.strip() for u in os.getenv(
            "OVERPASS_URLS",
            "https://overpass-api.de/api/interpreter,"
            "https://overpass.kumi.systems/api/interpreter,"
            "https://lz4.overpass-api.de/api/interpreter",
        ).split(",") if u.strip()
    ]
    OVERPASS_RADIUS_METERS: int = int(os.getenv("OVERPASS_RADIUS_METERS", "15000"))
    OVERPASS_DELAY_SECONDS: float = float(os.getenv("OVERPASS_DELAY_SECONDS", "2.0"))
    OVERPASS_TIMEOUT_SECONDS: int = 30
    OVERPASS_MAX_RETRIES_PER_ENDPOINT: int = int(os.getenv("OVERPASS_MAX_RETRIES_PER_ENDPOINT", "2"))
    OVERPASS_BACKOFF_BASE_SECONDS: float = float(os.getenv("OVERPASS_BACKOFF_BASE_SECONDS", "3.0"))

    # --- Optional live hotel data source: Geoapify Places API ---
    # Free tier (~3,000 requests/day at time of writing). Sign up for a free
    # key at https://www.geoapify.com and set GEOAPIFY_API_KEY in .env.
    # This source is skipped automatically if no key is configured.
    GEOAPIFY_API_KEY: str = os.getenv("GEOAPIFY_API_KEY", "")
    GEOAPIFY_URL: str = "https://api.geoapify.com/v2/places"
    GEOAPIFY_RADIUS_METERS: int = int(os.getenv("GEOAPIFY_RADIUS_METERS", "15000"))
    GEOAPIFY_LIMIT: int = int(os.getenv("GEOAPIFY_LIMIT", "20"))
    GEOAPIFY_DELAY_SECONDS: float = float(os.getenv("GEOAPIFY_DELAY_SECONDS", "1.0"))


settings = Settings()
