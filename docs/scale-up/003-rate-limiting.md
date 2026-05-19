# Spec 003: Rate Limiting

## Context

The prototype currently has no rate limiting.

If someone abuses create/update endpoints using scripts, the backend may waste CPU, database writes, and token generation capacity.

However, legitimate high-volume redirect traffic should not be blocked by the same strict rules.

## Goal

Add application-level rate limiting for write-heavy and abuse-prone endpoints.

## Scope

Apply rate limiting to:

- `POST /v1/qr-codes`
- `PATCH /v1/qr-codes/{token}`
- `DELETE /v1/qr-codes/{token}`

Optional:

- `GET /v1/qr-codes/{token}`

Do not apply strict rate limiting to:

- `GET /r/{token}`

## Requirements

1. Add rate limiting middleware or dependency.
2. Use IP-based rate limiting for anonymous prototype.
3. Return `429 Too Many Requests` when the limit is exceeded.
4. Include a clear JSON error response.
5. Keep redirect path fast.

## Suggested Limits

For local prototype:

- Create QR code:
  20 requests per minute per IP

- Update QR code:
  30 requests per minute per IP

- Delete QR code:
  30 requests per minute per IP

## Out of Scope

- Do not add CDN/WAF.
- Do not add user account quota.
- Do not change Redis redirect cache.
- Do not add payment tiers.

## Design Notes

Application-level rate limiting gives more business context, but it is more expensive because the request already reached the origin server.

Infrastructure-level rate limiting at CDN/WAF/API Gateway is cheaper for large attacks.

This spec only implements application-level protection.

## Tests

1. Requests under the limit succeed.
2. Requests over the limit return `429`.
3. The `429` response includes an error message.
4. Redirect endpoint behavior remains unchanged.

## Acceptance Criteria

- Abuse-prone endpoints are protected.
- Existing redirect tests still pass.
