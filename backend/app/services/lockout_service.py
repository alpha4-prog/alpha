import hashlib
import hmac
import json
import uuid

import httpx

from ..config.env import settings


class LockoutError(RuntimeError):
    pass


def _sign(body: bytes) -> str:
    return hmac.new(settings.mdm_webhook_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def send_lockout_command(action: str, device_identifier: str, contract_ref: str, reason: str = "") -> dict:
    """Send a lock or unlock command to the MDM gateway.

    mock: records the command locally and returns a synthetic reference.
    webhook: POSTs a signed JSON command to MDM_WEBHOOK_URL.
    """
    if action not in {"lock", "unlock"}:
        raise ValueError("Action must be 'lock' or 'unlock'.")

    payload = {
        "action": action,
        "device_identifier": device_identifier,
        "contract_reference": contract_ref,
        "reason": reason,
        "requested_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    }

    if settings.mock_lockout:
        return {
            "success": True,
            "simulated": True,
            "provider_ref": f"SIM-MDM-{action.upper()}-{uuid.uuid4().hex[:10].upper()}",
            "payload": payload,
        }

    if not settings.mdm_webhook_url:
        raise LockoutError("MDM_WEBHOOK_URL is not configured.")

    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    headers = {"Content-Type": "application/json", "X-Kora-Signature": _sign(body)}
    try:
        response = httpx.post(settings.mdm_webhook_url, content=body, headers=headers, timeout=12.0)
        response.raise_for_status()
        data = response.json() if response.content else {}
    except (httpx.HTTPError, ValueError) as exc:
        raise LockoutError(f"MDM gateway call failed: {exc}") from exc

    return {
        "success": True,
        "simulated": False,
        "provider_ref": str(data.get("reference") or data.get("id") or uuid.uuid4().hex[:12]),
        "payload": data,
    }
