# Spec 007: Analytics Store

## Context

The async analytics pipeline can emit scan events, but we need a storage strategy for reporting.

Different reporting needs require different storage choices.

## Goal

Choose and document an analytics storage approach for the prototype and production options.

## Scope

This spec adds a simple analytics storage implementation for prototype.

## Requirements

### Prototype Store

Use PostgreSQL or SQLite table:

```txt
qr_scan_events {
  id
  token
  scanned_at
  user_agent
  referer
  ip_hash
}
```

Add API:

```http
GET /v1/qr-codes/{token}/analytics
```

Response:

```json
{
  "token": "abc123",
  "scan_count": 100,
  "recent_scans": [...]
}
```

### Production Notes

Document options:

1. PostgreSQL: good for small scale.

2. TimescaleDB: good for time-series dashboard.

3. ClickHouse: good for large-scale analytical aggregation.

4. S3 + Athena / BigQuery: good for daily or weekly reports with lower operations burden.

## Out of Scope

- Do not add realtime streaming dashboard.
- Do not add Kafka/Flink unless separate spec is created.
- Do not store raw IP addresses.

## Tests

1. Scan event can be saved.
2. Analytics endpoint returns `scan_count`.
3. Analytics endpoint returns recent scans.
4. Unknown token returns `404`.

## Acceptance Criteria

- Basic scan analytics work locally.
- Production storage trade-offs are documented.
