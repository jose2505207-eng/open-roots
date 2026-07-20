"""Module webhook HMAC verification (Slice B, B3).

Two signature styles are accepted on the same endpoint, matching the two
reference modules this platform integrates with today:

* AgaveField style: header ``X-Agave-Signature`` = hex SHA-256 HMAC of the raw
  request body.
* Keyline style: header ``X-Keyline-Signature`` or ``X-Openroots-Signature`` =
  ``t=<unix_ts>,v1=<hex hmac>`` (Stripe-style), where the HMAC is computed over
  ``f"{t}.{raw_body}"``. Requests whose timestamp is more than
  `KEYLINE_TOLERANCE_SECONDS` away from "now" are rejected.

Verification is against exactly ONE secret: the caller (the module-events
route) resolves the envelope's own `source` field to a single entry in
`Settings.module_webhook_secrets` before calling here. A signature must
verify against *that* module's secret specifically — a valid signature made
with a different module's secret is rejected, otherwise a party holding one
module's secret could impersonate any other module by simply claiming its
`source` in the envelope.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from collections.abc import Mapping

from fastapi import HTTPException

AGAVE_SIGNATURE_HEADER = "X-Agave-Signature"
KEYLINE_SIGNATURE_HEADERS = ("X-Keyline-Signature", "X-Openroots-Signature")
KEYLINE_TOLERANCE_SECONDS = 300


def _agave_digest(secret: str, raw_body: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def _keyline_digest(secret: str, timestamp: str, raw_body: bytes) -> str:
    signed_payload = f"{timestamp}.".encode() + raw_body
    return hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()


def _verify_agave(header_value: str, raw_body: bytes, secret: str) -> bool:
    expected = _agave_digest(secret, raw_body)
    return hmac.compare_digest(header_value.strip().lower(), expected)


def _parse_keyline_header(header_value: str) -> tuple[str, str] | None:
    parts = dict(item.split("=", 1) for item in header_value.split(",") if "=" in item)
    timestamp, signature = parts.get("t"), parts.get("v1")
    if timestamp is None or signature is None:
        return None
    return timestamp, signature


def _verify_keyline(header_value: str, raw_body: bytes, secret: str) -> bool:
    parsed = _parse_keyline_header(header_value)
    if parsed is None:
        return False
    timestamp, signature = parsed
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    if abs(time.time() - ts) > KEYLINE_TOLERANCE_SECONDS:
        return False
    expected = _keyline_digest(secret, timestamp, raw_body)
    return hmac.compare_digest(signature.strip().lower(), expected)


def verify_webhook_signature(raw_body: bytes, headers: Mapping[str, str], secret: str) -> None:
    """Raise `HTTPException(401)` unless one of the accepted signature styles
    verifies against `secret` — the single secret configured for the module
    that claims to have sent this event (see module docstring)."""
    agave_header = headers.get(AGAVE_SIGNATURE_HEADER)
    if agave_header and _verify_agave(agave_header, raw_body, secret):
        return

    for header_name in KEYLINE_SIGNATURE_HEADERS:
        keyline_header = headers.get(header_name)
        if keyline_header and _verify_keyline(keyline_header, raw_body, secret):
            return

    raise HTTPException(status_code=401, detail="invalid or missing webhook signature")


__all__ = ["verify_webhook_signature"]
