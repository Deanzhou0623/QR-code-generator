# Spec 005: CDN Edge Cache Strategy

## Context

Redis reduces database load, but all redirect requests still reach the origin API server.

Current high-scale redirect path:

```txt
Phone / Browser
  -> GET /r/{token}
  -> Origin API Server
  -> Redis
  -> Database fallback
  -> 302 redirect
```

Redis helps reduce database reads, but it does not reduce the number of requests reaching the origin API server.

In an extremely hot campaign scenario, one QR code may receive very high scan traffic from many geographic regions.

Example:

```txt
Total redirect traffic = 50,000 QPS
```

Without CDN:

```txt
50,000 QPS still reaches the origin API server.
```

With CDN edge cache:

Hot redirect responses can be served near users at CDN edge locations.
Only cache misses or expired entries reach the origin.

CloudFront can cache HTTP 3xx responses according to distribution settings and response headers, and `Cache-Control` is the standard header used to control how browsers and shared caches store/reuse responses.

## Goal

Design CDN caching behavior for `GET /r/{token}`.

The main goal is to reduce origin API server traffic for extremely hot QR code redirect tokens.

CDN should cache safe redirect responses at the edge when appropriate.

## Why Add CDN If Redis Already Exists?

Redis and CDN solve different bottlenecks.

### Redis

Redis sits behind the origin API server.

It reduces database load.

```txt
Origin API Server
  -> Redis cache hit
  -> no database read
```

Redis does not reduce the number of requests reaching the origin API server.

### CDN

CDN sits in front of the origin API server, closer to users.

It reduces origin API server traffic.

```txt
Phone / Browser
  -> CDN edge cache hit
  -> 302 redirect returned from edge
  -> origin API server not reached
```

CDN is useful when:

1. A few campaign QR codes are extremely hot.
2. Users are geographically distributed.
3. Origin API servers receive too much redirect traffic.
4. Redirect responses can tolerate a short freshness delay.
5. Reducing user-perceived latency is important.

In short:

Redis protects the database.
CDN protects the origin API server.

## Scope

This spec focuses on response headers and architecture documentation.

Implementation may add configurable Cache-Control headers to redirect responses.

In scope:

- `Cache-Control` headers for active redirects
- Short/no-store cache policy for `404` and `410` responses
- CDN purge requirement documentation
- Explanation of CDN trade-offs
- Tests for response headers

Out of scope:

- Do not integrate real Cloudflare or CloudFront API yet.
- Do not add analytics log ingestion yet.
- Do not remove Redis.
- Do not cache QR image responses in this spec.
- Do not change QR image generation.
- Do not change token generation.

## Requirements

### 1. Active Redirect Cache Header

For active redirect responses:

```txt
GET /r/{token}
  -> 302 Found
  -> Location: original_url
```

Add configurable cache headers.

Default policy:

```http
Cache-Control: public, max-age=300, stale-while-revalidate=60
```

Meaning:

- `public`: shared caches such as CDN may cache the response.
- `max-age=300`: response is fresh for 300 seconds.
- `stale-while-revalidate=60`: cache may serve a stale response briefly while revalidating in the background.

MDN explains that `Cache-Control` controls how browsers and shared caches store responses, and `max-age` controls how long a cached response is fresh.

### 2. Unknown Token Cache Policy

For unknown tokens:

```txt
GET /r/unknown-token
  -> 404 Not Found
```

Use a short TTL or no-store.

Recommended default:

```http
Cache-Control: no-store
```

Alternative for bot-heavy traffic:

```http
Cache-Control: public, max-age=30
```

Reason:

Caching unknown tokens for a short time can reduce repeated invalid-token requests, but long TTL is risky because the token may be created later.

### 3. Deleted Token Cache Policy

For deleted tokens:

```txt
GET /r/{deleted_token}
  -> 410 Gone
```

Use short TTL or no-store.

Recommended default:

```http
Cache-Control: no-store
```

Alternative:

```http
Cache-Control: public, max-age=60
```

Reason:

Deleted tokens should not continue redirecting.

If product requirements say deletion is permanent, a short CDN cache for 410 Gone may be acceptable.

### 4. CDN Purge Requirement

When the original URL is updated or the QR code is deleted, production should purge the CDN cache for:

```txt
/r/{token}
```

