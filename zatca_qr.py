"""zatca-qr: encode and decode ZATCA e-invoice QR payloads (TLV + Base64).

Phase 1 scope: tags 1-5 (seller name, VAT number, timestamp, total, VAT total).
Tags 6-9 (Phase 2 cryptographic stamp) are preserved as raw bytes when decoding.
"""

import base64
import binascii
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

__all__ = ["encode", "decode", "ZatcaQRError"]

MAX_QR_CHARS = 500  # Base64 payload limit in the ZATCA spec
_NAMES = {1: "seller_name", 2: "vat_number", 3: "timestamp", 4: "total", 5: "vat_total"}


class ZatcaQRError(ValueError):
    """Raised when a QR payload is invalid or cannot be built."""


def _money(value) -> str:
    try:
        return str(Decimal(str(value)).quantize(Decimal("0.01")))
    except InvalidOperation:
        raise ZatcaQRError(f"invalid amount: {value!r}")


def _timestamp(value) -> str:
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc)
        return value.strftime("%Y-%m-%dT%H:%M:%S") + ("Z" if value.tzinfo else "")
    try:
        datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise ZatcaQRError(f"invalid ISO 8601 timestamp: {value!r}")
    return str(value)


def _vat_number(value) -> str:
    value = str(value)
    # 15 digits, starting and ending with 3 (verify against the official ZATCA docs)
    if not re.fullmatch(r"3\d{13}3", value):
        raise ZatcaQRError("VAT number must be 15 digits, starting and ending with 3")
    return value


def encode(seller_name, vat_number, timestamp, total, vat_total) -> str:
    """Build the Base64 TLV string to put inside the QR code."""
    if not str(seller_name).strip():
        raise ZatcaQRError("seller name is required")
    values = [
        str(seller_name),
        _vat_number(vat_number),
        _timestamp(timestamp),
        _money(total),
        _money(vat_total),
    ]
    out = bytearray()
    for tag, text in enumerate(values, start=1):
        raw = text.encode("utf-8")
        if len(raw) > 255:  # length is stored in one byte
            raise ZatcaQRError(f"tag {tag} is longer than 255 bytes")
        out += bytes([tag, len(raw)]) + raw
    payload = base64.b64encode(bytes(out)).decode("ascii")
    if len(payload) > MAX_QR_CHARS:
        raise ZatcaQRError("QR payload exceeds 500 characters")
    return payload


def decode(payload: str) -> dict:
    """Parse a Base64 TLV payload. Tags 1-5 return named text fields;
    other tags return raw bytes under 'tag_N'. Raises ZatcaQRError if malformed."""
    try:
        data = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        raise ZatcaQRError("payload is not valid Base64")
    result, i = {}, 0
    while i < len(data):
        if i + 2 > len(data):
            raise ZatcaQRError("truncated TLV header")
        tag, length = data[i], data[i + 1]
        value = data[i + 2 : i + 2 + length]
        if len(value) != length:
            raise ZatcaQRError(f"tag {tag} is truncated")
        if tag in _NAMES:
            try:
                result[_NAMES[tag]] = value.decode("utf-8")
            except UnicodeDecodeError:
                raise ZatcaQRError(f"tag {tag} is not valid UTF-8")
        else:
            result[f"tag_{tag}"] = value
        i += 2 + length
    missing = [n for n in _NAMES.values() if n not in result]
    if missing:
        raise ZatcaQRError(f"missing mandatory fields: {', '.join(missing)}")
    return result
