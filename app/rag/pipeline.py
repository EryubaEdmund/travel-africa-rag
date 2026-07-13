"""
LAYERS 6-9: RETRIEVAL + LLM ANSWER GENERATION (steps 7-10 of the RAG flow)

LLM provider priority (all configured via .env, never hardcoded):
  1. Groq  (GROQ_API_KEY)   — free tier, OpenAI-compatible /chat/completions
  2. OpenAI (OPENAI_API_KEY)
  3. Local fallback — a deterministic, template-based summarizer that needs
     no external API at all, so /ask always works even with zero keys set.
"""
from typing import Dict, List, Optional

import requests

from app.config import settings
from app.embeddings.embedder import embed_query
from app.vectorstore import store as vectorstore


# ---------------------------------------------------------------------------
# Retrieval (steps 7-8)
# ---------------------------------------------------------------------------
def retrieve(question: str, top_k: int = 5, location_filter: Optional[str] = None) -> List[Dict]:
    query_embedding = embed_query(question)
    hits = vectorstore.query(query_embedding, top_k=top_k, location_filter=location_filter)
    return hits


# ---------------------------------------------------------------------------
# LLM answer generation (steps 9-10)
# ---------------------------------------------------------------------------
def _build_context(hits: List[Dict]) -> str:
    blocks = []
    for h in hits:
        m = h["metadata"]
        blocks.append(
            f"- {m.get('hotel_name')} ({m.get('location')}, {m.get('country')}): "
            f"{m.get('hotel_category')} | {m.get('price_range')} | rating {m.get('rating')}\n"
            f"  {m.get('description')}\n"
            f"  Amenities: {m.get('amenities')}\n"
            f"  Source: {m.get('source_url')}"
        )
    return "\n".join(blocks)


def _call_chat_api(base_url: str, api_key: str, model: str, system: str, user: str) -> Optional[str]:
    try:
        resp = requests.post(
            base_url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.3,
                "max_tokens": 600,
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"[rag] LLM call to {base_url} failed: {e}")
        return None


def _local_fallback_answer(question: str, hits: List[Dict]) -> str:
    """No API key configured — build a readable answer directly from the
    retrieved records so the assistant is still fully functional offline."""
    if not hits:
        return (
            "I couldn't find any hotels matching that question in the current dataset. "
            "Try rephrasing, or ask about a different location such as Nairobi, Diani, or Maasai Mara."
        )
    lines = [f"Here's what I found for: \"{question}\"\n"]
    for h in hits:
        m = h["metadata"]
        lines.append(
            f"• {m.get('hotel_name')} — {m.get('location')} ({m.get('hotel_category')}, {m.get('price_range')}, "
            f"rating {m.get('rating')}). {m.get('description')}"
        )
    return "\n".join(lines)


def generate_answer(question: str, hits: List[Dict]) -> str:
    context = _build_context(hits)
    system = (
        "You are a friendly, knowledgeable Kenya & East Africa travel assistant. "
        "Answer the user's question using ONLY the hotel context provided. "
        "Recommend specific hotels by name, mention price range/category, and keep it concise. "
        "If the context doesn't contain a good answer, say so honestly."
    )
    user = f"Question: {question}\n\nAvailable hotel context:\n{context}"

    if settings.GROQ_API_KEY:
        answer = _call_chat_api(settings.GROQ_BASE_URL, settings.GROQ_API_KEY, settings.GROQ_MODEL, system, user)
        if answer:
            return answer

    if settings.OPENAI_API_KEY:
        answer = _call_chat_api(settings.OPENAI_BASE_URL, settings.OPENAI_API_KEY, settings.OPENAI_MODEL, system, user)
        if answer:
            return answer

    return _local_fallback_answer(question, hits)


def ask(question: str, top_k: int = 5, location_filter: Optional[str] = None) -> Dict:
    hits = retrieve(question, top_k=top_k, location_filter=location_filter)
    answer = generate_answer(question, hits)
    sources = [
        {
            "hotel_name": h["metadata"].get("hotel_name"),
            "location": h["metadata"].get("location"),
            "source_url": h["metadata"].get("source_url"),
        }
        for h in hits
    ]
    return {"answer": answer, "sources": sources}


# ---------------------------------------------------------------------------
# Trip planning (POST /plan-trip)
# ---------------------------------------------------------------------------
_THEME_TO_LOCATIONS = {
    "safari": ["Maasai Mara", "Amboseli", "Nakuru", "Naivasha", "Nanyuki"],
    "coast": ["Diani", "Mombasa", "Watamu", "Malindi", "Lamu", "Zanzibar"],
    "culture": ["Nairobi", "Mombasa", "Lamu", "Kisumu", "Zanzibar"],
    "city": ["Nairobi", "Kampala", "Dar es Salaam", "Kisumu"],
}


def _pick_locations_for_days(days: int, interests: List[str], preferred_regions: Optional[List[str]]) -> List[Dict]:
    if preferred_regions:
        pool = preferred_regions
        themes = ["explore"] * len(pool)
    else:
        pool, themes = [], []
        for interest in interests:
            for loc in _THEME_TO_LOCATIONS.get(interest.lower(), []):
                if loc not in pool:
                    pool.append(loc)
                    themes.append(interest)
        if not pool:
            pool, themes = ["Nairobi", "Maasai Mara", "Diani"], ["culture", "safari", "coast"]

    plan = []
    for d in range(days):
        idx = d % len(pool)
        plan.append({"location": pool[idx], "theme": themes[idx]})
    return plan


def plan_trip(days: int, interests: List[str], budget_level: Optional[str],
              travelers: int = 2, regions: Optional[List[str]] = None) -> Dict:
    day_plan = _pick_locations_for_days(days, interests, regions)
    itinerary = []

    for i, dp in enumerate(day_plan, start=1):
        question = f"Good {budget_level or ''} hotels in {dp['location']} for {dp['theme']}".strip()
        hits = retrieve(question, top_k=3, location_filter=dp["location"])
        suggested = [
            {
                "hotel_name": h["metadata"].get("hotel_name"),
                "location": h["metadata"].get("location"),
                "source_url": h["metadata"].get("source_url"),
            }
            for h in hits
        ]
        itinerary.append({
            "day": i,
            "theme": dp["theme"],
            "location": dp["location"],
            "suggested_hotels": suggested,
            "notes": f"Day {i} focuses on {dp['theme']} in {dp['location']}."
                     + (f" Budget preference: {budget_level}." if budget_level else ""),
        })

    summary = (
        f"{days}-day East Africa itinerary for {travelers} traveler(s), "
        f"covering {', '.join(sorted(set(d['location'] for d in day_plan)))} "
        f"with a focus on {', '.join(interests)}."
    )
    return {"summary": summary, "itinerary": itinerary}
