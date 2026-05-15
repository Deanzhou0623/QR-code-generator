# QR Code Generator

Dynamic QR code service: users submit a URL and get back a QR code that encodes a short redirect (`/r/{token}`) controlled by this backend. The target URL can be updated or soft-deleted after the QR is shared. See `PROMPT.md` for the full spec.

## Stack

FastAPI · Uvicorn · SQLAlchemy · SQLite · Redis · `qrcode[pil]`

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# start redis locally (e.g. `redis-server` or `docker run -p 6379:6379 redis`)
uvicorn app.main:app --reload
```

Open http://localhost:8000/ for the demo page, or http://localhost:8000/docs for the OpenAPI UI.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/v1/qr-codes` | Create a QR code |
| GET | `/v1/qr-codes/{token}` | Get metadata |
| GET | `/v1/qr-codes/{token}/image` | PNG image (`border`, `size`, `color` query params) |
| PATCH | `/v1/qr-codes/{token}` | Update target URL (invalidates Redis) |
| DELETE | `/v1/qr-codes/{token}` | Soft delete (removes from Redis) |
| GET | `/r/{token}` | 302 redirect (Redis-first, DB fallback). 404 unknown, 410 deleted. |

## Scaffold Notes

Files marked with `TODO` comments are intentional stubs from the spec:

- `app/token_gen.py` — token alphabet/length tuning, retry behavior.
- `app/url_validator.py` — hostname rules and blocklist population.
- `app/cache.py` — Redis fault tolerance, tombstone strategy for deleted tokens.
- `app/routes.py` — image option bounds checking.
- `app/main.py` — replace inline HTML with a real frontend.
