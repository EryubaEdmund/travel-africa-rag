# 🌍 Travel Africa — Kenya Hotel Discovery & Trip Planning RAG Assistant

A FastAPI backend that helps travelers discover hotels and plan trips across
Kenya and East Africa, powered by a fully layered Retrieval-Augmented
Generation (RAG) pipeline — from data collection to a sourced, natural-language
answer.

> **Version:** 2.1.0 · See [CHANGELOG.md](CHANGELOG.md) for the full version
> history, including how this project evolved from a manually curated seed
> dataset to a live, API-driven scraping pipeline.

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
| 6   | RAG          | `app/rag/pipeline.py`        | Retrieval + LLM answer generation + trip planning          |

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
├── scripts/
│   ├── build_pipeline.py        # Run the whole pipeline from the CLI
│   └── publish_github_releases.sh
├── frontend/
│   ├── templates/
│   │   └── index.html           # Hero, prompt box, quick actions, results
│   └── static/css/
│       └── styles.css           # "A day across the Rift Valley" design system
├── .github/release-notes/       # Drafted GitHub Release bodies per tag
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

| Source                                              | Type          | Key required?   | Default? | Notes                                                                                                      |
| --------------------------------------------------- | ------------- | --------------- | -------- | ---------------------------------------------------------------------------------------------------------- |
| **OpenStreetMap Overpass API**                      | Live API      | No              | Yes      | Real, named `tourism=hotel\|guest_house\|motel\|hostel` POIs within a radius of each location              |
| **Geoapify Places API**                             | Live API      | Yes (free tier) | Optional | `accommodation.hotel` category; auto-skipped if no key set                                                 |
| **Manually researched real hotels** (`REAL_HOTELS`) | Curated       | No              | Yes      | 18 genuine hotels for Nairobi, Diani, Maasai Mara, hand-researched from public travel sites                |
| **Placeholder generator**                           | Synthetic     | No              | Fallback | Clearly labeled `[PLACEHOLDER]` records for locations not yet covered by real research or live API results |
| **Wikivoyage** (`scrape_wikivoyage`)                | HTML scraping | No              | Disabled | Kept for reference only — Wikimedia's robots.txt blocks generic bots                                       |

`run_scrape(source_keys=["overpass", "geoapify"])` tries live sources first
and automatically falls back to the curated seed dataset if nothing is
returned (e.g. no network, sparse OSM coverage for a location).

See [CHANGELOG.md](CHANGELOG.md) for how this evolved — the first version
of this project shipped with **only** the manually curated seed dataset;
live scraping was added in a later release.

---

## Data Cleaning

`app/cleaning/normalize.py` handles every case called out in the assignment brief:

| Issue                  | Handling                                                       |
| ---------------------- | -------------------------------------------------------------- |
| Missing hotel names    | Record dropped (unsalvageable)                                 |
| Duplicates             | `hotel_id` = hash of name+location; the richer record wins     |
| Invalid/missing prices | Regex-extracted from free text into a min/max pair             |
| Inconsistent locations | Alias map → canonical location names                           |
| Missing descriptions   | Auto-generated placeholder from name + location                |
| Empty amenities        | Comma/semicolon split + title-case, with a default fallback    |
| Incorrect ratings      | Rescaled from 0–10 / 0–100 scales; out-of-range values dropped |
| Unstructured text      | Whitespace normalization throughout                            |

---

## RAG Pipeline

- **Chunking** — each hotel becomes one text block (`hotel_to_text`); a
  generic line-based chunker (`chunk_text`) guards against unusually long
  descriptions.
- **Embeddings** — `sentence-transformers/all-MiniLM-L6-v2`, free, local, no API key.
- **Vector DB** — ChromaDB, persisted under `data/chroma_store/`, cosine
  similarity, with metadata filtering (e.g. by location).
