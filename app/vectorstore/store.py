"""
LAYER 5: VECTOR STORAGE

ChromaDB — free, runs locally, persists to disk, no API key required.
Swap PersistentClient for FAISS/Qdrant/Pinecone if preferred; the rest of
the pipeline only depends on the four methods below.
"""
from typing import Dict, List, Optional

from app.config import settings

_client = None
_collection = None


def _get_collection():
    global _client, _collection
    if _collection is None:
        import chromadb
        from chromadb.config import Settings as ChromaSettings
        _client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _collection = _client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def upsert_hotels(hotels: List[Dict], embeddings: List[List[float]], texts: List[str]) -> int:
    collection = _get_collection()
    ids = [h["hotel_id"] for h in hotels]
    metadatas = [_to_metadata(h) for h in hotels]
    collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
    return len(ids)


def _to_metadata(hotel: Dict) -> Dict:
    """Chroma metadata values must be str/int/float/bool — flatten lists."""
    meta = {}
    for k, v in hotel.items():
        if isinstance(v, list):
            meta[k] = ", ".join(str(x) for x in v)
        elif v is None:
            meta[k] = ""
        else:
            meta[k] = v
    return meta


def query(embedding: List[float], top_k: int = 5, location_filter: Optional[str] = None) -> List[Dict]:
    collection = _get_collection()
    where = {"location": location_filter} if location_filter else None
    results = collection.query(query_embeddings=[embedding], n_results=top_k, where=where)

    hits = []
    ids = results.get("ids", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    documents = results.get("documents", [[]])[0]
    distances = results.get("distances", [[]])[0]
    for i in range(len(ids)):
        hits.append({
            "hotel_id": ids[i],
            "metadata": metadatas[i],
            "document": documents[i],
            "distance": distances[i],
        })
    return hits


def get_all(location: Optional[str] = None, limit: int = 500) -> List[Dict]:
    collection = _get_collection()
    where = {"location": location} if location else None
    results = collection.get(where=where, limit=limit)
    metadatas = results.get("metadatas", [])
    ids = results.get("ids", [])
    return [{"hotel_id": ids[i], **metadatas[i]} for i in range(len(ids))]


def count() -> int:
    return _get_collection().count()
