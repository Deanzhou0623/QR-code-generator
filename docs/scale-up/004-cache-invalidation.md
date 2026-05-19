# Spec 004: Cache Invalidation

## Context

The Redis redirect cache stores active token-to-URL mappings.

When a user updates or deletes a QR code, the cached redirect URL may become stale.

## Goal

Ensure update and delete operations invalidate Redis cache correctly.

## Scope

Modify:

- `PATCH /v1/qr-codes/{token}`
- `DELETE /v1/qr-codes/{token}`
- Redirect cache helper

## Requirements

### On Update

When `PATCH /v1/qr-codes/{token}` updates `original_url`:

1. Validate and normalize the new URL.
2. Update the database.
3. Delete Redis key:

   ```txt
   redirect:{token}
   ```

4. Return updated QR code metadata.

### On Delete

When `DELETE /v1/qr-codes/{token}` soft deletes the row:

1. Set `is_deleted = true` in the database.
2. Delete Redis key:

   ```txt
   redirect:{token}
   ```

3. Return:

   ```json
   { "status": "deleted" }
   ```

### Failure Handling

If Redis delete fails:

- Database update should still succeed.
- Log a warning.
- Do not fail the user request unless Redis is required by config.

## Out of Scope

- Do not add CDN purge yet.
- Do not add analytics.
- Do not change token generation.
- Do not change QR image endpoint.

## Tests

1. Update invalidates Redis cache.
2. After update, redirect goes to new URL.
3. Delete invalidates Redis cache.
4. After delete, redirect returns 410.
5. Redis delete failure does not break DB update if cache is optional.

## Acceptance Criteria

- No stale redirect after update/delete in Redis-backed path.
- Existing API contract remains unchanged.