- **Answer generation** — pluggable LLM provider chain:
  1. **Groq** (`GROQ_API_KEY`) — free tier, OpenAI-compatible endpoint.
  2. **OpenAI** (`OPENAI_API_KEY`) — optional alternative.
  3. **Local fallback** — if no key is set, a deterministic, template-based
     summarizer builds the answer directly from retrieved records, so
     `/ask` and `/plan-trip` work with **zero configured API keys**.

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
| LLM               | Groq or OpenAI chat completions (optional, via env var)                                   |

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
cp .env.example .env   # fill in optional keys — everything works without them
```

---

## Configuration

All configuration is environment-variable driven (`app/config.py`, `.env.example`).
**Every value is optional** — the app runs with zero keys configured.

| Variable               | Purpose                                            | Required?                            |
| ---------------------- | -------------------------------------------------- | ------------------------------------ |
| `GROQ_API_KEY`         | LLM answer generation (free tier)                  | No — falls back to local summarizer  |
| `OPENAI_API_KEY`       | Alternative LLM provider                           | No                                   |
| `GEOAPIFY_API_KEY`     | Optional second live hotel data source             | No — source auto-skipped if unset    |
| `EMBEDDING_MODEL`      | Sentence-transformers model name                   | No — sensible default                |
| `CHROMA_PERSIST_DIR`   | Where the vector DB is stored on disk              | No — defaults to `data/chroma_store` |
| `OVERPASS_URL`         | Overpass API endpoint                              | No — public instance by default      |
| `NOMINATIM_USER_AGENT` | Required by OSM's usage policy for geocoding       | Recommended — set a real contact     |
| `SCRAPER_USER_AGENT`   | Identifies this project to the sites/APIs it calls | Recommended                          |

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

Interactive API docs: **http://localhost:8000/docs**

---

## Running the Frontend Template

A ready-to-use frontend ships in `frontend/`, built on the required
`templates/index.html` + `static/css/styles.css` structure, with every
element the brief calls for: hero, prompt box, quick-action buttons,
destination chips, currency/language selectors, hotel result cards with
source links, a loading state, and inline error handling.

**Design concept — "A day across the Rift Valley":** the page reads
top-to-bottom as a single day, from a dawn-toned hero (indigo night
bleeding into savanna gold, with a hand-drawn acacia horizon as the one
signature flourish) through a midday results section into a dusk-toned
destination strip. Palette: Rift Valley indigo `#14213D`, savanna gold
`#E8A33D`, coast teal `#1F6F6B`, foliage olive `#7C8A54`, parchment ivory
`#F6F1E4`. Type: **Fraunces** (display), **Work Sans** (body), **IBM Plex
Mono** (data/citations) — loaded from Google Fonts via CDN, no build step.

```bash
cd frontend
python3 -m http.server 8000
# open http://localhost:8000/templates/
```

It talks to this backend's `/ask` endpoint out of the box (assumes
`http://localhost:8000` for the API — override by setting
`window.TRAVEL_AFRICA_API_BASE` before the page's script runs if your API
lives elsewhere). CORS is open by default in `app/main.py` for local dev.

```js
const response = await fetch(`${API_BASE}/ask`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ question, top_k: 5 }),
});
const data = await response.json();
// data.answer, data.sources -> rendered into the answer card + hotel grid
```

Notes on scope: the currency and language selectors are present as
required UI elements, but are intentionally **display-only** — the
`/ask` response doesn't carry per-hotel pricing to convert, and the
interface copy is English-only for now, so neither selector fabricates
functionality it can't back up honestly.

---

## API Reference

