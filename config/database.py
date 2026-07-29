import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

# ─── Global DB client ─────────────────────────────────────────────────────────
_client: AsyncIOMotorClient = None
_db = None


async def connect_db():
    global _client, _db
    mongo_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "baliraja_ai")
    _client = AsyncIOMotorClient(mongo_url)
    _db = _client[db_name]
    # Test connection
    try:
        await _client.admin.command("ping")
        print(f"✅ MongoDB connected: {db_name}")
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        raise


async def close_db():
    global _client
    if _client:
        _client.close()
        print("MongoDB connection closed.")


def get_db():
    """Returns the database instance. Call after connect_db()."""
    if _db is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return _db


def get_collection(name: str):
    """Shortcut to get a collection."""
    return get_db()[name]
