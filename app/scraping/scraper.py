"""
LAYER 1: SCRAPING / DATA COLLECTION

Ethical scraping rules followed here (per the assignment brief):
  - robots.txt is checked before fetching any page
  - a descriptive User-Agent is sent
  - requests are throttled with a delay
  - only publicly available pages are used
  - every record keeps its source_url
  - no private/personal data is collected

Most commercial booking platforms (Booking.com, TripAdvisor, Expedia, ...)
explicitly disallow automated scraping in their robots.txt / Terms of Service.
Scraping them would violate this project's own ethical guidelines, so this
module does NOT target those sites.

Three complementary, policy-compliant sources are provided:

1. `scrape_wikivoyage(location)` -- pulls openly-licensed (CC-BY-SA) "Sleep"
   section listings from Wikivoyage city guides, which explicitly allow
   reuse and generally welcome respectful automated access.

2. `load_real_hotels()` -- a small set of REAL, manually-researched hotels
   (actual names, looked up from public travel sites) for a handful of key
   locations: Nairobi, Diani, Maasai Mara. See REAL_HOTELS below.

3. `generate_placeholder_hotels()` -- clearly-labeled template placeholder
   records for the remaining required locations, so the dataset-size
   minimum is still met end-to-end while those locations await real
   research. Placeholder names are prefixed "[PLACEHOLDER]" and their
   source_url is "placeholder://not-a-real-source-replace-me" so they can
   never be mistaken for genuine listings.

Swap in your own scrapers for real hotel listing sites you have permission
to use (e.g. an official tourism board API, a hotel partner feed, or sites
whose robots.txt allows it) by adding functions with the same signature
and registering them in SOURCES below -- and extend REAL_HOTELS as you
research more locations.
"""
import json
import time
import urllib.robotparser as robotparser
from typing import Callable, Dict, List, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from app.config import settings

HEADERS = {"User-Agent": settings.SCRAPER_USER_AGENT}

LOCATIONS = [
    "Nairobi", "Mombasa", "Diani", "Naivasha", "Nakuru", "Maasai Mara",
    "Amboseli", "Watamu", "Malindi", "Kisumu", "Nanyuki", "Lamu",
    "Zanzibar", "Arusha", "Kampala", "Dar es Salaam",
]

PLACEHOLDER_MARKER = "[PLACEHOLDER]"

_COUNTRY_BY_LOCATION = {
    "Zanzibar": "Tanzania", "Arusha": "Tanzania", "Dar es Salaam": "Tanzania",
    "Kampala": "Uganda",
}


def is_allowed(url: str, user_agent: str = "*") -> bool:
    """Check robots.txt before fetching a URL. Fails closed (False) on error."""
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = robotparser.RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except Exception:
        return False


def polite_get(url: str) -> Optional[requests.Response]:
    """GET a URL only if robots.txt allows it, then sleep to stay polite."""
    if not is_allowed(url, settings.SCRAPER_USER_AGENT):
        print(f"[scraper] robots.txt disallows: {url}")
        return None
    try:
        resp = requests.get(url, headers=HEADERS, timeout=settings.SCRAPER_TIMEOUT_SECONDS)
        resp.raise_for_status()
        return resp
    except requests.RequestException as e:
        print(f"[scraper] request failed for {url}: {e}")
        return None
    finally:
        time.sleep(settings.SCRAPER_DELAY_SECONDS)


def scrape_wikivoyage(location: str) -> List[Dict]:
    """Scrape lodging listings from a Wikivoyage city article's "Sleep" section."""
    title = location.replace(" ", "_")
    url = f"https://en.wikivoyage.org/wiki/{title}"
    resp = polite_get(url)
    if resp is None:
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    sleep_header = None
    for header in soup.find_all(["h2", "h3"]):
        if "sleep" in header.get_text(strip=True).lower():
            sleep_header = header
            break
    if sleep_header is None:
        return []

    records = []
    for sib in sleep_header.find_all_next():
        if sib.name in ("h2", "h3"):
            break
        if sib.name == "li":
            text = sib.get_text(" ", strip=True)
            if not text:
                continue
            link = sib.find("a", href=True)
            website = ""
            if link and link["href"].startswith("http"):
                website = link["href"]
            name = text.split(".")[0].split(",")[0][:80]
            records.append({
                "hotel_name": name,
                "location": location,
                "country": _COUNTRY_BY_LOCATION.get(location, "Kenya"),
                "description": text,
                "website_url": website,
                "source_url": url,
            })
    return records


def scrape_all_wikivoyage(locations: Optional[List[str]] = None) -> List[Dict]:
    locations = locations or LOCATIONS
    all_records: List[Dict] = []
    for loc in locations:
        try:
            recs = scrape_wikivoyage(loc)
            print(f"[scraper] {loc}: {len(recs)} raw listings from Wikivoyage")
            all_records.extend(recs)
        except Exception as e:
            print(f"[scraper] error scraping {loc}: {e}")
    return all_records


