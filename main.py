from fastapi import FastAPI
from contextlib import asynccontextmanager
import uvicorn

from config.database import connect_db, close_db
from controllers.whatsapp_controller import router as whatsapp_router
from controllers.health_controller import router as health_router
from controllers.knowledge_controller import router as knowledge_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_db()
    print("✅ Baliraja AI started!")
    yield
    # Shutdown
    await close_db()
    print("👋 Baliraja AI stopped.")


app = FastAPI(
    title="Baliraja AI",
    description="WhatsApp AI Assistant for Maharashtra Farmers",
    version="1.0.0",
    lifespan=lifespan,
)

# Register routers
app.include_router(whatsapp_router, prefix="/webhook", tags=["WhatsApp"])
app.include_router(health_router, tags=["Health"])
app.include_router(knowledge_router, prefix="/knowledge", tags=["Knowledge Base (RAG)"])


@app.get("/")
async def root():
    return {"message": "🌾 Baliraja AI is running!", "status": "ok"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
