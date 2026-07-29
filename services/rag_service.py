import os
import math
from typing import List, Tuple

import httpx
from dotenv import load_dotenv

from config.database import get_collection

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
EMBED_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent"
)

KB_COLLECTION = "knowledge_base"


EMBED_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent"
)

# gemini-embedding-001 default ne 3072-dimension vector deते — आपण ते 768 वर
# truncate करतोय जेणेकरून आधीसारखंच हलकं आणि MongoDB-friendly राहील.
EMBED_DIMENSIONS = 768


async def _embed_text(text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> List[float]:
    """
    Sends text to Gemini's embedding model and returns a vector (list of floats).
    task_type should be "RETRIEVAL_DOCUMENT" when embedding knowledge chunks
    (storage time) and "RETRIEVAL_QUERY" when embedding the farmer's question
    (search time) — this small distinction noticeably improves retrieval quality.
    """
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY missing in .env — cannot create embeddings.")

    payload = {
        "model": "models/gemini-embedding-001",
        "content": {"parts": [{"text": text}]},
        "taskType": task_type,
        "outputDimensionality": EMBED_DIMENSIONS,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            EMBED_URL,
            params={"key": GEMINI_API_KEY},
            json=payload,
            headers={"Content-Type": "application/json"},
        )
        resp.raise_for_status()
        data = resp.json()
        return data["embedding"]["values"]


def _chunk_text(text: str, max_words: int = 120) -> List[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: List[str] = []
    for para in paragraphs:
        words = para.split()
        if len(words) <= max_words:
            chunks.append(para)
        else:
            for i in range(0, len(words), max_words):
                chunks.append(" ".join(words[i:i + max_words]))
    return chunks


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


async def add_document(text: str, source: str = "manual", category: str = "general") -> int:
    collection = get_collection(KB_COLLECTION)
    chunks = _chunk_text(text)
    stored = 0

    for chunk in chunks:
        try:
            vector = await _embed_text(chunk, task_type="RETRIEVAL_DOCUMENT")
        except Exception as e:
            print(f"⚠️ Skipped a chunk (embedding failed): {e}")
            continue

        await collection.insert_one({
            "text": chunk,
            "embedding": vector,
            "source": source,
            "category": category,
        })
        stored += 1

    return stored


async def retrieve_relevant_chunks(
    query: str, top_k: int = 3, min_score: float = 0.55
) -> List[str]:
    collection = get_collection(KB_COLLECTION)

    try:
        query_vector = await _embed_text(query, task_type="RETRIEVAL_QUERY")
    except Exception as e:
        print(f"⚠️ RAG retrieval skipped — embedding failed: {e}")
        return []

    scored: List[Tuple[float, str]] = []
    cursor = collection.find({}, {"text": 1, "embedding": 1})
    async for doc in cursor:
        score = _cosine_similarity(query_vector, doc.get("embedding", []))
        if score >= min_score:
            scored.append((score, doc["text"]))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [text for _, text in scored[:top_k]]


async def build_context_block(query: str, top_k: int = 3) -> str:
    chunks = await retrieve_relevant_chunks(query, top_k=top_k)
    if not chunks:
        return ""

    joined = "\n".join(f"- {c}" for c in chunks)
    return (
        "\n\n📚 संदर्भ माहिती (आमच्या ज्ञान-संग्रहातून, उपयोगी असेल तरच वापरा):\n"
        f"{joined}\n"
    )