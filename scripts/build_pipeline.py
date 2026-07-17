"""
Run the whole pipeline once from the command line, without going through
the API:

    python scripts/build_pipeline.py

Equivalent to calling, in order:
    POST /scrape
    POST /upload-data
    POST /create-embeddings
"""
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.scraping import scraper
from app.cleaning import normalize
from app.enrichment import enrich
from app.embeddings import embedder
from app.vectorstore import store as vectorstore


def main(sources=None, geocode=False):
    os.makedirs(settings.DATA_DIR, exist_ok=True)
    # Default: try live Overpass (free, no key) + Geoapify (free, optional
    # key) first; run_scrape() auto-falls-back to the curated seed dataset
    # (real + placeholder records) if live sources return nothing.
    sources = sources or ["overpass", "geoapify"]

    print(f"[1/5] Scraping/collecting data from: {sources} ...")
    raw = scraper.run_scrape(source_keys=sources, use_seed_fallback=True)
    with open(settings.RAW_DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=2)
    print(f"      -> {len(raw)} raw records saved to {settings.RAW_DATA_PATH}")

    print("[2/5] Cleaning and normalizing ...")
    cleaned = normalize.clean_dataset(raw)
    print(f"      -> {len(cleaned)} clean records")

    print("[3/5] Enriching (category, nearby attractions"
          f"{', geocoding' if geocode else ''}) ...")
    enriched = enrich.enrich_dataset(cleaned, do_geocode=geocode)
    with open(settings.CLEAN_DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(enriched, f, indent=2)
    print(f"      -> saved to {settings.CLEAN_DATA_PATH}")

    print("[4/5] Building embeddings (this downloads the model on first run) ...")
    texts = [embedder.hotel_to_text(h) for h in enriched]
    vectors = embedder.embed_texts(texts)

    print("[5/5] Storing in ChromaDB ...")
    n = vectorstore.upsert_hotels(enriched, vectors, texts)
    print(f"      -> {n} hotel records embedded and indexed.")
    print("\nDone. Start the API with:  uvicorn app.main:app --reload")


if __name__ == "__main__":
    main()
