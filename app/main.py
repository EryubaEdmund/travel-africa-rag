"""
Travel Africa: Kenya Hotel Discovery and Trip Planning RAG Assistant
FastAPI backend.

Pipeline layers (see app/ subpackages):
  scraping    -> cleaning -> enrichment -> embeddings -> vectorstore -> rag
"""
import json
import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models.schemas import (
    AskRequest, AskResponse, CreateEmbeddingsResponse, Hotel,
    PlanTripRequest, PlanTripResponse, ScrapeRequest, UploadDataResponse,
)
from app.scraping import scraper
from app.cleaning import normalize
from app.enrichment import enrich
from app.embeddings import embedder
from app.vectorstore import store as vectorstore
from app.rag import pipeline

app = FastAPI(
    title=settings.APP_NAME,
    description="RAG-powered hotel discovery and trip planning assistant for Kenya & East Africa.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten for production
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.DATA_DIR, exist_ok=True)


def _load_json(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(records: List[dict], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "hotels_indexed": _safe_count(),
    }


def _safe_count() -> int:
    try:
        return vectorstore.count()
    except Exception:
        return 0


# ---------------------------------------------------------------------------
@app.post("/scrape")
def scrape(req: ScrapeRequest):
    """Step 1: scrape/collect raw hotel data from configured sources."""
    raw_records = scraper.run_scrape(source_keys=req.sources, use_seed_fallback=req.use_seed_fallback)
    if not raw_records:
        raise HTTPException(status_code=502, detail="No data could be collected from any source.")
    _save_json(raw_records, settings.RAW_DATA_PATH)
    return {
        "records_scraped": len(raw_records),
        "raw_data_path": settings.RAW_DATA_PATH,
        "message": "Run POST /upload-data (or re-use this raw file) to clean and structure the dataset next.",
    }


# ---------------------------------------------------------------------------
@app.post("/upload-data", response_model=UploadDataResponse)
async def upload_data(file: Optional[UploadFile] = File(default=None)):
    """
    Steps 2: clean and structure hotel data.

    - If a CSV/JSON file is uploaded, it is used as the raw source.
    - Otherwise, falls back to whatever was last written by POST /scrape.
    """
    if file is not None:
        content = await file.read()
        if file.filename.endswith(".json"):
            raw_records = json.loads(content)
        elif file.filename.endswith(".csv"):
            import io
            import pandas as pd
            df = pd.read_csv(io.BytesIO(content))
            raw_records = df.to_dict(orient="records")
        else:
            raise HTTPException(status_code=400, detail="Only .csv or .json files are supported.")
    else:
        raw_records = _load_json(settings.RAW_DATA_PATH)
        if not raw_records:
            raise HTTPException(
                status_code=400,
                detail="No file uploaded and no raw data found. Call POST /scrape first or upload a file.",
            )

    cleaned = normalize.clean_dataset(raw_records)
    enriched = enrich.enrich_dataset(cleaned, do_geocode=False)  # geocode lazily / on demand to stay fast
    _save_json(enriched, settings.CLEAN_DATA_PATH)

    return UploadDataResponse(
        records_received=len(raw_records),
        records_after_cleaning=len(enriched),
        message=f"Cleaned dataset saved to {settings.CLEAN_DATA_PATH}. Run POST /create-embeddings next.",
    )


# ---------------------------------------------------------------------------
@app.post("/create-embeddings", response_model=CreateEmbeddingsResponse)
def create_embeddings(geocode: bool = False):
    """Steps 3-6: convert records to text, chunk, embed, and store in the vector DB."""
    hotels = _load_json(settings.CLEAN_DATA_PATH)
    if not hotels:
        raise HTTPException(
            status_code=400,
            detail="No cleaned dataset found. Call POST /scrape then POST /upload-data first.",
        )

    if geocode:
        hotels = enrich.enrich_dataset(hotels, do_geocode=True)
        _save_json(hotels, settings.CLEAN_DATA_PATH)

    texts = [embedder.hotel_to_text(h) for h in hotels]
    embeddings = embedder.embed_texts(texts)
    n = vectorstore.upsert_hotels(hotels, embeddings, texts)

    return CreateEmbeddingsResponse(
        records_embedded=n,
        collection=settings.CHROMA_COLLECTION,
        message="Embeddings created and stored. The assistant is ready for POST /ask.",
    )


# ---------------------------------------------------------------------------
@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    """Steps 7-10: retrieve relevant hotels and generate a sourced answer."""
    if _safe_count() == 0:
        raise HTTPException(
            status_code=400,
            detail="No embeddings found. Run /scrape -> /upload-data -> /create-embeddings first.",
        )
    result = pipeline.ask(req.question, top_k=req.top_k, location_filter=req.location_filter)
    return AskResponse(**result)


# ---------------------------------------------------------------------------
@app.get("/hotels", response_model=List[Hotel])
def list_hotels(limit: int = 100):
    records = vectorstore.get_all(limit=limit)
    return [_metadata_to_hotel(r) for r in records]


@app.get("/hotels/{location}", response_model=List[Hotel])
def hotels_by_location(location: str):
    records = vectorstore.get_all(location=normalize.normalize_location(location))
    if not records:
        raise HTTPException(status_code=404, detail=f"No hotels found for location '{location}'.")
    return [_metadata_to_hotel(r) for r in records]


def _metadata_to_hotel(record: dict) -> Hotel:
    def split_list(v):
        return [x.strip() for x in str(v).split(",") if x.strip()] if v else []

    return Hotel(
        hotel_id=record.get("hotel_id"),
        hotel_name=record.get("hotel_name", ""),
        location=record.get("location", ""),
        county_or_region=record.get("county_or_region", ""),
        country=record.get("country", "Kenya"),
        description=record.get("description", ""),
        price_range=record.get("price_range", ""),
        min_price_usd=record.get("min_price_usd") or None,
        max_price_usd=record.get("max_price_usd") or None,
        amenities=split_list(record.get("amenities")),
        room_types=split_list(record.get("room_types")),
        rating=record.get("rating") or None,
        review_summary=record.get("review_summary", ""),
        nearby_attractions=split_list(record.get("nearby_attractions")),
        hotel_category=record.get("hotel_category", ""),
        contact_info=record.get("contact_info", ""),
        website_url=record.get("website_url", ""),
        image_url=record.get("image_url", ""),
        source_url=record.get("source_url", ""),
        latitude=record.get("latitude") or None,
        longitude=record.get("longitude") or None,
    )


# ---------------------------------------------------------------------------
@app.post("/plan-trip", response_model=PlanTripResponse)
def plan_trip(req: PlanTripRequest):
    if _safe_count() == 0:
        raise HTTPException(
            status_code=400,
            detail="No embeddings found. Run /scrape -> /upload-data -> /create-embeddings first.",
        )
    result = pipeline.plan_trip(
        days=req.days,
        interests=req.interests,
        budget_level=req.budget_level,
        travelers=req.travelers or 2,
        regions=req.regions,
    )
    return PlanTripResponse(**result)
