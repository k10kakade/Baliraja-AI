import os
import httpx
import base64
from dotenv import load_dotenv

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")


async def send_whatsapp_message(to_number: str, message: str) -> bool:
    """
    Sends a WhatsApp message via Twilio REST API (async).
    to_number format: "whatsapp:+91XXXXXXXXXX"
    Returns True on success, False on failure.
    """
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        print("⚠️ Twilio credentials missing in .env")
        return False

    # Basic auth: base64(accountSid:authToken)
    credentials = base64.b64encode(
        f"{TWILIO_ACCOUNT_SID}:{TWILIO_AUTH_TOKEN}".encode()
    ).decode()

    url = (
        f"https://api.twilio.com/2010-04-01/Accounts/"
        f"{TWILIO_ACCOUNT_SID}/Messages.json"
    )

    # Ensure number has whatsapp: prefix
    if not to_number.startswith("whatsapp:"):
        to_number = f"whatsapp:{to_number}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            resp = await client.post(
                url,
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data={
                    "From": TWILIO_WHATSAPP_FROM,
                    "To": to_number,
                    "Body": message,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            print(f"✅ WhatsApp sent to {to_number}: SID={data.get('sid')}")
            return True
        except httpx.HTTPStatusError as e:
            print(f"❌ Twilio error {e.response.status_code}: {e.response.text}")
            return False
        except Exception as e:
            print(f"❌ WhatsApp send failed: {e}")
            return False
