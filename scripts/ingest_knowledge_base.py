"""
ingest_knowledge_base.py
─────────────────────────
Run this ONCE (and again any time you update data/knowledge_base.pdf) to
extract all farming knowledge from your PDF, embed it, and load it into
MongoDB so ai_service.py can retrieve it for RAG.

Run from the project ROOT folder (same folder as main.py):

    python scripts/ingest_knowledge_base.py
"""

import asyncio
import os
import sys
from typing import List

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

from pypdf import PdfReader  # noqa: E402

from config.database import connect_db, close_db, get_collection  # noqa: E402
from services import rag_service  # noqa: E402

DATA_FILE = os.path.join(PROJECT_ROOT, "data", "knowledge_base.pdf")


def extract_pages_text(pdf_path: str) -> List[str]:
    """Reads the PDF and returns a list of strings — one string per page."""
    reader = PdfReader(pdf_path)
    pages = []
    for page in reader.pages:
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(text)
    return pages


async def main():
    await connect_db()

    if not os.path.exists(DATA_FILE):
        print(f"❌ Could not find {DATA_FILE}")
        print("   Place your PDF at data/knowledge_base.pdf and try again.")
        await close_db()
        return

    print(f"📖 Reading PDF: {DATA_FILE}")
    pages = extract_pages_text(DATA_FILE)

    if not pages:
        print("❌ No readable text found in the PDF (it might be scanned images — needs OCR).")
        await close_db()
        return

    # Clear old knowledge chunks first, so re-running this script never
    # creates duplicates.
    collection = get_collection(rag_service.KB_COLLECTION)
    deleted = await collection.delete_many({})
    print(f"🗑️  Cleared {deleted.deleted_count} old knowledge chunks.")

    total_chunks = 0
    for i, page_text in enumerate(pages, start=1):
        title = f"knowledge_base.pdf - page {i}"
        print(f"📄 [{i}/{len(pages)}] Embedding: {title} ...")
        count = await rag_service.add_document(text=page_text, source=title, category="general")
        total_chunks += count

    print(f"\n✅ Done! {total_chunks} knowledge chunks stored in MongoDB.")
    await close_db()


if __name__ == "__main__":
    asyncio.run(main())