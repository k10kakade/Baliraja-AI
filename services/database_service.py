from datetime import datetime
from typing import Optional
from config.database import get_collection


# ─── Farmer / User operations ─────────────────────────────────────────────────
async def save_farmer(name: str, mobile: str, age: int) -> str:
    """Save or update a farmer. Returns the document id as string."""
    collection = get_collection("users")
    existing = await collection.find_one({"mobile": mobile})
    if existing:
        return str(existing["_id"])
    doc = {
        "name": name,
        "mobile": mobile,
        "age": age,
        "created_at": datetime.utcnow(),
    }
    result = await collection.insert_one(doc)
    return str(result.inserted_id)


async def get_farmer_by_mobile(mobile: str) -> Optional[dict]:
    """Returns farmer dict with id as string, or None."""
    collection = get_collection("users")
    doc = await collection.find_one({"mobile": mobile})
    if not doc:
        return None
    # Convert ObjectId → str before returning
    doc["id"] = str(doc.pop("_id"))
    return doc


# ─── Query log operations ─────────────────────────────────────────────────────
async def log_query(
    from_number: str,
    query_type: str,
    message: str,
    ai_response: str,
) -> str:
    """Log every incoming query and AI response for analytics."""
    collection = get_collection("query_logs")
    doc = {
        "from_number": from_number,
        "query_type": query_type,   # "disease", "market_price", "general", "greeting"
        "message": message,
        "ai_response": ai_response,
        "timestamp": datetime.utcnow(),
    }
    result = await collection.insert_one(doc)
    return str(result.inserted_id)


async def get_recent_queries(limit: int = 20) -> list:
    """Returns recent query logs (for admin dashboard later)."""
    collection = get_collection("query_logs")
    cursor = collection.find().sort("timestamp", -1).limit(limit)
    docs = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))  # ObjectId → str
        docs.append(doc)
    return docs
