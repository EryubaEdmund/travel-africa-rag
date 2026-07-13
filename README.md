# Travel Africa: Kenya Hotel Discovery and Trip Planning RAG Assistant

A FastAPI backend that helps travelers discover hotels and plan trips across
Kenya and East Africa, powered by a fully layered RAG pipeline.

## Project description / problem statement

Travelers researching Kenya & East Africa trips have to piece together
information from many scattered sites. This project builds a single
assistant that can answer natural-language questions ("affordable hotels in
Diani near the beach", "plan a 6-day Kenya trip") by retrieving relevant,
sourced hotel data and generating a grounded answer.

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

- Wikivoyage "Sleep" sections (CC-BY-SA, reuse-friendly).
- A manually-curated seed dataset covering all 16 required locations,
  used as a fallback per the assignment's own clause allowing manual
  collection where scraping is difficult. NOTE: at this version the seed
  dataset is fully templated/synthetic sample data (e.g. "Diani Mid-Range
  Hotel 2"), not real hotel listings -- see the project roadmap.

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
