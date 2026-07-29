from fastapi import APIRouter, Request, Form
from fastapi.responses import Response
from typing import Optional
from xml.sax.saxutils import escape

from services import ai_service, database_service

router = APIRouter()

# Twilio hard-limits a single WhatsApp message to ~1600 characters.
# We chunk on word boundaries and send each chunk as its own <Message>.
WHATSAPP_CHUNK_SIZE = 1500


def detect_query_type(message: str, has_image: bool) -> str:
    """Classify incoming message to route it correctly."""
    if has_image:
        return "disease"

    msg_lower = message.lower()

    greetings = ["hello", "hi", "नमस्कार", "हाय", "नमस्ते", "hey"]
    price_keywords = ["भाव", "किंमत", "price", "rate", "दर", "बाजार"]

    if any(g in msg_lower for g in greetings):
        return "greeting"
    if any(p in msg_lower for p in price_keywords):
        return "market_price"

    return "general"


def _split_into_chunks(text: str, size: int = WHATSAPP_CHUNK_SIZE) -> list:
    """Splits long text into WhatsApp-safe chunks on word boundaries."""
    if len(text) <= size:
        return [text]

    chunks = []
    remaining = text
    while len(remaining) > size:
        cut = remaining[:size].rsplit(" ", 1)[0] or remaining[:size]
        chunks.append(cut)
        remaining = remaining[len(cut):].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


def _build_twiml(message_text: str) -> str:
    """
    Builds a valid TwiML response for Twilio's WhatsApp webhook.
    Twilio REQUIRES this XML format for inbound-webhook replies — returning
    raw plain text (as before) is not valid TwiML, which is why messages
    were arriving incomplete/garbled.
    """
    chunks = _split_into_chunks(message_text)
    messages_xml = "".join(
        f"<Message>{escape(chunk)}</Message>" for chunk in chunks
    )
    return f'<?xml version="1.0" encoding="UTF-8"?><Response>{messages_xml}</Response>'


@router.post("")
async def receive_message(
    request: Request,
    Body: str = Form(default=""),
    From: str = Form(...),
    MediaUrl0: Optional[str] = Form(default=None),
    NumMedia: str = Form(default="0"),
):
    print(f"📩 Message from {From}: '{Body}' | Media: {NumMedia}")

    # check image
    has_image = int(NumMedia) > 0 and MediaUrl0 is not None

    # detect type
    query_type = detect_query_type(Body, has_image)

    # ── AI routing ─────────────────────────────
    if query_type == "greeting":
        ai_response = await ai_service.get_greeting()

    elif query_type == "disease":
        ai_response = await ai_service.analyze_crop_photo(MediaUrl0)

    elif query_type == "market_price":
        ai_response = await ai_service.get_market_price(Body)

    else:
        ai_response = await ai_service.get_marathi_answer(Body)

    # ── DB logging (non-blocking safe) ─────────
    try:
        await database_service.log_query(
            from_number=From,
            query_type=query_type,
            message=Body or f"[Image: {MediaUrl0}]",
            ai_response=ai_response,
        )
    except Exception as e:
        print(f"⚠️ DB log failed (ignored): {e}")

    # ── IMPORTANT: must return valid TwiML XML, not plain text ──
    twiml = _build_twiml(ai_response)
    return Response(content=twiml, media_type="application/xml;charset=utf-8",)