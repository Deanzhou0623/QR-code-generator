# Spec 002: Redis Redirect Cache

## Context

The redirect endpoint currently looks up the token in the database for every scan.

In a campaign scenario, redirect QPS may grow from 1,000 QPS to 50,000 QPS.

If every redirect request reads from the database, the database becomes the first bottleneck.

## Goal

Reduce database reads on `GET /r/{token}` by adding Redis cache-aside for active redirect targets.

## Scope

This spec only modifies the redirect lookup flow and cache layer.

## Requirements

### Redirect Cache Flow

`GET /r/{token}`:

1. Check Redis using key:

   ```txt
   redirect:{token}
   ```

2. If Redis has a cached active URL:
   - Return `302 Found`.
   - Set `Location` to the cached original URL.
3. If Redis misses:
   - Query the database by token.
4. If the database row does not exist:
   - Return `404 Not Found`.
5. If the database row exists but `is_deleted = true`:
   - Return `410 Gone`.
6. If the database row exists and is active:
   - Write `original_url` to Redis with TTL.
   - Return `302 Found`.

## Redis Data

Redis should cache redirect target data only.

Example:

Key:

```txt
redirect:abc123
```

Value:

```txt
https://example.com
```

TTL:

```txt
300 seconds
```

Do not cache QR image options, QR image binary data, or full QR code metadata in Redis for this spec.

## Why Choose Write-Around / Cache-Aside

This project should use cache-aside, also known as lazy loading. In this pattern, the application checks the cache first. If the data is missing, it reads from the database and then writes the result into the cache. AWS describes lazy loading/cache-aside as loading data into the cache only when needed, while write-through updates the cache whenever the database is updated.

This QR code system is a good fit for cache-aside/write-around because redirect traffic is read-heavy:

- Create QR code: low QPS
- Update QR code: low QPS
- Delete QR code: low QPS
- Redirect scan: high QPS

A QR code may be created once but scanned thousands or millions of times. Therefore, it is more efficient to populate Redis only when a token is actually scanned instead of writing every created or updated QR code into Redis immediately.

Write-through is not the best default for this prototype because it updates the cache during every write operation, even for QR codes that may never be scanned. This can waste Redis memory and add unnecessary cache operations to the write path.

Cache-aside/write-around gives a better trade-off:

- Write path stays simple.
- Redis stores only tokens that are actually scanned.
- Hot campaign tokens naturally enter the cache.
- Database remains the source of truth.
- Cache misses are acceptable because the backend can fall back to the database.

The trade-off is that the first scan after cache expiry or eviction may hit the database. This is acceptable because repeated scans of hot QR codes will be served from Redis after the first cache miss.

## Redis TTL Strategy

All Redis redirect keys should have a TTL.

Default TTL:

```txt
300 seconds
```

Reason:

TTL prevents old redirect values from staying in Redis forever. It also helps cold keys naturally disappear over time.

For high-volume campaign QR codes, TTL can be increased later, for example:

- 1 hour to 24 hours

Longer TTL improves cache hit rate, but it increases stale-cache risk if the original URL changes and cache invalidation fails.

For this spec, start with `300 seconds`.

## Redis Eviction Policy

Redis is used only as a cache. The database remains the source of truth.

In production, Redis should have a memory limit and an eviction policy. Redis documentation explains that once Redis reaches the configured `maxmemory` limit, it can evict keys according to the selected eviction policy. Redis supports policies such as `allkeys-lru`, `allkeys-lfu`, `volatile-lru`, `volatile-lfu`, and `noeviction`.

Recommended production policy:

```txt
maxmemory-policy allkeys-lfu
```

This means Least Frequently Used.

Reason:

QR code campaign traffic often has consistent hot keys. A small number of campaign QR codes may receive most of the scans, while many normal QR codes may receive very little traffic.

Example:

```txt
10 campaign QR codes -> 90% of scans
many normal QR codes -> low scan traffic
```

LFU means Least Frequently Used. It helps Redis keep frequently accessed redirect keys in memory and evict low-frequency cold keys first when memory is full.

- TTL = time-based expiration
- LFU = memory-pressure-based eviction

## Cache Invalidation

### Update QR Code URL

When the URL is updated, the backend must invalidate Redis for that token.

`PATCH /v1/qr-codes/{token}`:

1. Validate and normalize the new URL.
2. Update `original_url` in the database.
3. Delete Redis key:

   ```txt
   redirect:{token}
   ```

4. Return updated QR code metadata.

Reason:

If Redis is not invalidated, users may continue to be redirected to the old URL until the TTL expires.

### Delete QR Code

When the QR code is soft deleted, the backend must remove the Redis cache entry.

`DELETE /v1/qr-codes/{token}`:

1. Set `is_deleted = true` in the database.
2. Delete Redis key:

   ```txt
   redirect:{token}
   ```

3. Return:

   ```json
   {
     "status": "deleted"
   }
   ```

Reason:

Deleted QR codes must return 410 Gone, not continue redirecting from a stale Redis value.

## Redis Failure Handling

Redis is a cache, not the source of truth.

If Redis read fails:

- Log a warning.
- Fall back to database lookup.

If Redis write fails:

- Log a warning.
- Still return the correct redirect response.

If Redis delete fails:

- Log a warning.
- Database update/delete should still succeed.

Redis failure should reduce performance, not break correctness.

## Out of Scope

- Do not add CDN.
- Do not add analytics.
- Do not add rate limiting.
- Do not change QR image generation.
- Do not cache QR image options.
- Do not change API response format.

## Design Notes

Use cache-aside/write-around because:

- Redirect traffic is read-heavy.
- URL updates are less frequent than scans.
- Cache can be populated on demand.
- Redis memory is used only for tokens that are actually scanned.
- Database remains the source of truth.

All Redis keys should have TTL.

For production memory management, use:

```txt
maxmemory-policy allkeys-lfu
```

This helps keep consistent hot campaign tokens in cache while TTL removes stale or cold keys over time.

## Tests

1. Active redirect returns 302.
2. First redirect on cache miss queries DB and writes Redis.
3. Second redirect uses Redis.
4. Unknown token returns 404.
5. Deleted token returns 410.
6. Updating a QR code URL invalidates Redis.
7. After update, redirect goes to the new URL.
8. Deleting a QR code invalidates Redis.
9. After delete, redirect returns 410.
10. Redis failure falls back to database and still returns correct behavior.

## Acceptance Criteria

- Existing tests still pass.
- Redis cache reduces database lookup for repeated active token redirects.
- Redis keys use TTL.
- Redis invalidates cache on update and delete.
- Redis failure does not break correctness.
- README explains how to run Redis locally.
- README documents the recommended Redis eviction policy: `allkeys-lfu`.
