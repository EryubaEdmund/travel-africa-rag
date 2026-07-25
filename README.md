# 🌍 Travel Africa — Kenya Hotel Discovery & Trip Planning RAG Assistant

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-Educational-lightgrey)](#license)

A FastAPI backend that helps travelers discover hotels and plan trips across
Kenya and East Africa, powered by a fully layered Retrieval-Augmented
Generation (RAG) pipeline — from data collection to a sourced, natural-language
answer.

> **Latest release:** `v2.1.2` — see [CHANGELOG.md](CHANGELOG.md) and the
> repository's [tags](../../tags) for the complete version history,
> including how this project evolved from a manually curated seed dataset
> to a live, API-driven scraping pipeline.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Project Structure](#project-structure)
- [Data Sources](#data-sources)
- [Data Cleaning](#data-cleaning)
- [RAG Pipeline](#rag-pipeline)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Running the Backend](#running-the-backend)
- [Running the Frontend Template](#running-the-frontend-template)
- [API Reference](#api-reference)
- [Ethical Scraping Guidelines](#ethical-scraping-guidelines)
- [Version History](#version-history)
- [Known Limitations & Roadmap](#known-limitations--roadmap)
- [Evaluation Criteria Mapping](#evaluation-criteria-mapping)
- [Visuals](#visuals)
- [License](#license)

---

## Overview

Travelers researching Kenya & East Africa trips have to piece together
information from many scattered sites. **Travel Africa** answers
natural-language questions by
retrieving relevant, sourced hotel data and generating a grounded answer,
rather than an LLM guessing from general knowledge.

The assistant helps with:

- 🏨 Hotel discovery by location, budget, and category
- 🗺️ Multi-day trip planning across safari, coast, and culture themes
- 💬 Natural-language Q&A with cited sources for every recommendation

---

## Architecture

The backend is organized as a strict, independently-runnable pipeline —
each layer has one job and can be re-run on its own:

```
┌───────────┐   ┌───────────┐   ┌────────────┐   ┌────────────┐   ┌──────────────┐   ┌─────────┐
│ Scraping  │ → │ Cleaning  │ → │ Enrichment │ → │ Embeddings │ → │ Vector Store │ → │   RAG   │
│           │   │           │   │            │   │            │   │              │   │         │
└───────────┘   └───────────┘   └────────────┘   └────────────┘   └──────────────┘   └─────────┘
 app/scraping    app/cleaning    app/enrichment    app/embeddings   app/vectorstore     app/rag
```

| #   | Layer        | Module                       | Responsibility                                             |
| --- | ------------ | ---------------------------- | ---------------------------------------------------------- |
| 1   | Scraping     | `app/scraping/scraper.py`    | Collects raw hotel data from live APIs and curated sources |
| 2   | Cleaning     | `app/cleaning/normalize.py`  | Dedupes, fixes prices/ratings, standardizes locations      |
| 3   | Enrichment   | `app/enrichment/enrich.py`   | Adds category, nearby attractions, geocoding               |
| 4   | Embeddings   | `app/embeddings/embedder.py` | Converts records to text and vectors                       |
| 5   | Vector Store | `app/vectorstore/store.py`   | ChromaDB, persisted to disk, metadata filtering            |
| 6   | RAG          | `app/rag/pipeline.py`        | Retrieval, LLM answer generation, and trip planning        |

Each layer is exposed independently via a matching FastAPI endpoint, so you
can re-scrape without re-embedding, or re-embed after manually editing the
cleaned dataset.

---

## Features

- 🔎 **Semantic search** over hotel data using local embeddings (no API key required)
- 🌐 **Live data collection** from real, free, keyless/low-key public APIs — not fragile HTML scraping of sites that disallow it
- 🧹 **Robust cleaning** — handles missing names, duplicates, invalid prices, inconsistent locations, and more
- 📍 **Geo-enrichment** — free geocoding, category inference, nearby-attraction lookups
- 🤖 **Pluggable LLM answer generation** — works fully offline with zero API keys via a deterministic local fallback, or upgrades automatically to Groq/OpenAI if configured
- 🗓️ **Trip planner** — generates multi-day itineraries themed around safari, coast, and culture
- 📚 **Source-cited answers** — every hotel recommendation links back to where the data came from

---

## Project Structure

```
travel_africa_rag/
├── app/
│   ├── main.py                 # FastAPI app — all 8 endpoints
│   ├── config.py                # Central config, all env-var driven
│   ├── models/
│   │   └── schemas.py           # Pydantic request/response models
│   ├── scraping/
│   │   └── scraper.py           # Layer 1 — Overpass, Geoapify, real hotels, seed data
│   ├── cleaning/
│   │   └── normalize.py         # Layer 2 — cleaning & normalization
│   ├── enrichment/
│   │   └── enrich.py            # Layer 3 — geocoding, categories, attractions
│   ├── embeddings/
│   │   └── embedder.py          # Layer 4 — text chunking & embeddings
│   ├── vectorstore/
│   │   └── store.py             # Layer 5 — ChromaDB wrapper
│   └── rag/
│       └── pipeline.py          # Layer 6 — retrieval, LLM answers, trip planning
├── data/
│   ├── hotels_seed.json         # Curated fallback dataset (real + placeholder)
│   └── hotels_clean.json        # Cleaned/enriched dataset ready for embedding
├── frontend/
│   ├── templates/
│   │   └── index.html           # Hero, prompt box, quick actions, results
│   └── static/css/
│       └── styles.css           # "A day across the Rift Valley" design system
├── scripts/
│   ├── build_pipeline.py        # Run the whole pipeline from the CLI
│   └── publish_github_releases.sh
├── visuals/
│   ├── backend.png              # API docs / backend in action
│   └── frontend.png             # Frontend template in the browser
├── .github/
│   └── release-notes/           # Drafted GitHub Release bodies per tag
├── requirements.txt
├── .env.example
├── CHANGELOG.md
└── README.md
```

---

## Data Sources

Most commercial booking sites (Booking.com, TripAdvisor, Expedia, ...)
disallow automated scraping in their robots.txt/ToS. Scraping them would
violate this project's own ethical-scraping rules, so live data comes from
genuine public **APIs** instead — `robots.txt` governs crawlers, not API
endpoints built for programmatic access.

| Source                                     | Type          | Key required?   | Default? | Notes                                                                                                      |
| ------------------------------------------ | ------------- | --------------- | -------- | ---------------------------------------------------------------------------------------------------------- |
| OpenStreetMap Overpass API                 | Live API      | No              | Yes      | Real, named `tourism=hotel\|guest_house\|motel\|hostel` POIs within a radius of each location              |
| Geoapify Places API                        | Live API      | Yes (free tier) | Optional | `accommodation.hotel` category; automatically skipped if no key is set                                     |
| Manually researched hotels (`REAL_HOTELS`) | Curated       | No              | Yes      | 18 genuine hotels for Nairobi, Diani, and Maasai Mara, hand-researched from public travel sites            |
| Placeholder generator                      | Synthetic     | No              | Fallback | Clearly labeled `[PLACEHOLDER]` records for locations not yet covered by real research or live API results |
| Wikivoyage (`scrape_wikivoyage`)           | HTML scraping | No              | Disabled | Retained for reference only — Wikimedia's `robots.txt` blocks generic bots                                 |

`run_scrape(source_keys=["overpass", "geoapify"])` tries live sources first
and automatically falls back to the curated seed dataset if nothing is
returned (e.g. no network, sparse OSM coverage for a location).

See [CHANGELOG.md](CHANGELOG.md) for the full evolution of this layer —
the first release shipped with only the manually curated seed dataset;
live scraping, and later retry/failover hardening, were added in
subsequent releases.

---

## Data Cleaning

`app/cleaning/normalize.py` handles every case called out in the project brief:

| Issue                  | Handling                                                            |
| ---------------------- | ------------------------------------------------------------------- |
| Missing hotel names    | Record dropped (unsalvageable)                                      |
| Duplicates             | `hotel_id` = hash of name + location; the more complete record wins |
| Invalid/missing prices | Regex-extracted from free text into a min/max pair                  |
| Inconsistent locations | Alias map normalizes to canonical location names                    |
| Missing descriptions   | Auto-generated placeholder from name and location                   |
| Empty amenities        | Comma/semicolon split and title-cased, with a default fallback      |
| Incorrect ratings      | Rescaled from 0–10 / 0–100 scales; out-of-range values dropped      |
| Unstructured text      | Whitespace normalized throughout                                    |

---

## RAG Pipeline

- **Chunking** — each hotel becomes one text block (`hotel_to_text`); a generic line-based chunker (`chunk_text`) guards against unusually long descriptions.
- **Embeddings** — `sentence-transformers/all-MiniLM-L6-v2`, local and free, no API key required.
- **Vector store** — ChromaDB, persisted under `data/chroma_store/`, cosine similarity, with metadata filtering (e.g. by location).
- **Answer generation** — a pluggable LLM provider chain:
  1. **Groq** (`GROQ_API_KEY`) — free tier, OpenAI-compatible endpoint.
  2. **OpenAI** (`OPENAI_API_KEY`) — optional alternative.
  3. **Local fallback** — with no key configured, a deterministic, template-based summarizer builds the answer directly from retrieved records, so `/ask` and `/plan-trip` remain fully functional with zero API keys.

---

## Tech Stack

| Layer             | Choice                                                                                    |
| ----------------- | ----------------------------------------------------------------------------------------- |
| Backend framework | FastAPI, Uvicorn, Pydantic                                                                |
| Scraping / HTTP   | Requests, BeautifulSoup4, `urllib.robotparser`                                            |
| Live hotel data   | OpenStreetMap Overpass API (free, keyless), Geoapify Places API (free tier, optional key) |
| Data handling     | Pandas, JSON                                                                              |
| Embeddings        | sentence-transformers (local, free)                                                       |
| Vector database   | ChromaDB                                                                                  |
| Enrichment        | OpenStreetMap Nominatim (geocoding), exchangerate.host (FX) — both free, keyless          |
| LLM               | Groq or OpenAI chat completions (optional, via environment variable)                      |

---

## Getting Started

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
git clone <your-fork-url> travel_africa_rag
cd travel_africa_rag
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # all values are optional — the app runs with zero keys configured
```

---

## Configuration

All configuration is environment-variable driven (`app/config.py`,
`.env.example`). Every value is optional; the application runs correctly
with no keys configured at all.

| Variable               | Purpose                                                                  | Required?                                     |
| ---------------------- | ------------------------------------------------------------------------ | --------------------------------------------- |
| `GROQ_API_KEY`         | LLM answer generation (free tier)                                        | No — falls back to a local summarizer         |
| `OPENAI_API_KEY`       | Alternative LLM provider                                                 | No                                            |
| `GEOAPIFY_API_KEY`     | Optional second live hotel data source                                   | No — source is skipped automatically if unset |
| `EMBEDDING_MODEL`      | Sentence-transformers model name                                         | No — sensible default provided                |
| `CHROMA_PERSIST_DIR`   | Vector database location on disk                                         | No — defaults to `data/chroma_store`          |
| `OVERPASS_URLS`        | Comma-separated Overpass API mirrors, tried in order with retry/failover | No — public mirrors configured by default     |
| `NOMINATIM_USER_AGENT` | Required by OpenStreetMap's usage policy for geocoding requests          | Recommended — set a real contact              |
| `SCRAPER_USER_AGENT`   | Identifies this project to the sites/APIs it calls                       | Recommended                                   |

---

## Running the Backend

**Option A — build the pipeline once from the CLI, then serve:**

```bash
python scripts/build_pipeline.py
uvicorn app.main:app --reload
```

**Option B — drive it entirely through the API:**

```bash
uvicorn app.main:app --reload

# 1. Scrape / collect
curl -X POST http://localhost:8000/scrape \
  -H "Content-Type: application/json" \
  -d '{"sources": ["overpass", "geoapify"]}'

# 2. Clean & structure
curl -X POST http://localhost:8000/upload-data

# 3. Build embeddings
curl -X POST http://localhost:8000/create-embeddings

# 4. Ask a question
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Affordable hotels in Diani for a couple"}'
```

Interactive API documentation: **http://localhost:8000/docs**

---

## Running the Frontend Template

A ready-to-use frontend ships in `frontend/`, built on the
`templates/index.html` + `static/css/styles.css` structure, with every
element the brief calls for: hero section, prompt box, quick-action
buttons, destination chips, currency/language selectors, hotel result
cards with source links, a loading state, and inline error handling.

```bash
cd frontend
python3 -m http.server 5500
# open http://localhost:5500/templates/
```

> **Port note:** avoid serving the frontend on port 8000 — that's the
> backend's own default port (`uvicorn app.main:app`). Running both on
> the same port means one fails to bind. Any free port works for the
> frontend; the example above uses 5500.

The frontend talks to the backend's `/ask` endpoint out of the box,
assuming `http://localhost:8000`. Override this by setting
`window.TRAVEL_AFRICA_API_BASE` before the page's script runs if the API
is hosted elsewhere. CORS is open by default in `app/main.py` for local
development.

```js
const response = await fetch(`${API_BASE}/ask`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ question, top_k: 5 }),
});
const data = await response.json();
// data.answer, data.sources -> rendered into the answer card and hotel grid
```

**Scope note:** the currency and language selectors are present as
required UI elements but are intentionally display-only — the `/ask`
response doesn't carry per-hotel pricing to convert, and interface copy
is English-only for now. Neither selector fabricates functionality the
backend can't back up.

---

## API Reference

| Method | Path                 | Purpose                                                                 |
| ------ | -------------------- | ----------------------------------------------------------------------- |
| `GET`  | `/`                  | Health check and indexed hotel count                                    |
| `POST` | `/scrape`            | Run the scraping/collection layer                                       |
| `POST` | `/upload-data`       | Upload CSV/JSON, or clean the last scrape into `data/hotels_clean.json` |
| `POST` | `/create-embeddings` | Embed cleaned records into ChromaDB                                     |
| `POST` | `/ask`               | Ask a travel question; returns an answer with sources                   |
| `GET`  | `/hotels`            | List all indexed hotels                                                 |
| `GET`  | `/hotels/{location}` | List hotels for a specific location                                     |
| `POST` | `/plan-trip`         | Generate a multi-day itinerary                                          |

<details>
<summary><strong>Example: POST /ask</strong></summary>

**Request**

```json
{ "question": "Recommend affordable hotels in Diani for a couple." }
```

**Response**

```json
{
  "answer": "Here are some affordable hotels in Diani that may be suitable for a couple...",
  "sources": [
    {
      "hotel_name": "Eleven Pearl Boutique Hotel & Spa",
      "location": "Diani",
      "source_url": "manual-research://travel-africa-real-hotels-2026-07"
    }
  ]
}
```

</details>

---

## Ethical Scraping Guidelines

- Public data only; commercial sites that disallow scraping are not targeted.
- Live data is pulled from genuine public APIs (Overpass, Geoapify) designed for programmatic access, rather than scraping HTML pages that disallow it.
- `robots.txt` is still checked (`is_allowed()`) for the reference HTML scraper — which is precisely why it is disabled by default, since Wikimedia blocks generic bots.
- A descriptive `User-Agent` is sent on every request.
- All requests are throttled (`OVERPASS_DELAY_SECONDS`, `GEOAPIFY_DELAY_SECONDS`; Nominatim is rate-limited to 1 request/second), with retry and mirror failover on Overpass rate limits or timeouts.
- `source_url` is stored on every record.
- No private or personal data is collected.
- All scraped data passes through the cleaning and validation layer before use.

---

## Version History

This project evolved deliberately in stages — see
**[CHANGELOG.md](CHANGELOG.md)** for full details, and the repository's
git tags for the underlying commits.

| Version  | Highlights                                                                                                                                                                                                                                                               |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `v1.0.0` | Initial release — full pipeline, but hotel data was a fully synthetic, templated seed dataset (no real hotel names)                                                                                                                                                      |
| `v1.1.0` | Replaced synthetic names with 18 real, manually researched hotels for Nairobi, Diani, and Maasai Mara                                                                                                                                                                    |
| `v2.0.0` | Added live scraping via the OpenStreetMap Overpass API (default, free, keyless) and Geoapify Places API (optional); demoted the Wikivoyage scraper to reference-only after confirming Wikimedia's `robots.txt` blocks generic bots                                       |
| `v2.0.1` | Hardened Overpass scraping against real-world `429`/`504` responses with retry and backoff, plus mirror failover; disabled ChromaDB's anonymized telemetry to fix a noisy, harmless startup error                                                                        |
| `v2.1.0` | Added the frontend template (`frontend/templates/index.html` + `frontend/static/css/styles.css`), wired to `POST /ask`                                                                                                                                                   |
| `v2.1.1` | Hardened the frontend: replaced an absolutely positioned decorative SVG with a `clip-path`-based hero shape, removed the external Google Fonts dependency in favor of a system-font stack, and fixed a port collision between the frontend and backend in the setup docs |
| `v2.1.2` | Documentation and asset pass: added a `visuals/` directory with reference screenshots, corrected the Configuration table (`OVERPASS_URL` → `OVERPASS_URLS`), filled in missing Version History entries, and refreshed prose throughout the README                        |

```bash
git log --oneline --decorate
git tag
```

---

## Known Limitations & Roadmap

- `scrape_geoapify` was built against Geoapify's documented response
  shape but has not yet been validated against a live server with a real
  API key — spot-check a real response before relying on it in
  production. (`scrape_overpass` _has_ been validated against live
  traffic and hardened accordingly — see `v2.0.1`.)
- OSM/Overpass coverage of named hotels varies significantly by
  location — dense in Nairobi and Mombasa, sparser in smaller towns.
- Only Nairobi, Diani, and Maasai Mara have hand-researched
  `REAL_HOTELS` entries; other locations depend on live API coverage or
  fall back to `[PLACEHOLDER]` synthetic records.
- No authentication or rate-limiting on the API itself — add before
  deploying publicly.
- `/plan-trip` uses simple theme-to-location heuristics; a future
  iteration could use the LLM itself to sequence days based on geography
  and travel time.

---

## Evaluation Criteria Mapping

| Area                                 | Marks | Where addressed                                                    |
| ------------------------------------ | ----- | ------------------------------------------------------------------ |
| Data scraping and data quality       | 20    | `app/scraping/scraper.py` — live APIs plus curated real hotels     |
| Data cleaning and structuring        | 15    | `app/cleaning/normalize.py`                                        |
| RAG implementation                   | 25    | `app/embeddings/`, `app/vectorstore/`, `app/rag/pipeline.py`       |
| FastAPI backend                      | 15    | `app/main.py` — all 8 required endpoints                           |
| UI implementation using the template | 15    | `frontend/templates/index.html` + `frontend/static/css/styles.css` |
| Documentation and presentation       | 10    | This README and `CHANGELOG.md`                                     |

---

## Visuals

**Backend** — interactive API documentation at `/docs`

![Backend API documentation](/visuals/backend.png)

**Frontend** — the Travel Africa template in the browser

![Frontend template](/visuals/frontend.png)

---

## License

Educational project — adapt freely for coursework. Verify the licensing
and terms of service of any third-party data source before using this
project beyond its original educational context.