# Names, general positioning (budget/mid-range/luxury) and rough nightly USD
# price bands below were looked up from public travel sites (Tripadvisor,
# Booking.com, Kayak, and Kenya-focused safari/travel guides) in July 2026.
# Descriptions are written in our own words, not copied from any source.
# `rating` is left as None rather than inventing a number we can't verify.
REAL_HOTELS: Dict[str, List[Dict]] = {
    "Nairobi": [
        {
            "hotel_name": "Fairmont The Norfolk",
            "description": "A historic colonial-era hotel in Nairobi's CBD dating to 1904, known for "
                            "its landscaped gardens, colonnaded terrace, and proximity to the National "
                            "Museum and Nairobi National Park.",
            "hotel_category": "Luxury", "min_price_usd": 250, "max_price_usd": 500,
            "amenities": ["Swimming Pool", "Spa", "Restaurant", "Bar", "Free WiFi", "Airport Shuttle"],
            "room_types": ["Deluxe Room", "Suite"],
        },
        {
            "hotel_name": "Villa Rosa Kempinski Nairobi",
            "description": "A five-star hotel in Westlands with Nairobi's largest rooftop pool, "
                            "geared toward business travelers and upscale city stays.",
            "hotel_category": "Luxury", "min_price_usd": 220, "max_price_usd": 450,
            "amenities": ["Rooftop Pool", "Spa", "Gym", "Conference Rooms", "Free WiFi"],
            "room_types": ["Deluxe Room", "Suite", "Executive Room"],
        },
        {
            "hotel_name": "Sarova Stanley",
            "description": "One of Nairobi's oldest hotels (built 1902) in the Central Business "
                            "District, blending colonial history with modern business facilities.",
            "hotel_category": "Luxury", "min_price_usd": 180, "max_price_usd": 350,
            "amenities": ["Restaurant", "Bar", "Gym", "Conference Rooms", "Free WiFi"],
            "room_types": ["Standard Room", "Suite"],
        },
        {
            "hotel_name": "Hyatt Place Nairobi Westlands",
            "description": "A newer mid-range property in Westlands popular for its central "
                            "location near the neighborhood's dining and shopping scene.",
            "hotel_category": "Mid-Range", "min_price_usd": 100, "max_price_usd": 180,
            "amenities": ["Free WiFi", "Gym", "Restaurant", "Airport Shuttle"],
            "room_types": ["Standard Room", "Deluxe Room"],
        },
        {
            "hotel_name": "Eka Hotel Nairobi",
            "description": "A mid-range business hotel near Wilson Airport, convenient for guests "
                            "connecting to safari flights.",
            "hotel_category": "Mid-Range", "min_price_usd": 90, "max_price_usd": 160,
            "amenities": ["Free WiFi", "Restaurant", "Conference Rooms", "Airport Shuttle"],
            "room_types": ["Standard Room", "Suite"],
        },
        {
            "hotel_name": "Kenya Comfort Hotel",
            "description": "A budget-friendly hotel close to Nairobi's city center, offering basic, "
                            "clean rooms for cost-conscious travelers.",
            "hotel_category": "Budget", "min_price_usd": 25, "max_price_usd": 55,
            "amenities": ["Free WiFi", "Restaurant"],
            "room_types": ["Standard Room"],
        },
    ],
    "Diani": [
        {
            "hotel_name": "Diani Reef Beach Resort & Spa",
            "description": "A large beachfront resort directly on Diani Beach with extensive "
                            "activity and spa facilities, popular with families.",
            "hotel_category": "Luxury", "min_price_usd": 200, "max_price_usd": 400,
            "amenities": ["Beach Access", "Swimming Pool", "Spa", "Restaurant", "Water Sports"],
            "room_types": ["Deluxe Room", "Suite", "Family Room"],
        },
        {
            "hotel_name": "Leopard Beach Resort & Spa",
            "description": "A beachfront resort set in tropical gardens on Diani Beach, known for "
                            "its spa and multiple dining options.",
            "hotel_category": "Luxury", "min_price_usd": 180, "max_price_usd": 380,
            "amenities": ["Beach Access", "Swimming Pool", "Spa", "Restaurant"],
            "room_types": ["Deluxe Room", "Suite"],
        },
        {
            "hotel_name": "Baobab Beach Resort & Spa",
            "description": "A large all-inclusive-style resort spread across landscaped grounds "
                            "near Diani Beach, popular with families and groups.",
            "hotel_category": "Mid-Range", "min_price_usd": 120, "max_price_usd": 260,
            "amenities": ["Beach Access", "Swimming Pool", "Restaurant", "Bar", "Kids Club"],
            "room_types": ["Standard Room", "Family Room"],
        },
        {
            "hotel_name": "Papillon Lagoon Reef",
            "description": "A mid-range beachfront hotel on Diani Beach offering straightforward, "
                            "comfortable rooms close to the sand.",
            "hotel_category": "Mid-Range", "min_price_usd": 80, "max_price_usd": 160,
            "amenities": ["Beach Access", "Swimming Pool", "Restaurant", "Free WiFi"],
            "room_types": ["Standard Room", "Deluxe Room"],
        },
        {
            "hotel_name": "Eleven Pearl Boutique Hotel & Spa",
            "description": "A small boutique hotel in Diani offering individually designed rooms "
                            "and a more intimate, affordable alternative to the larger resorts.",
            "hotel_category": "Budget", "min_price_usd": 45, "max_price_usd": 90,
            "amenities": ["Free WiFi", "Swimming Pool", "Restaurant"],
            "room_types": ["Standard Room"],
        },
        {
            "hotel_name": "Diani Backpackers",
            "description": "A budget hostel-style stay near Diani Beach aimed at backpackers and "
                            "travelers wanting the cheapest usable base in the area.",
            "hotel_category": "Budget", "min_price_usd": 15, "max_price_usd": 35,
            "amenities": ["Free WiFi", "Shared Kitchen"],
            "room_types": ["Dorm Room", "Standard Room"],
        },
    ],
    "Maasai Mara": [
        {
            "hotel_name": "Governors' Camp",
            "description": "One of the Mara's most historic tented camps, positioned on the "
                            "Musiara Marsh inside the reserve with year-round wildlife activity nearby.",
            "hotel_category": "Luxury", "min_price_usd": 600, "max_price_usd": 1000,
            "amenities": ["Game Drives", "All-Inclusive Meals", "Guided Walks", "River View"],
            "room_types": ["Tented Camp"],
        },
        {
            "hotel_name": "Fairmont Mara Safari Club",
            "description": "A large-scale luxury lodge set on an island in the Mara River within a "
                            "private conservancy, offering game drives and full-board dining.",
            "hotel_category": "Luxury", "min_price_usd": 400, "max_price_usd": 700,
            "amenities": ["Game Drives", "All-Inclusive Meals", "Spa", "River View"],
            "room_types": ["Tented Camp", "Suite"],
        },
        {
            "hotel_name": "Kichwa Tembo Tented Camp",
            "description": "A tented camp along the Oloolaimutia escarpment with a mix of classic "
                            "and superior tents, offering an authentic safari base with modern comforts.",
            "hotel_category": "Luxury", "min_price_usd": 350, "max_price_usd": 600,
            "amenities": ["Game Drives", "All-Inclusive Meals", "Bar", "Restaurant"],
            "room_types": ["Tented Camp"],
        },
        {
            "hotel_name": "Mara Sopa Lodge",
            "description": "A mid-range lodge just outside the reserve boundary offering solid "
                            "value with easy access to game drives.",
            "hotel_category": "Mid-Range", "min_price_usd": 150, "max_price_usd": 300,
            "amenities": ["Game Drives", "Swimming Pool", "Restaurant", "All-Inclusive Meals"],
            "room_types": ["Standard Room", "Tented Camp"],
        },
        {
            "hotel_name": "Ashnil Mara Camp",
            "description": "A mid-range tented camp on the banks of the Mara River, popular for its "
                            "river-view rooms and reasonable rates relative to in-reserve luxury camps.",
            "hotel_category": "Mid-Range", "min_price_usd": 150, "max_price_usd": 280,
            "amenities": ["Game Drives", "River View", "All-Inclusive Meals", "Bar"],
            "room_types": ["Tented Camp"],
        },
        {
            "hotel_name": "Rhino Tourist Camp",
            "description": "A budget tented camp a few minutes from the Oloolaimutia Gate, offering "
                            "simple en-suite tents at a fraction of in-reserve camp prices.",
            "hotel_category": "Budget", "min_price_usd": 50, "max_price_usd": 100,
            "amenities": ["Game Drives (optional add-on)", "Restaurant", "Shared Bathrooms Available"],
            "room_types": ["Tented Camp"],
        },
    ],
}


