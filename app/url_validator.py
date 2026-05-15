from urllib.parse import urlparse, urlunparse

# TODO: populate with real blocked hosts (internal services, known-abusive domains, etc.)
BLOCKED_HOSTS: set[str] = set()

DEFAULT_PORTS = {"http": 80, "https": 443}


class InvalidURLError(ValueError):
    pass


def validate_and_normalize(url: str) -> str:
    # TODO: stricter hostname validation (IDN, IP literals, length limits).
    if not isinstance(url, str) or not url.strip():
        raise InvalidURLError("URL must be a non-empty string")

    parsed = urlparse(url.strip())

    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise InvalidURLError("URL must use http or https")

    if not parsed.hostname:
        raise InvalidURLError("URL must have a valid hostname")

    host = parsed.hostname.lower()
    if host in BLOCKED_HOSTS:
        raise InvalidURLError("URL host is blocked")

    netloc = host
    if parsed.port and parsed.port != DEFAULT_PORTS.get(scheme):
        netloc = f"{host}:{parsed.port}"

    if parsed.username or parsed.password:
        userinfo = parsed.username or ""
        if parsed.password:
            userinfo += f":{parsed.password}"
        netloc = f"{userinfo}@{netloc}"

    return urlunparse(
        (scheme, netloc, parsed.path or "", parsed.params, parsed.query, parsed.fragment)
    )
