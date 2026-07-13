"""
LAYER 4: EMBEDDINGS

Uses sentence-transformers locally (free, no API key, runs on CPU) so the
project works out of the box with zero paid services. The model is
downloaded once from Hugging Face and cached locally.

If you'd rather use a hosted embedding API (e.g. OpenAI embeddings), set
OPENAI_API_KEY in .env and swap the implementation in `embed_texts`.
"""
from typing import Dict, List

from app.config import settings

_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        print(f"[embedder] loading model {settings.EMBEDDING_MODEL} ...")
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def hotel_to_text(hotel: Dict) -> str:
    """Convert a cleaned hotel record into a single descriptive text chunk
    suitable for embedding (Step 3-4 of the RAG pipeline)."""
    parts = [
        f"Hotel: {hotel.get('hotel_name')}",
        f"Location: {hotel.get('location')}, {hotel.get('county_or_region')}, {hotel.get('country')}",
        f"Category: {hotel.get('hotel_category')}",
        f"Price range: {hotel.get('price_range')}",
        f"Rating: {hotel.get('rating')}",
        f"Description: {hotel.get('description')}",
        f"Amenities: {', '.join(hotel.get('amenities', []))}",
        f"Room types: {', '.join(hotel.get('room_types', []))}",
        f"Nearby attractions: {', '.join(hotel.get('nearby_attractions', []))}",
        f"Review summary: {hotel.get('review_summary')}",
    ]
    return "\n".join(p for p in parts if p and not p.endswith(": None"))


def chunk_text(text: str, max_chars: int = 800) -> List[str]:
    """Simple chunker for step 4 of the pipeline. Most hotel records are
    short enough to stay as a single chunk; this guards against outliers
    (e.g. long scraped descriptions)."""
    if len(text) <= max_chars:
        return [text]
    chunks, current = [], []
    length = 0
    for line in text.split("\n"):
        if length + len(line) > max_chars and current:
            chunks.append("\n".join(current))
            current, length = [], 0
        current.append(line)
        length += len(line)
    if current:
        chunks.append("\n".join(current))
    return chunks


def embed_texts(texts: List[str]) -> List[List[float]]:
    model = _get_model()
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return embeddings.tolist()


def embed_query(query: str) -> List[float]:
    return embed_texts([query])[0]
