# Spec 009: Interview Notes - Design a QR Code Generator

## Goal

Prepare a clear 45-minute system design interview explanation.

## Structure

### 0-5 min: Clarify Requirements

Ask:

- Static or dynamic QR code?
- Do users need to update target URL?
- Do we need analytics?
- Expected QPS?
- Global users or single region?
- Custom alias needed?
- Auth needed?

### 5-15 min: High-Level Design

Explain:

Create flow:

```txt
Client -> API Server -> DB -> QR Image
```

Redirect flow:

```txt
Phone -> /r/{token} -> Redis -> DB fallback -> 302
```

### 15-35 min: Deep Dive

Possible deep dives:

1. Token generation

   - Random URL-safe token
   - Collision retry
   - DB unique constraint

2. Cache

   - DB bottleneck
   - Redis cache-aside
   - TTL
   - Invalidation

3. CDN

   - Edge cache
   - TTL trade-off
   - Purge on update/delete

4. Analytics

   - Do not write scan event synchronously
   - Queue + consumer + analytics store

### 35-45 min: Trade-off Summary

Summarize:

- Dynamic QR code allows update and analytics.
- 302 redirect keeps backend in control.
- Redis protects DB.
- CDN protects origin.
- Queue keeps redirect fast.
