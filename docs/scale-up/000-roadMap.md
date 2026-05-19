# QR Code Generator Scale-Up Roadmap

## Context

The current QR Code Generator is a prototype.

Current architecture:

```txt
Client / Phone
  -> FastAPI Backend
  -> Database
```

The system supports:

- Create QR code
- Generate QR image
- Redirect by token
- Update original URL
- Soft delete QR code

## Scale-Up Goal

Evolve the prototype into a production-oriented dynamic QR code platform that can handle high redirect traffic, support analytics, and remain maintainable.

Target scenario:

A large brand campaign uses our QR code platform.

Redirect traffic grows from 1,000 QPS to 50,000 QPS.

## Main Bottleneck

Redirect traffic is read-heavy.

If every scan hits the database, the database becomes the first bottleneck.

The API server can scale horizontally, and 302 redirect responses are small, but database reads at 50K QPS are expensive.

## Scale-Up Phases

### Phase 1: Stabilize Prototype

Spec:

- 001-verification-tests.md

Goal:

Make sure the base prototype works before scaling.

Tasks:

- Add tests for create, image, redirect, update, delete
- Add invalid URL tests
- Add deleted token and unknown token tests

Status:

- Done. Skip this phase.

### Phase 2: Scale Redirect Path with Redis

Spec:

- 002-redirect-cache-redis.md

Goal:

Reduce database reads for redirect traffic.

Strategy:

Use Redis cache-aside.

Expected result:

If cache hit rate reaches 99%, database QPS drops from 50,000 to around 500.

### Phase 3: Add Rate Limiting

Spec:

- 003-rate-limiting.md

Goal:

Protect create/update/admin APIs from abuse.

Important distinction:

Rate limiting is useful for abuse control, but it does not solve legitimate 50K QPS campaign traffic.

### Phase 4: Cache Invalidation

Spec:

- 004-cache-invalidation.md

Goal:

Ensure URL updates and soft deletes do not keep redirecting to stale URLs.

Strategy:

On update/delete, invalidate Redis cache key.

### Phase 5: CDN Edge Cache

Spec:

- 005-cdn-edge-cache.md

Goal:

Reduce origin traffic for extremely hot campaign QR codes.

Trade-off:

CDN improves scale, but CDN cache hits may bypass the backend and create analytics gaps.

### Phase 6: Async Analytics Pipeline

Spec:

- 006-async-analytics-pipeline.md

Goal:

Track scans without slowing down redirect latency.

Strategy:

Redirect path emits event to queue.

Consumer writes to analytics store.

### Phase 7: Analytics Store

Spec:

- 007-analytics-store.md

Goal:

Choose a storage model for scan analytics.

Options:

- PostgreSQL for small scale
- TimescaleDB for time-series analytics
- ClickHouse for high-volume analytical queries
- S3/Athena or BigQuery for daily reports

### Phase 8: Production Architecture

Spec:

- 008-production-architecture.md

Goal:

Document final production architecture.

Final architecture:

```txt
Client / Phone
  -> CDN
  -> API Server
  -> Redis
  -> Database

API Server
  -> Message Queue
  -> Analytics Consumer
  -> Analytics Store
```

### Phase 9: Interview Notes

Spec:

- 009-interview-notes.md

Goal:

Prepare a system design interview explanation for QR Code Generator.
