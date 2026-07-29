from fastapi import APIRouter
from config.database import get_db

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Simple health check endpoint.
    Visit http://localhost:8000/health to confirm the server
    and database connection are both working.
    """
    db_status = "unknown"
    try:
        db = get_db()
        await db.command("ping")
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {e}"

    return {
        "status": "ok",
        "service": "Baliraja AI",
        "database": db_status,
    }
