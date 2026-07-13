"""
LAYER 3: ENRICHMENT

Adds value on top of cleaned records using free, keyless APIs:
  - geocoding (OpenStreetMap Nominatim) -> latitude/longitude
  - hotel category inference from price (budget / mid-range / luxury)
  - nearby attractions lookup by region
  - optional live USD->KES currency conversion (exchangerate.host)

Nominatim usage policy requires <=1 request/second and a descriptive
User-Agent — both are respected here. Results are cached in-process per
run so the same location is only geocoded once.
"""
import time
from typing import Dict, List, Optional

import requests

from app.config import settings

_geocode_cache: Dict[str, Optional[Dict]] = {}
_last_nominatim_call = 0.0

NEARBY_ATTRACTIONS = {
    "Nairobi": ["Nairobi National Park", "Giraffe Centre", "David Sheldrick Wildlife Trust"],
    "Mombasa": ["Fort Jesus", "Mombasa Old Town", "Nyali Beach"],
    "Diani": ["Diani Beach", "Kaya Kinondo Sacred Forest", "Colobus Conservation"],
    "Naivasha": ["Lake Naivasha", "Hell's Gate National Park", "Crescent Island"],
    "Nakuru": ["Lake Nakuru National Park", "Menengai Crater"],
    "Maasai Mara": ["Maasai Mara National Reserve", "Mara River", "Maasai Village Tours"],
    "Amboseli": ["Amboseli National Park", "Mount Kilimanjaro views", "Observation Hill"],
    "Watamu": ["Watamu Marine National Park", "Gede Ruins", "Mida Creek"],
    "Malindi": ["Malindi Marine National Park", "Vasco da Gama Pillar"],
    "Kisumu": ["Lake Victoria", "Kisumu Impala Sanctuary", "Ndere Island"],
    "Nanyuki": ["Mount Kenya", "Ol Pejeta Conservancy", "Equator Line"],
    "Lamu": ["Lamu Old Town (UNESCO)", "Shela Beach", "Manda Island"],
    "Zanzibar": ["Stone Town", "Nungwi Beach", "Jozani Forest"],
    "Arusha": ["Arusha National Park", "Ngorongoro Crater gateway"],
    "Kampala": ["Kasubi Tombs", "Lake Victoria shores", "Uganda Museum"],
    "Dar es Salaam": ["Kivukoni Fish Market", "Bongoyo Island", "National Museum"],
}


def infer_category(min_price: Optional[float], max_price: Optional[float]) -> str:
    if not min_price and not max_price:
        return "Unclassified"
    price = min_price or max_price
    if price < 50:
        return "Budget"
    if price < 150:
        return "Mid-Range"
    return "Luxury"


def get_nearby_attractions(location: str) -> List[str]:
    return NEARBY_ATTRACTIONS.get(location, [])


def geocode_location(location: str, country: str = "Kenya") -> Optional[Dict]:
    """Free geocoding via OpenStreetMap Nominatim, rate-limited to 1 req/sec."""
    global _last_nominatim_call
    cache_key = f"{location},{country}"
    if cache_key in _geocode_cache:
        return _geocode_cache[cache_key]

    elapsed = time.time() - _last_nominatim_call
    if elapsed < settings.NOMINATIM_MIN_DELAY_SECONDS:
        time.sleep(settings.NOMINATIM_MIN_DELAY_SECONDS - elapsed)

    try:
        resp = requests.get(
            settings.NOMINATIM_URL,
            params={"q": f"{location}, {country}", "format": "json", "limit": 1},
            headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
            timeout=10,
        )
        _last_nominatim_call = time.time()
        resp.raise_for_status()
        results = resp.json()
        if results:
            coords = {"latitude": float(results[0]["lat"]), "longitude": float(results[0]["lon"])}
            _geocode_cache[cache_key] = coords
            return coords
    except Exception as e:
        print(f"[enrich] geocoding failed for {location}: {e}")

    _geocode_cache[cache_key] = None
    return None


def get_usd_to_kes_rate() -> Optional[float]:
    """Optional live FX rate for displaying prices in KES. Free, no key."""
    try:
        resp = requests.get(settings.EXCHANGE_RATE_URL, params={"base": "USD", "symbols": "KES"}, timeout=10)
        resp.raise_for_status()
        return resp.json().get("rates", {}).get("KES")
    except Exception as e:
        print(f"[enrich] currency lookup failed: {e}")
        return None


def enrich_record(record: Dict, do_geocode: bool = True) -> Dict:
    if not record.get("hotel_category"):
        record["hotel_category"] = infer_category(record.get("min_price_usd"), record.get("max_price_usd"))

    if not record.get("nearby_attractions"):
        record["nearby_attractions"] = get_nearby_attractions(record.get("location", ""))

    if do_geocode and (record.get("latitude") is None or record.get("longitude") is None):
        coords = geocode_location(record.get("location", ""), record.get("country", "Kenya"))
        if coords:
            record["latitude"] = coords["latitude"]
            record["longitude"] = coords["longitude"]

    return record


def enrich_dataset(records: List[Dict], do_geocode: bool = True) -> List[Dict]:
    return [enrich_record(r, do_geocode=do_geocode) for r in records]
