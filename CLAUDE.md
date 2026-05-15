# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Status

This repo currently contains only a project specification (`PROMPT.md`) — no source code has been written yet. The first implementation task is to scaffold the application described below. Read `PROMPT.md` for the full, authoritative spec (API shapes, response codes, validation rules, verification flows).

## Project: Dynamic QR Code Generator

Users submit a URL and receive a QR code that encodes a **short redirect URL controlled by this backend** (not the original URL). Scanning the QR hits `/r/{token}` and 302s to the current target. Because the QR encodes the token (not the target), the target URL can be updated or soft-deleted after the QR image has been printed/shared.

## Tech Stack

Python · FastAPI · Uvicorn · SQLAlchemy · SQLite (local dev) · Redis (redirect cache) · `qrcode[pil]` (image generation).

## Architecture

Two distinct request paths share one data model:

1. **CRUD path** (`/v1/qr-codes/...`): client ↔ FastAPI ↔ SQLite. Create/read/update/soft-delete QR records and serve the PNG image.
2. **Redirect path** (`/r/{token}`): phone scan → FastAPI → **Redis first, DB on miss** → 302. Status codes are semantic: `302` active, `404` unknown token, `410` soft-deleted.

**Cache invariants** (critical — easy to get wrong):
- Redis caches the **redirect target only**, not QR image options.
- On `PATCH`, update or invalidate the cached entry for that token.
- On `DELETE` (soft delete), remove the token from Redis. The DB row stays with `is_deleted=true`; subsequent redirects must return `410`, not 404 and not a stale 302.
- Cache miss → DB lookup → repopulate Redis only if active.

**QR image content**: the image MUST encode `http://localhost:8000/r/{token}`, never the user's original URL. This is what makes the QR "dynamic."

## Expected Scaffold

```
app/
  main.py          # FastAPI app, router mount, lifecycle
  routes.py        # /v1/qr-codes/* and /r/{token}
  models.py        # SQLAlchemy QRCode model
  schemas.py       # Pydantic request/response models
  database.py      # engine, session, init
  token_gen.py     # short URL-safe token + collision retry
  url_validator.py # scheme/host check, normalize, blocklist
  cache.py         # Redis get/set/delete for redirect targets
requirements.txt
README.md
```

Data model: `qr_codes(id, token UNIQUE NOT NULL, original_url, is_deleted DEFAULT false, created_at, updated_at)`.

## Implementation Rules (from spec)

- **URL validation**: only `http`/`https`; valid hostname required; lowercase scheme+host; strip default ports; honor a blocklist; invalid → `422`.
- **Token generation**: short, URL-safe, unique; on DB uniqueness violation, retry with a fresh random value; DB enforces the uniqueness constraint.
- **Image endpoint** accepts `border`, `size`, `color` query params and returns `image/png`.
- **Soft delete only** — never hard-delete the row.

## Verification

Before declaring the implementation done, exercise all eight flows listed under "Verification" in `PROMPT.md` (create → 200, image → 200 PNG, redirect active → 302, update changes redirect target, delete → success, deleted → 410, unknown → 404, invalid URL → 422).

## Common Commands (after scaffold exists)

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload          # dev server on :8000
# Redis must be running locally for the redirect path to hit cache
```

There is no test suite, lint config, or build script committed yet — add them as part of the implementation if needed, and update this file when you do.
