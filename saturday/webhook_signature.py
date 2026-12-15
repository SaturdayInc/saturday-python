"""Verify a Saturday webhook delivery before trusting it.

Each delivery carries ``X-Saturday-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256>``, signed with
the webhook's secret over ``<t>.<raw body>``. See https://docs.saturday.fit/guides/webhooks.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any, Dict, List, Optional, Union

SIGNATURE_HEADER = "X-Saturday-Signature"
DEFAULT_TOLERANCE_SECONDS = 300


class WebhookSignatureError(ValueError):
    """The delivery's signature is missing, malformed, stale or does not match."""


def verify_webhook(
    payload: Union[bytes, str],
    signature_header: Optional[str],
    secret: str,
    *,
    tolerance: int = DEFAULT_TOLERANCE_SECONDS,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Check a delivery's signature and return its parsed JSON body.

    ``payload`` must be the raw request body exactly as received: re-serialized JSON will not
    match. ``signature_header`` is the ``X-Saturday-Signature`` header value. A timestamp more than
    ``tolerance`` seconds from now (300 by default, as the docs advise) is refused, which stops a
    captured delivery from being replayed later.

    Raises ``WebhookSignatureError`` when the delivery cannot be trusted.
    """
    if not secret:
        raise WebhookSignatureError("secret is empty")
    if not signature_header:
        raise WebhookSignatureError(f"missing {SIGNATURE_HEADER} header")
    if isinstance(payload, str):
        raw = payload.encode("utf-8")
    elif isinstance(payload, (bytes, bytearray)):
        raw = bytes(payload)
    else:
        raise TypeError("payload must be the raw request body as bytes or str")

    timestamp: Optional[str] = None
    signatures: List[str] = []
    for part in signature_header.split(","):
        key, sep, value = part.strip().partition("=")
        if not sep:
            continue
        if key == "t":
            timestamp = value
        elif key == "v1":
            signatures.append(value)
    if timestamp is None or not (timestamp.isascii() and timestamp.isdigit()) or not signatures:
        raise WebhookSignatureError("malformed signature header")

    current = time.time() if now is None else now
    if abs(current - int(timestamp)) > tolerance:
        raise WebhookSignatureError("timestamp outside the tolerance window")

    expected = hmac.new(secret.encode("utf-8"), timestamp.encode("ascii") + b"." + raw, hashlib.sha256).hexdigest().encode("ascii")
    if not any(hmac.compare_digest(expected, candidate.lower().encode("utf-8")) for candidate in signatures):
        raise WebhookSignatureError("signature does not match")

    try:
        body = json.loads(raw)
    except ValueError as error:
        raise WebhookSignatureError("body is not valid JSON") from error
    if not isinstance(body, dict):
        raise WebhookSignatureError("body is not a JSON object")
    return body
