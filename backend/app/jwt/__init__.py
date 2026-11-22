import base64
import json
import hmac
import hashlib
import datetime
from typing import List


class ExpiredSignatureError(Exception):
    """Raised when a JWT token has expired."""

    pass


class InvalidTokenError(Exception):
    """Raised when a JWT token is invalid (bad format, signature, etc.)."""

    pass


def _b64url_encode(data: bytes) -> bytes:
    """Base64 URL‑safe encode without padding."""
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def _b64url_decode(data: str) -> bytes:
    """Base64 URL‑safe decode adding required padding."""
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def encode(payload: dict, key: str, algorithm: str = "HS256") -> str:
    """Encode a JWT token.

    Minimal implementation supporting only HS256. The ``payload`` must be JSON‑serialisable.
    ``key`` is the secret used for the HMAC signature.
    """
    if algorithm != "HS256":
        raise NotImplementedError("Only HS256 is supported in the bundled JWT implementation.")
    header = {"alg": algorithm, "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = header_b64 + b"." + payload_b64
    signature = hmac.new(key.encode(), signing_input, hashlib.sha256).digest()
    signature_b64 = _b64url_encode(signature)
    return (signing_input + b"." + signature_b64).decode()


def decode(token: str, key: str, algorithms: List[str] = None) -> dict:
    """Decode and verify a JWT token.

    Returns the payload as a dict if verification passes.
    Raises ``InvalidTokenError`` for malformed or bad signatures and ``ExpiredSignatureError``
    when the ``exp`` claim is present and in the past.
    """
    if algorithms is None:
        algorithms = ["HS256"]
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except ValueError:
        raise InvalidTokenError("Token must have exactly three parts")
    signing_input = f"{header_b64}.{payload_b64}".encode()
    # Decode header to check algorithm
    try:
        header = json.loads(_b64url_decode(header_b64))
    except Exception as exc:
        raise InvalidTokenError("Invalid header encoding") from exc
    alg = header.get("alg")
    if alg not in algorithms:
        raise InvalidTokenError(f"Algorithm {alg} not allowed")
    if alg != "HS256":
        raise InvalidTokenError("Only HS256 is supported")
    expected_sig = hmac.new(key.encode(), signing_input, hashlib.sha256).digest()
    expected_sig_b64 = _b64url_encode(expected_sig).decode()
    if not hmac.compare_digest(expected_sig_b64, signature_b64):
        raise InvalidTokenError("Signature verification failed")
    # Decode payload
    try:
        payload = json.loads(_b64url_decode(payload_b64))
    except Exception as exc:
        raise InvalidTokenError("Invalid payload encoding") from exc
    exp = payload.get("exp")
    if exp is not None:
        now_ts = datetime.datetime.utcnow().timestamp()
        try:
            exp_ts = float(exp)
        except Exception:
            raise InvalidTokenError("exp claim must be a timestamp")
        if now_ts > exp_ts:
            raise ExpiredSignatureError("Token has expired")
    return payload
