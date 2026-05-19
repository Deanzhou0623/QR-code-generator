# Spec 008: Production Architecture Documentation

## Context

The project has evolved from a prototype into a scalable QR code generator design.

We need documentation that explains the architecture, trade-offs, and scaling decisions.

## Goal

Update README and docs with production architecture explanation.

## Scope

Documentation only.

## Requirements

Add the following sections:

1. Prototype Architecture

   ```txt
   Client
     -> API Server
     -> Database
   ```

2. Production Architecture

   ```txt
   Phone / Client
     -> CDN
     -> API Server
     -> Redis Cache
     -> Database

   API Server
     -> Message Queue
     -> Analytics Consumer
     -> Analytics Store
   ```

3. Redirect Flow

   Explain:

   - Redis cache hit
   - Redis cache miss
   - DB lookup
   - `302` active
   - `404` unknown
   - `410` deleted

4. Cache Strategy

   Explain:

   - Cache-aside
   - TTL
   - Invalidation on update/delete
   - CDN TTL trade-off

5. Analytics Strategy

   Explain:

   - Why not write analytics synchronously
   - Queue-based async analytics
   - Store choices

6. Scaling Calculation

   Example:

   If redirect traffic = 50,000 QPS:

   - 0% cache hit -> DB gets 50,000 QPS
   - 90% hit -> DB gets 5,000 QPS
   - 95% hit -> DB gets 2,500 QPS
   - 99% hit -> DB gets 500 QPS

7. Interview Summary

   Add a short system design explanation for interviews.

## Out of Scope

- Do not change code.
- Do not add new APIs.
- Do not add new dependencies.

## Acceptance Criteria

- README explains both prototype and production architecture.
- Trade-offs are clearly documented.
- Project is ready to present in interview or portfolio.