| Method | Path                 | Purpose                                                              |
| ------ | -------------------- | -------------------------------------------------------------------- |
| `GET`  | `/`                  | Health check + indexed hotel count                                   |
| `POST` | `/scrape`            | Run the scraping/collection layer                                    |
| `POST` | `/upload-data`       | Upload CSV/JSON, or clean the last scrape → `data/hotels_clean.json` |
| `POST` | `/create-embeddings` | Embed cleaned records into ChromaDB                                  |
| `POST` | `/ask`               | Ask a travel question, get an answer + sources                       |
| `GET`  | `/hotels`            | List all indexed hotels                                              |
| `GET`  | `/hotels/{location}` | Hotels for one location                                              |
| `POST` | `/plan-trip`         | Generate a multi-day itinerary                                       |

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
- Live data is pulled from genuine public **APIs** (Overpass, Geoapify)
  designed for programmatic access, rather than scraping HTML pages that
  disallow it.
- `robots.txt` is still checked (`is_allowed()`) for the reference HTML
  scraper — which is exactly why it's disabled by default (Wikimedia
  blocks generic bots).
- Descriptive `User-Agent` sent on every request.
- All requests throttled (`OVERPASS_DELAY_SECONDS`, `GEOAPIFY_DELAY_SECONDS`,
  Nominatim rate-limited to 1 req/sec).
- `source_url` stored on every record.
- No private/personal data collected.
- All scraped data passes through the cleaning/validation layer before use.

---

## Version History

This project deliberately evolved in stages — see **[CHANGELOG.md](CHANGELOG.md)**
for full details, and the repo's git tags for the actual commits:

| Version  | Highlights                                                                                                                                                                                                                           |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `v1.0.0` | Initial release — full pipeline, but hotel data was a **fully synthetic, templated seed dataset only** (no real hotel names)                                                                                                         |
| `v1.1.0` | Replaced synthetic names with **18 real, manually-researched hotels** for Nairobi, Diani, and Maasai Mara                                                                                                                            |
| `v2.0.0` | Added **live scraping** via the OpenStreetMap Overpass API (default, free, keyless) and Geoapify Places API (optional); demoted the Wikivoyage scraper to reference-only after confirming Wikimedia's robots.txt blocks generic bots |

```bash
git log --oneline --decorate
git tag           # v1.0.0, v1.1.0, v2.0.0
```

Draft GitHub Release notes for each tag are in
[`.github/release-notes/`](.github/release-notes/), ready to paste into
the Releases page or publish automatically with
`scripts/publish_github_releases.sh` (see that folder's README for both
options).

---

## Known Limitations & Roadmap

- `scrape_overpass`/`scrape_geoapify` were built against Overpass's and
  Geoapify's documented response shapes but not validated against a live
  server in the build environment (no outbound network there) — spot-check
  a few real responses before relying on this in production.
- OSM/Overpass coverage of named hotels varies a lot by location — dense in
  Nairobi/Mombasa, thinner for smaller towns.
- Only Nairobi, Diani, and Maasai Mara have hand-researched `REAL_HOTELS`
  entries; other locations depend on live API coverage or fall back to
  `[PLACEHOLDER]` synthetic records.
- No auth/rate-limiting on the API itself — add before deploying publicly.
- `/plan-trip` uses simple theme→location heuristics; a future version
  could use the LLM itself to sequence days based on geography/travel time.

---

## Evaluation Criteria Mapping

| Area                                 | Marks | Where addressed                                                    |
| ------------------------------------ | ----- | ------------------------------------------------------------------ |
| Data scraping and data quality       | 20    | `app/scraping/scraper.py` — live APIs + curated real hotels        |
| Data cleaning and structuring        | 15    | `app/cleaning/normalize.py`                                        |
| RAG implementation                   | 25    | `app/embeddings/`, `app/vectorstore/`, `app/rag/pipeline.py`       |
| FastAPI backend                      | 15    | `app/main.py` — all 8 required endpoints                           |
| UI implementation using the template | 15    | `frontend/templates/index.html` + `frontend/static/css/styles.css` |
| Documentation and presentation       | 10    | This README + `CHANGELOG.md`                                       |

---

## License

Educational project — adapt freely for coursework. Verify licensing/ToS of
any third-party data source before using this beyond a practical educational project.
