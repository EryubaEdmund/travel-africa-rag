# Travel Africa: Kenya Hotel Discovery and Trip Planning RAG Assistant

A FastAPI backend that helps travelers discover hotels and plan trips across
Kenya and East Africa, powered by a fully layered RAG pipeline.

## What's new in this version

The seed dataset's hotel names were previously 100% synthetic placeholders
(e.g. "Diani Mid-Range Hotel 2"). This version replaces that with 18
**real, manually-researched hotels** for Nairobi, Diani, and Maasai Mara
(see `REAL_HOTELS` in `app/scraping/scraper.py`). The remaining 13
locations still use clearly-labeled `[PLACEHOLDER]` records pending
further research or live scraping.

## Architecture -- layered pipeline

```
 Scraping -> Cleaning -> Enrichment -> Embeddings -> Vector Store -> RAG
```

1. **Scraping** (`app/scraping/scraper.py`) -- collects raw hotel data.
2. **Cleaning** (`app/cleaning/normalize.py`) -- dedupes, fixes prices/ratings, standardizes locations.
3. **Enrichment** (`app/enrichment/enrich.py`) -- adds category, nearby attractions, geocoding.
4. **Embeddings** (`app/embeddings/embedder.py`) -- converts records to text and vectors.
5. **Vector store** (`app/vectorstore/store.py`) -- ChromaDB, persisted to disk.
6. **RAG** (`app/rag/pipeline.py`) -- retrieval + LLM answer generation + trip planning.

## Data sources

- `REAL_HOTELS` -- 18 genuine, manually-researched hotels for Nairobi,
  Diani, and Maasai Mara.
- `generate_placeholder_hotels()` -- clearly-labeled synthetic records for
  the remaining 13 required locations.
- Wikivoyage "Sleep" sections (CC-BY-SA) -- available but not yet the
  default source.

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Running

```bash
python scripts/build_pipeline.py
uvicorn app.main:app --reload
```

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Health check |
| POST | `/scrape` | Run scraping/collection layer |
| POST | `/upload-data` | Clean and structure hotel data |
| POST | `/create-embeddings` | Embed cleaned records into ChromaDB |
| POST | `/ask` | Ask a travel question |
| GET | `/hotels` | List all indexed hotels |
| GET | `/hotels/{location}` | Hotels for one location |
| POST | `/plan-trip` | Generate a multi-day itinerary |
