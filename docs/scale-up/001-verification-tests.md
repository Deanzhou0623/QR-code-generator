# Spec 001: Verification Tests

## Context

The initial QR Code Generator scaffold already exists.

Before adding caching, rate limiting, CDN behavior, or analytics, we need tests to lock down the current expected behavior.

## Goal

Add automated tests for the current prototype behavior.

## Scope

This spec only adds tests.

It should not refactor the architecture.
It should not add Redis, CDN, analytics, or rate limiting.

## Requirements

Add tests for:

1. Create QR code returns 200 and includes:
   - token
   - short_url
   - qr_code_url
   - original_url
   - created_at
   - updated_at

2. QR image endpoint returns:
   - 200 OK
   - Content-Type: image/png

3. Redirect endpoint returns 302 for active token.

4. Updating target URL changes where the same token redirects.

5. Deleting QR code returns success.

6. Redirecting a deleted token returns 410 Gone.

7. Redirecting an unknown token returns 404 Not Found.

8. Invalid URL creation returns 422 Unprocessable Entity.

## Out of Scope

- Do not add Redis.
- Do not add PostgreSQL.
- Do not change API response shape.
- Do not implement analytics.
- Do not add frontend.

## Tests

Create:

```txt
tests/
  test_qr_codes.py
  test_redirects.py
```

## Acceptance Criteria

- All tests pass.
- Existing API behavior remains unchanged.
- README includes a command for running tests.
