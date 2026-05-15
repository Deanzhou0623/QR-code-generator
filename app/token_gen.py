import hashlib
import secrets
import time

from sqlalchemy.orm import Session

from .models import QRCode

BASE62_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
HASH_PREFIX_BYTES = 8
TOKEN_LENGTH = 10
MAX_RETRIES = 5


def _base62_encode(n: int) -> str:
    if n == 0:
        return "0"
    chars = []
    while n > 0:
        n, rem = divmod(n, 62)
        chars.append(BASE62_ALPHABET[rem])
    return "".join(reversed(chars))


def _build_token(url: str, retry: int) -> str:
    # hash: first 8 bytes of SHA-256(url) → stable per-URL component
    digest = hashlib.sha256(url.encode("utf-8")).digest()[:HASH_PREFIX_BYTES]
    hash_int = int.from_bytes(digest, "big")

    # nonce: timestamp (ns) + retry counter + 64-bit random → uniqueness on collision
    nonce_int = (time.time_ns() ^ (retry << 48) ^ secrets.randbits(64)) & ((1 << 64) - 1)

    # XOR mixes both into a single 64-bit value so truncation keeps entropy from both.
    combined = hash_int ^ nonce_int
    encoded = _base62_encode(combined).rjust(TOKEN_LENGTH, "0")
    return encoded[:TOKEN_LENGTH]


def generate_token(db: Session, url: str) -> str:
    """Generate a unique base62 token derived from sha256(url) + nonce.

    The DB enforces uniqueness on the indexed `token` column; on collision we
    retry up to MAX_RETRIES with a fresh nonce.
    """
    for retry in range(MAX_RETRIES):
        token = _build_token(url, retry)
        exists = db.query(QRCode).filter(QRCode.token == token).first()
        if not exists:
            return token
    raise RuntimeError("Failed to generate a unique token after retries")
