import hashlib
import hmac
import json

import pytest

from saturday import WebhookSignatureError, verify_webhook

SECRET = "whsec_example"
BODY = json.dumps({"id": "evt_1", "type": "webhook.test", "created_at": 1700000000}).encode()
NOW = 1700000100


def _header(body=BODY, secret=SECRET, t=NOW):
    sig = hmac.new(secret.encode(), f"{t}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={t},v1={sig}"


def test_valid_delivery_returns_the_event():
    assert verify_webhook(BODY, _header(), SECRET, now=NOW)["type"] == "webhook.test"


def test_str_body_is_accepted():
    assert verify_webhook(BODY.decode(), _header(), SECRET, now=NOW)["id"] == "evt_1"


def test_any_of_several_v1_values_may_match():
    header = "t=%d,v1=%s,v1=%s" % (NOW, "0" * 64, _header().split("v1=")[1])
    assert verify_webhook(BODY, header, SECRET, now=NOW)["id"] == "evt_1"


@pytest.mark.parametrize(
    "body, header, secret, now",
    [
        (BODY, _header(secret="whsec_other"), SECRET, NOW),  # wrong secret
        (BODY + b" ", _header(), SECRET, NOW),  # body changed after signing
        (BODY, _header(), SECRET, NOW + 301),  # stale
        (BODY, _header(), SECRET, NOW - 301),  # from the future
        (BODY, None, SECRET, NOW),  # no header
        (BODY, "v1=abc", SECRET, NOW),  # no timestamp
        (BODY, f"t={NOW}", SECRET, NOW),  # no signature
        (BODY, "t=abc,v1=abc", SECRET, NOW),  # bad timestamp
        (BODY, _header(), "", NOW),  # no secret
    ],
)
def test_untrusted_delivery_is_refused(body, header, secret, now):
    with pytest.raises(WebhookSignatureError):
        verify_webhook(body, header, secret, now=now)


def test_signed_non_json_body_is_refused():
    with pytest.raises(WebhookSignatureError):
        verify_webhook(b"not json", _header(body=b"not json"), SECRET, now=NOW)


def test_uppercase_v1_digest_is_accepted():
    sig = _header().split("v1=")[1].upper()
    assert verify_webhook(BODY, f"t={NOW},v1={sig}", SECRET, now=NOW)["id"] == "evt_1"


@pytest.mark.parametrize("header", [f"t={NOW},v1=café", "t=١٢٣,v1=abc"])
def test_non_ascii_header_values_raise_signature_error(header):
    with pytest.raises(WebhookSignatureError):
        verify_webhook(BODY, header, SECRET, now=NOW)


def test_parsed_dict_payload_raises_type_error():
    with pytest.raises(TypeError):
        verify_webhook({"id": "evt_1"}, _header(), SECRET, now=NOW)  # type: ignore[arg-type]