def load_real_hotels() -> List[Dict]:
    """Return the manually-researched real-hotel records, fully structured
    and tagged with their research source."""
    records: List[Dict] = []
    for location, hotels in REAL_HOTELS.items():
        country = _COUNTRY_BY_LOCATION.get(location, "Kenya")
        for h in hotels:
            records.append({
                "hotel_name": h["hotel_name"],
                "location": location,
                "county_or_region": location,
                "country": country,
                "description": h["description"],
                "price_range": f"USD {h['min_price_usd']}-{h['max_price_usd']}",
                "min_price_usd": h["min_price_usd"],
                "max_price_usd": h["max_price_usd"],
                "amenities": h["amenities"],
                "room_types": h["room_types"],
                "rating": None,
                "review_summary": "",
                "hotel_category": h["hotel_category"],
                "contact_info": "",
                "website_url": "",
                "image_url": "",
                "source_url": "manual-research://travel-africa-real-hotels-2026-07",
            })
    return records


_CATEGORY_BY_TIER = ["Budget", "Mid-Range", "Luxury"]
_AMENITY_POOL = [
    "Free WiFi", "Swimming Pool", "Airport Shuttle", "Restaurant", "Bar",
    "Spa", "Gym", "Air Conditioning", "Game Drives", "Beach Access",
    "Conference Rooms", "Breakfast Included", "Parking", "Room Service",
]
_ROOM_TYPES_POOL = ["Standard Room", "Deluxe Room", "Suite", "Family Room", "Tented Camp", "Villa"]


