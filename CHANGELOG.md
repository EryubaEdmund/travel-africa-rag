# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/).

---

## [2.1.2] — 2026-07-25

### Added

- `visuals/` directory with reference screenshots (`backend.png`,
  `frontend.png`) for the README's new Visuals section.

### Changed

- README overhaul: added badges, a Visuals section, corrected the
  Configuration table (`OVERPASS_URL` -> `OVERPASS_URLS`), filled in
  missing Version History rows (v2.0.1, v2.1.0, v2.1.1), and updated
  Known Limitations to reflect that Overpass -- unlike Geoapify -- has
  been validated against real traffic and hardened accordingly.

---

## [2.1.1] — 2026-07-23

### Fixed

- **Frontend visual bug reported in real-world use**: a v2.1.0 user
  screenshot showed a visual inconsistent with the intended design and
  not reproducible in this project's own headless-Chromium testing.
  Root-caused to architectural fragility rather than a single reproducible
  bug: the hero's signature element was a separately absolutely-positioned
  SVG (`.horizon`) layered over a gradient background, plus an external
  Google Fonts dependency that some browsers/privacy settings block outright.
  Rebuilt rather than patched:
  - The hero's horizon silhouette is now cut directly into the hero's own
    box via `clip-path`, eliminating the extra floating element category
    of bug entirely.
  - Removed the Google Fonts CDN dependency. Type is now a **system-font
    stack only** (serif/sans/mono), so there's no external request that
    can fail, get blocked, or flash unstyled text.
- **Port collision in setup instructions**: the README told readers to
  serve the frontend on port 8000 -- the same default port the FastAPI
  backend (`uvicorn app.main:app`) uses. Changed the documented frontend
  port to 5500 with an explicit warning against reusing 8000.

---

## [2.1.0] — 2026-07-19

### Added

- **Frontend template** in `frontend/` (`templates/index.html` +
  `static/css/styles.css`), fulfilling the project's required
  template structure and every specified UI element: logo/title, hero
  with headline + subtitle, prompt input box, 6 quick-action buttons,
  destination visuals (interactive location chips), currency selector,
  language selector, hotel recommendation cards with source links, a
  loading state, and inline error handling.
- Design concept: a dawn-to-dusk color arc (indigo night -> savanna gold
  -> coast teal) with an acacia-horizon SVG as the page's signature element.
  Type system: Fraunces (display), Work Sans (body), IBM Plex Mono (data/citations).
- Frontend wires directly to `POST /ask`, rendering `answer` into an
  answer card and `sources` into a hotel-card grid with clickable
  source links where `source_url` is a real URL.

### Notes

- Currency and language selectors are intentionally display-only: `/ask`
  doesn't return per-hotel pricing to convert, and interface copy is
  English-only for now. Documented in the README rather than faking
  functionality the backend can't back up.

---

## [2.0.1] — 2026-07-18

### Fixed

- **Overpass 429 (Too Many Requests) / 504 (Gateway Timeout) errors** seen
  in real runs against dense locations (Nairobi, Diani, Nakuru) and under
  general load on the shared public instance. `scrape_overpass()` now
  retries each request with exponential backoff (honoring a `Retry-After`
  header when the server sends one) and fails over across a rotation of
  Overpass mirrors (`OVERPASS_URLS`: overpass-api.de -> kumi.systems ->
  lz4.overpass-api.de) before giving up on a location.
- **ChromaDB telemetry crash noise** (`Failed to send telemetry event
ClientStartEvent: capture() takes 1 positional argument but 3 were
given`) caused by a version mismatch between chromadb's bundled
  telemetry call and the installed posthog package. Anonymized telemetry
  is now disabled outright in `PersistentClient` construction.

### Added

- Config: `OVERPASS_URLS` (replaces single `OVERPASS_URL`),
  `OVERPASS_MAX_RETRIES_PER_ENDPOINT`, `OVERPASS_BACKOFF_BASE_SECONDS`.

---

## [2.0.0] — 2026-07-17

### Added

- **Live hotel data collection via the OpenStreetMap Overpass API**
  (`scrape_overpass` / `scrape_all_overpass`) — free, no API key, queries
  real `tourism=hotel|guest_house|motel|hostel` points of interest within
  a radius of each location's coordinates (new `LOCATION_COORDS` table
  covering all 16 required locations). This is a genuine public API, not
  HTML scraping, so `robots.txt` restrictions on crawlers don't apply.
  Every returned record's `source_url` points to the actual OSM node/way.
