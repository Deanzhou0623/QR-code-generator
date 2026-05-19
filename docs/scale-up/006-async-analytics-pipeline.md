# Spec 006: Async Analytics Pipeline

## Context

The dynamic QR code platform should support scan tracking.

However, writing analytics synchronously inside GET /r/{token} would add latency and create database write pressure.

At 50K QPS, synchronous scan-event writes can become a bottleneck.

## Goal

Add an asynchronous analytics event pipeline for QR scans.

## Scope

This spec adds:

- Scan event model
- Analytics event producer interface
- Local in-memory or simple queue adapter for prototype
- Consumer placeholder
- Tests for non-blocking behavior

## Requirements

### Redirect Path

On successful active redirect:

1. Resolve redirect URL using Redis/DB.
2. Emit scan event asynchronously.
3. Return 302 immediately.

Analytics event failure should not block redirect.

### Event Fields

Scan event should include:

- token
- scanned_at
- user_agent
- referer
- ip_hash
- redirect_url

Do not store raw IP address.

### Queue Interface

Create an abstraction:

```txt
analytics_event_publisher.publish(event)
```

For local development:

- Use an in-memory queue or log-based mock.

For production documentation:

- Mention SQS/Kafka as possible implementations.

## Out of Scope

- Do not build dashboard yet.
- Do not add ClickHouse/BigQuery yet.
- Do not implement real Kafka.
- Do not block redirect on analytics write.

## Design Notes

Redirect path and analytics path have different goals:

Redirect path:

- Low latency
- User-facing
- Should return `302` quickly

Analytics path:

- High throughput
- Can tolerate delay
- Can be processed in batch

## Tests

1. Active redirect still returns `302`.
2. Analytics publish is called on successful redirect.
3. Analytics publish failure does not prevent `302`.
4. Unknown token does not publish scan event.
5. Deleted token does not publish scan event.

## Acceptance Criteria

- Redirect latency is not tied to analytics storage.
- Analytics pipeline is decoupled behind an interface.
- Existing redirect behavior remains unchanged.
