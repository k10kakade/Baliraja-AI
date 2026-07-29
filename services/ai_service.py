import os
import asyncio
import httpx
from dotenv import load_dotenv
from services import rag_service

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
)

# Twilio/WhatsApp hard limit per outbound message is 1600 characters.
WHATSAPP_CHAR_LIMIT = 1550

# Marathi (Devanagari) text uses far more tokens per visible character than
# English. 500 tokens was cutting answers off mid-sentence — raised so
# Gemini has enough budget to actually finish the thought.
MAX_OUTPUT_TOKENS = 3000

# Transient "model overloaded" (503) errors usually clear in a few seconds,
# so retry a couple of times before giving up.
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 2


async def _call_gemini(prompt: str) -> str:
    """
    Internal helper: sends a text prompt to Gemini and returns the response.
    Uses async httpx — no blocking calls. Retries on transient 503 errors and
    requests a generous token budget so Marathi answers don't get cut off.
    """
    if not GEMINI_API_KEY:
        return "⚠️ Gemini API key missing in .env file."

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "maxOutputTokens": MAX_OUTPUT_TOKENS,
            "temperature": 0.7,
        },
    }

    last_error_message = "माफ करा, तांत्रिक अडचण आली. थोड्या वेळाने प्रयत्न करा."

    for attempt in range(1, MAX_RETRIES + 1):
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.post(
                    GEMINI_URL,
                    params={"key": GEMINI_API_KEY},
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                resp.raise_for_status()
                data = resp.json()

                candidates = data.get("candidates", [])
                if not candidates:
                    return "माफ करा, उत्तर मिळाले नाही. पुन्हा प्रयत्न करा."

                candidate = candidates[0]
                parts = candidate.get("content", {}).get("parts", [])
                if not parts:
                    return "माफ करा, उत्तर रिकामे आहे."

                text = parts[0].get("text", "उत्तर मिळाले नाही.")

                # If Gemini still ran out of tokens, say so instead of
                # silently returning a half-finished sentence.
                if candidate.get("finishReason") == "MAX_TOKENS":
                    text = text.rstrip() + "\n\n…(उत्तर मोठे असल्यामुळे थोडक्यात थांबवले)"

                return _truncate_for_whatsapp(text)

            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                print(f"Gemini HTTP error: {status} - {e.response.text}")
                if status == 503 and attempt < MAX_RETRIES:
                    await asyncio.sleep(RETRY_BACKOFF_SECONDS * attempt)
                    continue
                if status == 503:
                    last_error_message = "माफ करा, सध्या AI service वर खूप लोड आहे. कृपया १-२ मिनिटांनी पुन्हा विचारा. 🙏"
                else:
                    last_error_message = "माफ करा, AI service सध्या उपलब्ध नाही."
                return last_error_message
            except Exception as e:
                print(f"Gemini error: {e}")
                return last_error_message

    return last_error_message


def _truncate_for_whatsapp(text: str) -> str:
    """WhatsApp/Twilio drops anything beyond ~1600 chars per message, so trim
    safely on a word boundary instead of letting it get cut server-side."""
    # Safety net: strip markdown bold even if Gemini ignores the
    # "no markdown" instruction in the prompt — WhatsApp doesn't render
    # ** as bold anyway, it just shows the raw asterisks, and it wastes tokens.
    text = text.replace("**", "")

    if len(text) <= WHATSAPP_CHAR_LIMIT:
        return text
    trimmed = text[:WHATSAPP_CHAR_LIMIT].rsplit(" ", 1)[0]
    return trimmed + "…"


async def get_marathi_answer(question: str) -> str:
    context_block = await rag_service.build_context_block(question)

    prompt = (
        "तुम्ही बळीराजा AI आहात — महाराष्ट्रातील शेतकऱ्यांचे AI मित्र.\n\n"
        "नियम:\n"
        "1. नेहमी साध्या मराठीत उत्तर द्या\n"
        "2. छोटे आणि स्पष्ट उत्तर द्या (100 शब्दांपेक्षा कमी)\n"
        "3. फक्त शेतीच्या विषयावर बोला\n"
        "4. Emojis वापरा\n"
        "5. खाली संदर्भ माहिती दिली असेल तर तिचा वापर करून उत्तर अचूक "
        "बनवा. संदर्भ नसेल तरी तुझ्या सामान्य ज्ञानाने उत्तर दे.\n"
        f"{context_block}\n"
        f"शेतकऱ्याचा प्रश्न: {question}"
    )
    return await _call_gemini(prompt)


async def analyze_crop_photo(image_url: str) -> str:
    """
    Analyze a crop disease from an image URL.
    Gemini 1.5 Flash can accept image URLs directly via inline_data or file_data.
    Here we pass the URL as text and ask Gemini to analyze (Vision model required
    for actual image analysis — upgrade to gemini-1.5-pro for production).
    """
    prompt = (
        "तुम्ही कृषी तज्ञ आहात.\n"
        f"शेतकऱ्याने पिकाचा फोटो पाठवला आहे: {image_url}\n\n"
        "मराठीत सांगा:\n"
        "🌱 पिकाचे नाव:\n"
        "🔴 रोग आहे का: (हो/नाही)\n"
        "🔍 रोगाचे नाव:\n"
        "💊 उपाय (औषध/फवारणी):\n"
        "⚠️ तातडी: (कमी/मध्यम/जास्त)\n"
        "💡 इतर सल्ला:"
    )
    return await _call_gemini(prompt)


async def get_market_price(message: str) -> str:
    """Returns estimated Maharashtra market prices for a crop."""
    prompt = (
        f"शेतकऱ्याने हा प्रश्न विचारला आहे: '{message}'\n\n"
        "पहिले पाऊल: या प्रश्नातून नक्की कोणत्या पिकाबद्दल विचारलं आहे ते ओळखा "
        "(उदा. Kanda/कांदा/onion = कांदा, ऊस/sugarcane वेगळं आहे — गोंधळ करू नका). "
        "जर पीक नीट ओळखता येत नसेल तरच फक्त त्याबाबत विचारा, अन्यथा गृहीत न धरता "
        "user ने जे पीक नाव/शब्द वापरला आहे त्याच पिकाबद्दलच उत्तर द्या.\n\n"
        "त्यानंतर महाराष्ट्रातील साधारण बाजारभाव साध्या मराठीत, खालील रचनेत, "
        "कोणतेही bold (**) किंवा markdown चिन्हे न वापरता, थोडक्यात (400 शब्दांच्या आत) सांगा:\n"
        "📊 पिकाचे नाव: (तुम्ही ओळखलेले पीक इथे लिहा)\n"
        "💰 साधारण भाव: ₹/क्विंटल\n"
        "📍 मुख्य बाजार: (नाशिक/पुणे/मुंबई)\n"
        "📈 आठवड्याचा trend: (वाढतोय/स्थिर/कमी होतोय)\n"
        "💡 सल्ला: (विकायचे की थांबायचे)\n\n"
        "Note: हे अंदाजे भाव आहेत — खरा भाव स्थानिक बाजारात बघा."
    )
    return await _call_gemini(prompt)


async def get_greeting() -> str:
    """Returns a welcome message."""
    return (
        "🙏 नमस्कार शेतकरी बांधू!\n\n"
        "मी बळीराजा AI — तुमचा शेती मित्र!\n\n"
        "मला विचारा:\n"
        "📸 पिकाचा फोटो पाठवा → रोग सांगतो\n"
        "💰 'कांद्याचा भाव' → बाजारभाव सांगतो\n"
        "🌱 कोणताही शेती प्रश्न विचारा\n\n"
        "बोला! मी तयार आहे 💪🌾"
    )