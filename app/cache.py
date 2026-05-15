from typing import Optional

import redis

REDIS_URL = "redis://localhost:6379/0"
CACHE_PREFIX = "qr:redirect:"
CACHE_TTL_SECONDS = 60 * 60 * 24  # 24h

# TODO: handle Redis connection failures gracefully (fall back to DB-only path).
_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)


def _key(token: str) -> str:
    return f"{CACHE_PREFIX}{token}"


def get_redirect(token: str) -> Optional[str]:
    # TODO: distinguish "cache miss" from "known-deleted" if we decide to
    # cache tombstones for soft-deleted tokens.
    try:
        return _client.get(_key(token))
    except redis.RedisError:
        return None


def set_redirect(token: str, url: str) -> None:
    try:
        _client.set(_key(token), url, ex=CACHE_TTL_SECONDS)
    except redis.RedisError:
        pass


def delete_redirect(token: str) -> None:
    try:
        _client.delete(_key(token))
    except redis.RedisError:
        pass