- **Optional second live source via the Geoapify Places API**
  (`scrape_geoapify` / `scrape_all_geoapify`) — `accommodation.hotel`
  category, free tier. Gated behind `GEOAPIFY_API_KEY`; automatically and
  silently skipped if the key isn't configured, so it's safe to include
  in the default source list unconditionally.
- New config settings: `OVERPASS_URL`, `OVERPASS_RADIUS_METERS`,
  `OVERPASS_DELAY_SECONDS`, `GEOAPIFY_API_KEY`, `GEOAPIFY_URL`,
  `GEOAPIFY_RADIUS_METERS`, `GEOAPIFY_LIMIT`, `GEOAPIFY_DELAY_SECONDS`.

### Changed

- **`run_scrape()`'s default source list changed from `["wikivoyage"]` to
  `["overpass", "geoapify"]`.** Live scraping is now attempted first, with
  automatic fallback to the curated seed dataset (`REAL_HOTELS` +
  placeholders) if the live sources return nothing.
- `scripts/build_pipeline.py` now defaults to the live sources as well.

### Fixed / Investigated

- Confirmed Wikimedia's `robots.txt` disallows generic bots from crawling
  `en.wikivoyage.org`. `scrape_wikivoyage()` is **no longer in the default
  source list** — it's kept in the codebase for reference only, clearly
  documented as non-functional for an ordinary scraper under current
  Wikimedia policy.

---

## [1.1.0] — 2026-07-15

### Added

- `REAL_HOTELS` — **18 genuine, manually-researched hotels** (6 each) for
  **Nairobi**, **Diani**, and **Maasai Mara**, sourced from public travel
  sites (Tripadvisor, Booking.com, Kayak, Kenya safari guides). Real
  names, real general category/positioning, indicative price bands.
  `rating` intentionally left `null` rather than inventing an unverified
  number per hotel.
- `load_real_hotels()` to load just the curated real records independently
  of the placeholder generator.

### Changed

- Split the seed dataset generator into two clearly separated parts:
  `load_real_hotels()` (genuine data) and `generate_placeholder_hotels()`
  (synthetic filler for the remaining locations). Placeholder records are
  now explicitly prefixed `[PLACEHOLDER]` in their name and carry
  `source_url: "placeholder://not-a-real-source-replace-me"`, so they can
  never be mistaken for real listings again.

### Fixed

- **v1.0.0's seed dataset contained zero real hotels** — every record was
  a templated placeholder like `"Nairobi Budget Hotel 1"`. This release
  addresses that directly for three key locations; the remaining 13
  locations still used placeholders until v2.0.0 added live scraping.

---

## [1.0.0] — 2026-07-13

### Added

- Initial release of the full layered RAG pipeline: scraping → cleaning →
  enrichment → embeddings → vector store → RAG.
- FastAPI backend with all 8 required endpoints (`/`, `/scrape`,
  `/upload-data`, `/create-embeddings`, `/ask`, `/hotels`,
  `/hotels/{location}`, `/plan-trip`).
- `app/cleaning/normalize.py` — full cleaning/normalization layer (missing
  names, duplicates, invalid prices, inconsistent locations, ratings,
  amenities).
- `app/enrichment/enrich.py` — free geocoding (Nominatim), category
  inference, nearby-attractions lookup, optional FX conversion.
- `app/embeddings/embedder.py` — local `sentence-transformers` embeddings,
  no API key required.
- `app/vectorstore/store.py` — ChromaDB-backed vector store.
- `app/rag/pipeline.py` — retrieval + pluggable LLM answer generation
  (Groq → OpenAI → local fallback) + trip planning.
- `scrape_wikivoyage()` — HTML scraper for Wikivoyage "Sleep" sections
  (not yet confirmed against Wikimedia's robots.txt at this stage).

### Known limitation at this version

- **Hotel data was entirely synthetic.** `generate_seed_dataset()`
  produced only templated placeholder records (e.g. `"Diani Mid-Range
Hotel 2"`) across all 16 required locations — no real hotel names,
  addresses, or prices anywhere in the dataset. This was sufficient to
  exercise the pipeline end-to-end (cleaning, enrichment, embeddings,
  retrieval, RAG) but not representative of real-world data. Addressed
  incrementally in v1.1.0 (real hotels for 3 key locations) and v2.0.0
  (live scraping for all locations).

[2.0.0]: https://github.com/<your-org>/<your-repo>/compare/v1.1.0...v2.0.0
[1.1.0]: https://github.com/<your-org>/<your-repo>/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/<your-org>/<your-repo>/releases/tag/v1.0.0
