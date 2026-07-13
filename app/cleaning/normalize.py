"""
LAYER 2: DATA CLEANING & NORMALIZATION

Handles all the issues called out in the assignment brief:
  - missing hotel names
  - duplicate hotel records
  - invalid or missing prices
  - inconsistent location names
  - missing descriptions
  - empty amenities
  - incorrect ratings
  - unstructured text
"""
import hashlib
import re
from typing import Dict, List, Optional

# Canonical spelling for each supported location + common variants seen in scraped text.
LOCATION_ALIASES = {
    "nairobi": "Nairobi",
    "mombasa": "Mombasa",
    "diani": "Diani", "diani beach": "Diani",
    "naivasha": "Naivasha", "lake naivasha": "Naivasha",
    "nakuru": "Nakuru", "lake nakuru": "Nakuru",
    "maasai mara": "Maasai Mara", "masai mara": "Maasai Mara", "mara": "Maasai Mara",
    "amboseli": "Amboseli",
    "watamu": "Watamu",
    "malindi": "Malindi",
    "kisumu": "Kisumu",
    "nanyuki": "Nanyuki",
    "lamu": "Lamu", "lamu island": "Lamu",
    "zanzibar": "Zanzibar", "stone town": "Zanzibar",
    "arusha": "Arusha",
    "kampala": "Kampala",
    "dar es salaam": "Dar es Salaam", "dar": "Dar es Salaam",
}

COUNTRY_BY_LOCATION = {
    "Zanzibar": "Tanzania", "Arusha": "Tanzania", "Dar es Salaam": "Tanzania",
    "Kampala": "Uganda",
}

PRICE_PATTERN = re.compile(r"(\d+(?:\.\d+)?)")


def normalize_location(raw_location: Optional[str]) -> str:
    if not raw_location or not raw_location.strip():
        return "Unknown"
    key = raw_location.strip().lower()
    return LOCATION_ALIASES.get(key, raw_location.strip().title())


def normalize_whitespace(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def parse_price_range(raw_price) -> (Optional[float], Optional[float]):
    """Extract (min, max) numeric USD prices from messy strings like
    '$$', 'USD 40-80', 'from Ksh 5000', or a plain number."""
    if raw_price is None:
        return None, None
    if isinstance(raw_price, (int, float)):
        return float(raw_price), float(raw_price)
    text = str(raw_price)
    numbers = [float(n) for n in PRICE_PATTERN.findall(text)]
    if not numbers:
        return None, None
    if len(numbers) == 1:
        return numbers[0], numbers[0]
    return min(numbers), max(numbers)


def parse_rating(raw_rating) -> Optional[float]:
    """Normalize ratings to a 0-5 scale; discard clearly invalid values."""
    if raw_rating is None or raw_rating == "":
        return None
    try:
        val = float(re.findall(r"[\d.]+", str(raw_rating))[0])
    except (ValueError, IndexError):
        return None
    if val > 5 and val <= 10:
        val = val / 2       # assume a 0-10 scale
    elif val > 10 and val <= 100:
        val = val / 20      # assume a percentage-style score
    if val < 0 or val > 5:
        return None
    return round(val, 1)


def normalize_amenities(raw_amenities) -> List[str]:
    if not raw_amenities:
        return []
    if isinstance(raw_amenities, str):
        parts = re.split(r"[,;/|]", raw_amenities)
        return [normalize_whitespace(p).title() for p in parts if normalize_whitespace(p)]
    if isinstance(raw_amenities, list):
        return [normalize_whitespace(str(a)).title() for a in raw_amenities if normalize_whitespace(str(a))]
    return []


def make_record_id(hotel_name: str, location: str) -> str:
    key = f"{hotel_name.strip().lower()}|{location.strip().lower()}"
    return hashlib.md5(key.encode("utf-8")).hexdigest()[:12]


def clean_record(raw: Dict) -> Optional[Dict]:
    """Clean a single raw hotel record. Returns None if the record is
    unsalvageable (e.g. no usable name)."""
    name = normalize_whitespace(raw.get("hotel_name") or raw.get("name") or "")
    if not name or name.lower() in ("unknown", "n/a", "none"):
        return None  # drop records with no usable hotel name

    location = normalize_location(raw.get("location"))
    country = raw.get("country") or COUNTRY_BY_LOCATION.get(location, "Kenya")

    min_price, max_price = parse_price_range(raw.get("price_range") or raw.get("min_price_usd"))
    if raw.get("min_price_usd") and raw.get("max_price_usd"):
        min_price = min_price if min_price is not None else raw.get("min_price_usd")
        max_price = max_price if max_price is not None else raw.get("max_price_usd")

    description = normalize_whitespace(raw.get("description")) or f"{name} is a hotel located in {location}."

    cleaned = {
        "hotel_id": make_record_id(name, location),
        "hotel_name": name,
        "location": location,
        "county_or_region": normalize_whitespace(raw.get("county_or_region")) or location,
        "country": country,
        "description": description,
        "price_range": normalize_whitespace(raw.get("price_range")) or (
            f"USD {min_price:.0f}-{max_price:.0f}" if min_price and max_price else "Not listed"
        ),
        "min_price_usd": min_price,
        "max_price_usd": max_price,
        "amenities": normalize_amenities(raw.get("amenities")) or ["Not specified"],
        "room_types": normalize_amenities(raw.get("room_types")) or ["Standard Room"],
        "rating": parse_rating(raw.get("rating")),
        "review_summary": normalize_whitespace(raw.get("review_summary")) or "No reviews summarized yet.",
        "nearby_attractions": raw.get("nearby_attractions") or [],
        "hotel_category": normalize_whitespace(raw.get("hotel_category")),
        "contact_info": normalize_whitespace(raw.get("contact_info")),
        "website_url": normalize_whitespace(raw.get("website_url")),
        "image_url": normalize_whitespace(raw.get("image_url")),
        "source_url": normalize_whitespace(raw.get("source_url")) or "unknown",
        "latitude": raw.get("latitude"),
        "longitude": raw.get("longitude"),
    }
    return cleaned


def deduplicate(records: List[Dict]) -> List[Dict]:
    seen = {}
    for r in records:
        rid = r["hotel_id"]
        if rid not in seen:
            seen[rid] = r
        else:
            # Merge: keep the record with more filled-in fields.
            existing = seen[rid]
            existing_filled = sum(1 for v in existing.values() if v not in (None, "", [], "Not listed"))
            new_filled = sum(1 for v in r.values() if v not in (None, "", [], "Not listed"))
            if new_filled > existing_filled:
                seen[rid] = r
    return list(seen.values())


def clean_dataset(raw_records: List[Dict]) -> List[Dict]:
    cleaned = []
    for raw in raw_records:
        c = clean_record(raw)
        if c is not None:
            cleaned.append(c)
    return deduplicate(cleaned)
