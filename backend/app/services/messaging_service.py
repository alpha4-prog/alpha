import uuid

import httpx

from ..config.env import settings
from ..utils import normalize_phone


def send_whatsapp(to_phone: str, body: str) -> dict:
    """Send a WhatsApp text message through the Meta Cloud API, or log it in demo mode."""
    phone = normalize_phone(to_phone)
    if not (settings.whatsapp_token and settings.whatsapp_phone_number_id):
        return {
            "status": "simulated",
            "provider_ref": f"SIM-WA-{uuid.uuid4().hex[:10].upper()}",
            "channel": "whatsapp",
            "detail": "WhatsApp credentials are not set. Message was logged only.",
        }

    url = f"https://graph.facebook.com/{settings.whatsapp_api_version}/{settings.whatsapp_phone_number_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": f"250{phone[1:]}",
        "type": "text",
        "text": {"preview_url": False, "body": body},
    }
    headers = {"Authorization": f"Bearer {settings.whatsapp_token}", "Content-Type": "application/json"}
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=12.0)
        response.raise_for_status()
        data = response.json()
        provider_ref = None
        messages = data.get("messages") or []
        if messages:
            provider_ref = messages[0].get("id")
        return {"status": "sent", "provider_ref": provider_ref, "channel": "whatsapp", "detail": None}
    except (httpx.HTTPError, ValueError) as exc:
        return {
            "status": "failed",
            "provider_ref": None,
            "channel": "whatsapp",
            "detail": f"WhatsApp send failed: {exc}",
        }
