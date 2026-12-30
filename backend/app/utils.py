import re
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import UploadFile

from .config.env import settings

KIGALI = ZoneInfo("Africa/Kigali")
PHONE_RE = re.compile(r"^07[2389]\d{7}$")
NID_RE = re.compile(r"^\d{16}$")
ALLOWED_UPLOADS = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}


def kigali_now() -> datetime:
    return datetime.now(KIGALI)


def kigali_today() -> date:
    return kigali_now().date()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_phone(raw: str | None) -> str:
    """Return a Rwanda mobile number as 07XXXXXXXX. Accepts +250, 250 and 9-digit inputs."""
    if not raw:
        raise ValueError("Phone number is required.")
    digits = re.sub(r"\D", "", str(raw))
    if digits.startswith("250") and len(digits) == 12:
        digits = "0" + digits[3:]
    elif len(digits) == 9 and digits.startswith("7"):
        digits = "0" + digits
    if not PHONE_RE.match(digits):
        raise ValueError("Enter a valid Rwanda mobile number, for example 0788 123 456.")
    return digits


def normalize_national_id(raw: str | None) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if not NID_RE.match(digits):
        raise ValueError("National ID must have 16 digits.")
    return digits


def to_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def iso(value: datetime | date | None) -> str | None:
    return value.isoformat() if value is not None else None


async def save_upload(upload: UploadFile | None, prefix: str) -> str | None:
    """Validate and save an uploaded ID or MoMo statement. Returns the stored filename."""
    if upload is None or not upload.filename:
        return None
    content_type = (upload.content_type or "").lower()
    if content_type not in ALLOWED_UPLOADS:
        raise ValueError("Upload must be a JPG, PNG, WEBP or PDF file.")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = await upload.read(max_bytes + 1)
    if not data:
        raise ValueError("The uploaded file is empty.")
    if len(data) > max_bytes:
        raise ValueError(f"Upload must be {settings.max_upload_mb} MB or smaller.")
    ext = ALLOWED_UPLOADS[content_type]
    directory = Path(settings.upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{prefix}-{uuid.uuid4().hex}{ext}"
    (directory / filename).write_bytes(data)
    return filename
