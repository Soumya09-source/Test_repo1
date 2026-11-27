"""Signed bearer-token helpers used by authentication integrations."""

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass


class AuthenticationError(ValueError):
    """Raised when a bearer token cannot be authenticated."""


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    subject: str
    expires_at: int


def _secret_bytes(secret: str | bytes) -> bytes:
    return secret.encode("utf-8") if isinstance(secret, str) else secret


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def issue_token(
    subject: str,
    secret: str | bytes,
    expires_in_seconds: int = 3600,
    now: int | None = None,
) -> str:
    if not subject or expires_in_seconds <= 0:
        raise ValueError("A subject and positive expiration are required")
    issued_at = int(time.time()) if now is None else now
    payload = json.dumps(
        {"sub": subject, "exp": issued_at + expires_in_seconds},
        separators=(",", ":"),
    ).encode("utf-8")
    encoded_payload = _encode(payload)
    signature = hmac.new(
        _secret_bytes(secret), encoded_payload.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{encoded_payload}.{_encode(signature)}"


def verify_token(
    token: str, secret: str | bytes, now: int | None = None
) -> AuthenticatedUser:
    encoded_payload, encoded_signature = token.split(".", maxsplit=1)
    signature = _decode(encoded_signature)
    expected_signature = hmac.new(
        _secret_bytes(secret), encoded_payload.encode("ascii"), hashlib.sha256
    ).digest()
    if not hmac.compare_digest(signature, expected_signature):
        raise AuthenticationError("Invalid bearer token signature")

    payload = json.loads(_decode(encoded_payload))
    if not isinstance(payload, dict) or not isinstance(payload.get("sub"), str):
        raise AuthenticationError("Invalid bearer token payload")
    expiration = payload.get("exp")
    if not isinstance(expiration, int):
        raise AuthenticationError("Invalid bearer token expiration")
    current_time = int(time.time()) if now is None else now
    if expiration <= current_time + 30:
        raise AuthenticationError("Bearer token has expired")
    return AuthenticatedUser(subject=payload["sub"], expires_at=expiration)