def generate_placeholder_hotels(locations: List[str], target_per_location: int = 4) -> List[Dict]:
    """
    Template-generated placeholder records for locations that don't yet
    have manually-researched real hotels in REAL_HOTELS above.
    """
    records: List[Dict] = []
    for loc in locations:
        country = _COUNTRY_BY_LOCATION.get(loc, "Kenya")
        for i in range(target_per_location):
            tier = _CATEGORY_BY_TIER[i % 3]
            base_price = {"Budget": 25, "Mid-Range": 70, "Luxury": 180}[tier]
            price_min = base_price + (i * 5)
            price_max = price_min + 40
            amenities = _AMENITY_POOL[i % len(_AMENITY_POOL): i % len(_AMENITY_POOL) + 6] or _AMENITY_POOL[:6]
            records.append({
                "hotel_name": f"{PLACEHOLDER_MARKER} {loc} {tier} Hotel {i + 1}",
                "location": loc,
                "county_or_region": loc,
                "country": country,
                "description": (
                    f"Placeholder sample data, not a real hotel. Replace by researching real "
                    f"{tier.lower()} properties in {loc} and adding them to REAL_HOTELS."
                ),
                "price_range": f"USD {price_min}-{price_max}",
                "min_price_usd": price_min,
                "max_price_usd": price_max,
                "amenities": amenities,
                "room_types": _ROOM_TYPES_POOL[i % len(_ROOM_TYPES_POOL): i % len(_ROOM_TYPES_POOL) + 3] or _ROOM_TYPES_POOL[:3],
                "rating": None,
                "review_summary": "",
                "hotel_category": tier,
                "contact_info": "",
                "website_url": "",
                "image_url": "",
                "source_url": "placeholder://not-a-real-source-replace-me",
            })
    return records


def generate_seed_dataset(target_per_location: int = 4) -> List[Dict]:
    """
    Produce a structured seed dataset: REAL, manually-researched hotels for
    the locations covered in REAL_HOTELS (currently Nairobi, Diani, Maasai
    Mara), plus clearly-labeled placeholder records for the remaining
    required locations so the pipeline still meets the dataset-size
    minimum end-to-end.
    """
    real_records = load_real_hotels()
    covered = set(REAL_HOTELS.keys())
    remaining_locations = [loc for loc in LOCATIONS if loc not in covered]
    placeholder_records = generate_placeholder_hotels(remaining_locations, target_per_location=target_per_location)
    return real_records + placeholder_records


SOURCES: Dict[str, Callable[[], List[Dict]]] = {
    "wikivoyage": scrape_all_wikivoyage,
    "seed": generate_seed_dataset,
    "real_only": load_real_hotels,
}


def run_scrape(source_keys: Optional[List[str]] = None, use_seed_fallback: bool = True) -> List[Dict]:
    """Run the requested scrapers and merge results. Falls back to seed data
    if live sources return nothing (e.g. no network access, site changed)."""
    source_keys = source_keys or ["wikivoyage"]
    collected: List[Dict] = []

    for key in source_keys:
        fn = SOURCES.get(key)
        if not fn:
            print(f"[scraper] unknown source: {key}")
            continue
        try:
            collected.extend(fn())
        except Exception as e:
            print(f"[scraper] source '{key}' failed: {e}")

    if not collected and use_seed_fallback:
        print("[scraper] live scraping returned no data -- falling back to curated seed dataset")
        collected = generate_seed_dataset()

    return collected


def save_raw(records: List[Dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    data = run_scrape(["seed"])
    save_raw(data, settings.SEED_DATA_PATH)
    print(f"Saved {len(data)} seed records to {settings.SEED_DATA_PATH}")
