# Project Spec: QR Code Generator Platform

## Goal

Build a dynamic QR code generator platform.

A user submits a URL and receives a QR code image. The QR code encodes a short
URL controlled by our backend. When someone scans the QR code, the backend looks
up the token and redirects the user to the current original URL.

Because this is a dynamic QR code system, the user can update or delete the
target URL after the QR code has already been created.

## Tech Stack

- Python
- FastAPI
- Uvicorn
- SQLAlchemy
- SQLite for local development
- Redis for redirect cache
- qrcode[pil] for QR image generation

## Core Features

1. User can submit a URL and create a QR code.
2. Backend returns QR code metadata, including token, short URL, and QR image URL.
3. QR code image encodes the short redirect URL, not the original URL.
4. User can view QR code details.
5. User can update the QR code target URL.
6. User can soft delete the QR code.
7. When someone scans the QR code, the backend redirects to the original URL.
8. Unknown tokens return `404 Not Found`.
9. Deleted tokens return `410 Gone`.
10. Active tokens return `302 Found`.

## Page

Build one display page where the user can:

- Enter a URL and create a QR code.
- View created time, updated time, current URL, short URL, and QR code image.
- Edit the current QR code URL.
- Delete the QR code.

## API Design

Use RESTful API design.

### Create QR Code

`POST /v1/qr-codes`

Request:

```json
{
  "url": "https://example.com"
}
```

Response:

```json
{
  "token": "abc123",
  "short_url": "http://localhost:8000/r/abc123",
  "qr_code_url": "http://localhost:8000/v1/qr-codes/abc123/image",
  "original_url": "https://example.com",
  "created_at": "2026-05-14T12:00:00Z",
  "updated_at": "2026-05-14T12:00:00Z"
}
```

### Get QR Code Info

`GET /v1/qr-codes/{token}`

Response:

```json
{
  "token": "abc123",
  "short_url": "http://localhost:8000/r/abc123",
  "qr_code_url": "http://localhost:8000/v1/qr-codes/abc123/image",
  "original_url": "https://example.com",
  "is_deleted": false,
  "created_at": "2026-05-14T12:00:00Z",
  "updated_at": "2026-05-14T12:00:00Z"
}
```

### Get QR Code Image

`GET /v1/qr-codes/{token}/image?border=4&size=256&color=black`

Response:

- Status: `200 OK`
- Content-Type: `image/png`
- Body: PNG image binary blob

Image query parameters:

- `border`: QR code border size.
- `size`: output image width and height in pixels.
- `color`: QR code foreground color.

### Update QR Code URL

`PATCH /v1/qr-codes/{token}`

Request:

```json
{
  "url": "https://new-example.com"
}
```

Response:

```json
{
  "token": "abc123",
  "short_url": "http://localhost:8000/r/abc123",
  "qr_code_url": "http://localhost:8000/v1/qr-codes/abc123/image",
  "original_url": "https://new-example.com",
  "is_deleted": false,
  "created_at": "2026-05-14T12:00:00Z",
  "updated_at": "2026-05-14T12:10:00Z"
}
```

When the URL is updated, the backend must invalidate or update the Redis cache
for that token.

### Delete QR Code

`DELETE /v1/qr-codes/{token}`

Response:

```json
{
  "status": "deleted"
}
```

This endpoint should soft delete the QR code by setting `is_deleted = true`.
The database row should remain.

When the QR code is deleted, the backend must remove that token from Redis.

### Redirect

`GET /r/{token}`

Behavior:

- If token exists and is active: return `302 Found` and redirect to `original_url`.
- If token does not exist: return `404 Not Found`.
- If token is soft deleted: return `410 Gone`.

The QR code image should encode this redirect URL:

```txt
http://localhost:8000/r/{token}
```

It should not encode the original URL directly.

## Architecture Diagram

```txt
             create / read / update / delete
   client  <------------------------------->  backend service
                                                  |
                                                  |
                                                database


             scan QR code
   phone  ---------------->  /r/{token}  ---->  backend service
                                                  |
                                                  |
                                                redis
                                                  |
                                                  |
                                                database
```

## Redirect Cache Flow

1. User scans QR code.
2. Browser opens `/r/{token}`.
3. Backend checks Redis for the token.
4. If Redis has an active URL, backend returns `302` to the cached URL.
5. If Redis misses, backend looks up the token in the database.
6. If token is found and active, backend writes the URL to Redis and returns `302`.
7. If token does not exist, backend returns `404`.
8. If token is soft deleted, backend returns `410`.

Important: Redis should cache redirect data, not QR image options. QR image
generation is handled by the image endpoint.

## Data Schema

```txt
qr_codes {
  id: integer primary key
  token: string unique not null
  original_url: string not null
  is_deleted: boolean default false
  created_at: datetime
  updated_at: datetime
}
```

Future optional fields:

```txt
user_id: string
expires_at: datetime
scan_count: integer
```

## URL Validation

The backend should validate URLs before creating or updating a QR code.

Rules:

1. URL must use `http` or `https`.
2. URL must have a valid hostname.
3. Scheme and hostname should be normalized to lowercase.
4. Default ports should be removed.
5. Blocked or unsafe domains should be rejected.
6. Invalid URLs should return `422 Unprocessable Entity`.

## Token Generation

The backend should generate a short, URL-safe token.

Requirements:

1. Token must be unique.
2. Token should use URL-safe characters.
3. Token collision should be handled by retrying with a new random value.
4. Database should enforce uniqueness on the token column.

## Scaffold Requirements

The generated scaffold should include:

```txt
app/
  main.py
  routes.py
  models.py
  schemas.py
  database.py
  token_gen.py
  url_validator.py
  cache.py
requirements.txt
README.md
```

The scaffold should include TODOs for:

1. Token generation.
2. URL validation and normalization.
3. Redirect cache lookup flow.
4. QR image generation options.

## Verification

The prototype should pass these flows:

1. Create QR code returns `200` and includes token, short URL, QR image URL, and original URL.
2. QR image endpoint returns `200 image/png`.
3. Redirect endpoint returns `302` for active token.
4. Updating target URL changes where the same QR code redirects.
5. Deleting QR code returns success.
6. Redirecting a deleted token returns `410`.
7. Redirecting an unknown token returns `404`.
8. Invalid URL creation returns `422`.