Cloudflare supports cache purging, including targeted purges such as purge by URL or prefix, so production systems can remove specific cached entries after updates.

Update flow in production:

```txt
PATCH /v1/qr-codes/{token}
  -> update database
  -> delete Redis key redirect:{token}
  -> purge CDN cache for /r/{token}
  -> return updated QR code metadata
```

Delete flow in production:

```txt
DELETE /v1/qr-codes/{token}
  -> set is_deleted = true in database
  -> delete Redis key redirect:{token}
  -> purge CDN cache for /r/{token}
  -> return { "status": "deleted" }
```

For this spec, only document the purge requirement.

Do not integrate Cloudflare or CloudFront API yet.

## CDN Cache Key

The CDN cache key for redirect should include:

- HTTP method: `GET`
- Host: production domain
- Path: `/r/{token}`

Example:

```txt
GET https://qr.example.com/r/abc123
```

There are no query parameters for the redirect endpoint in this spec.

## Trade-Offs

### Trade-Off 1: Lower Origin Load vs Freshness / Invalidation Complexity

CDN edge cache can reduce origin API server traffic because hot redirect responses can be served directly from edge locations.

Without CDN:

```txt
Phone / Browser
  -> Origin API Server
  -> Redis
  -> Database fallback
```

With CDN cache hit:

```txt
Phone / Browser
  -> CDN edge
  -> 302 redirect returned from CDN
  -> origin API server not reached
```

This improves scalability and latency, especially for hot campaign QR codes.

However, CDN caching introduces freshness and invalidation complexity.

Example stale redirect problem:

```txt
Old CDN cached response:
GET /r/abc123
302 Location: https://old-example.com

Database updated:
abc123 -> https://new-example.com

Until CDN TTL expires or purge completes:
users may still be redirected to https://old-example.com
```

Mitigation:

1. Use a suitable TTL.
2. Actively purge CDN cache on update/delete.
3. Use shorter TTL for QR codes that require fast updates.
4. Use longer TTL only for stable campaign QR codes.

Production update flow:

```txt
PATCH /v1/qr-codes/{token}
  -> update database
  -> delete Redis key redirect:{token}
  -> purge CDN cache for /r/{token}
  -> return updated QR code metadata
```

Production delete flow:

```txt
DELETE /v1/qr-codes/{token}
  -> set is_deleted = true in database
  -> delete Redis key redirect:{token}
  -> purge CDN cache for /r/{token}
  -> return { "status": "deleted" }
```

This means CDN gives better performance, but every update/delete must consider both Redis invalidation and CDN purge.

### Trade-Off 2: Less Origin Traffic vs Analytics Gap

If CDN serves a redirect from edge cache, the request may not reach the origin API server.

Example:

```txt
User scans QR code
  -> CDN cache hit
  -> CDN returns 302
  -> API server never sees request
  -> backend does not emit scan event
```

This creates an analytics gap.

Mitigation options:

- Use CDN logs.
- Use edge functions to emit analytics events.
- Use sampling for high-volume campaigns.
- Accept approximate analytics if exact tracking is not required.

This spec only documents the analytics gap.

It does not implement CDN log ingestion or edge analytics.

## Design Notes

CDN cache is useful for:

- Hot campaign QR codes
- Geographically distributed scans
- Reducing origin API server load
- Reducing user-perceived latency

CDN cache is risky for:

- QR codes requiring immediate URL updates
- QR codes that may be disabled quickly
- Exact real-time analytics
- Sensitive redirect destinations

Use CDN caching only when the product can tolerate short freshness delays.

## Tests

1. Active redirect includes expected Cache-Control header.
2. Active redirect still returns 302 Found.
3. Active redirect still includes the correct Location header.
4. Deleted token does not receive long cache TTL.
5. Unknown token does not receive long cache TTL.
6. Existing redirect behavior remains unchanged.
7. Redis cache behavior remains unchanged.
8. QR image endpoint behavior remains unchanged.

## Acceptance Criteria

- CDN behavior is documented.
- Headers are configurable.
- Active redirect responses include configurable cache headers.
- Unknown tokens do not receive long cache TTL.
- Deleted tokens do not receive long cache TTL.
- CDN purge requirement is documented for update/delete.
- Trade-offs are clearly explained.
- Existing redirect behavior remains unchanged.
- Redis is still used behind CDN for origin cache misses.
