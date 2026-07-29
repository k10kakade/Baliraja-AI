from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from services import rag_service

router = APIRouter()


class AddKnowledgeRequest(BaseModel):
    text: str
    source: Optional[str] = "manual"
    category: Optional[str] = "general"


@router.post("/add")
async def add_knowledge(payload: AddKnowledgeRequest):
    chunks_added = await rag_service.add_document(
        text=payload.text,
        source=payload.source,
        category=payload.category,
    )
    return {"status": "ok", "chunks_added": chunks_added}


@router.get("/search")
async def search_knowledge(q: str, top_k: int = 3):
    chunks = await rag_service.retrieve_relevant_chunks(q, top_k=top_k)
    return {"query": q, "results_found": len(chunks), "chunks": chunks}