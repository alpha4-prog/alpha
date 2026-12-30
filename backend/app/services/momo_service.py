import uuid

import httpx

from ..config.env import settings
from ..utils import normalize_phone


class PaymentProviderError(RuntimeError):
    pass


class MomoProvider:
    """Mobile money collection adapter.

    PAYMENT_PROVIDER=mock    -> no network call; the customer confirms in the demo modal.
    PAYMENT_PROVIDER=paypack -> Paypack cash-in (collections) using the documented agent API:
        POST {PAYPACK_BASE_URL}/auth/agents/authorize
        POST {PAYPACK_BASE_URL}/transactions/cashin   {amount, number}
        GET  {PAYPACK_BASE_URL}/transactions/find/{ref}
    """

    def __init__(self) -> None:
        self.provider = settings.payment_provider
        self._token: str | None = None

    def initiate_collection(self, payment_ref: str, amount: int, phone: str) -> dict:
        normalized = normalize_phone(phone)
        if settings.mock_payments:
            return {
                "provider": "mock",
                "provider_ref": f"SIM-{payment_ref}",
                "status": "pending",
                "simulated": True,
                "raw": {
                    "simulated": True,
                    "amount": amount,
                    "phone": normalized,
                    "hint": "Use the demo confirm button to approve or decline this payment.",
                },
            }
        return self._paypack_cashin(payment_ref, amount, normalized)

    def _authorize(self) -> str:
        if self._token:
            return self._token
        if not (settings.paypack_client_id and settings.paypack_client_secret):
            raise PaymentProviderError("Paypack credentials are not configured.")
        url = f"{settings.paypack_base_url.rstrip('/')}/auth/agents/authorize"
        try:
            response = httpx.post(
                url,
                json={
                    "client_id": settings.paypack_client_id,
                    "client_secret": settings.paypack_client_secret,
                },
                timeout=15.0,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise PaymentProviderError(f"Paypack authorization failed: {exc}") from exc
        token = data.get("access")
        if not token:
            raise PaymentProviderError("Paypack authorization did not return an access token.")
        self._token = str(token)
        return self._token

    def _paypack_cashin(self, payment_ref: str, amount: int, phone: str) -> dict:
        token = self._authorize()
        url = f"{settings.paypack_base_url.rstrip('/')}/transactions/cashin"
        headers = {"Authorization": f"Bearer {token}"}
        if settings.paypack_webhook_mode:
            headers["X-Webhook-Mode"] = settings.paypack_webhook_mode
        try:
            response = httpx.post(url, json={"amount": int(amount), "number": phone}, headers=headers, timeout=20.0)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise PaymentProviderError(f"Paypack cash-in request failed: {exc}") from exc
        ref = data.get("ref") or data.get("reference") or data.get("id")
        if not ref:
            raise PaymentProviderError("Paypack did not return a transaction reference.")
        return {
            "provider": "paypack",
            "provider_ref": str(ref),
            "status": normalize_provider_status(data.get("status")),
            "simulated": False,
            "raw": data,
        }

    def find_transaction(self, provider_ref: str) -> dict:
        if settings.mock_payments:
            raise PaymentProviderError("find_transaction is not used in mock mode.")
        token = self._authorize()
        url = f"{settings.paypack_base_url.rstrip('/')}/transactions/find/{provider_ref}"
        try:
            response = httpx.get(url, headers={"Authorization": f"Bearer {token}"}, timeout=15.0)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise PaymentProviderError(f"Paypack transaction lookup failed: {exc}") from exc
        status = normalize_provider_status(data.get("status"))
        return {"status": status, "raw": data, "provider_ref": provider_ref}


def normalize_provider_status(raw: str | None) -> str:
    value = (raw or "pending").lower()
    if value in {"successful", "success", "succeeded", "completed"}:
        return "successful"
    if value in {"failed", "failure", "cancelled", "canceled", "error"}:
        return "failed"
    return "pending"


momo_provider = MomoProvider()
