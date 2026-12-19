# ICD and RFC Templates

## ICD template (one section per interface)

```markdown
# ICD: <system or migration name>
Version: <x.y>   Status: draft | approved   Date: <YYYY-MM-DD>

## Interface index
| ID | Interface | Producer | Consumer(s) | Protocol | Changes in migration | Transition routing (old / new / both) |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| IF-01 | | | | | | |

## IF-01: <interface name>
- Owner:
- Version and versioning scheme: (URL path, header, schema version, topic name)
- Protocol / transport / encoding: (HTTPS + JSON, gRPC + protobuf, Kafka + Avro, CSV over SFTP...)
- Authentication / authorization:
- Data classification: (public, internal, PII, secrets)

### Request
| Field | Type | Required | Default | Format / units | Description |
| :-- | :-- | :-- | :-- | :-- | :-- |

### Response
| Field | Type | Required | Format / units | Description |
| :-- | :-- | :-- | :-- | :-- |

### Errors
| Code | Meaning | Retryable | Payload shape |
| :-- | :-- | :-- | :-- |

### Semantics
- Idempotency (key, window):
- Ordering:
- Delivery guarantee: (at-most-once, at-least-once, exactly-once effect)
- Pagination / batching:
- Partial failure behavior:

### Limits and timing
| Item | Value |
| :-- | :-- |
| Client timeout | |
| Server timeout | |
| Retries / backoff | |
| Rate limit | |
| Max payload size | |
| Max concurrency | |

### Compatibility
- Supported versions:
- Old producer → new consumer:
- New producer → old consumer:
- Deprecation policy and dates:

### SLA / SLO
| Indicator | Target | Measurement |
| :-- | :-- | :-- |
| p95 latency | | |
| p99 latency | | |
| Availability | | |
| Throughput | | |
| Freshness (events) | | |

### Observability
- Correlation / trace ID propagation:
- Logs, metrics, alerts:

### Contract evidence
- Source of truth (schema file, code, recorded traffic):
- Unverified items:
```

## RFC template

```markdown
# RFC-<NNN>: <title>
Status: draft | approved | rejected | superseded   Author:   Date:

## 1. Context and problem
Measured facts, current architecture, why change now.

## 2. Goals and non-goals

## 3. Proposed design
Diagrams (C4 context/container), components, boundaries, ICD references (IF-xx).

## 4. Alternatives evaluated
| Alternative | Pros | Cons | Why rejected / kept |
| :-- | :-- | :-- | :-- |
| Proposed | | | |
| Do nothing | | | |
| Optimize in place | | | |
| Other | | | |

## 5. Data and state
Schema changes, expand-and-contract steps, dual writes, backfills, reconciliation, shared tables during transition.

## 6. Failure modes and resilience
| Failure | Effect | Detection | Mitigation (timeout, retry, breaker, fallback, backpressure) |
| :-- | :-- | :-- | :-- |

## 7. Impact
| Area | Impact | Evidence / estimate |
| :-- | :-- | :-- |
| Cost | | |
| Latency / capacity | | |
| Data | | |
| Security | | |
| Operations | | |
| Team | | |

## 8. Rollout and rollback
| Phase | Change | Entry criteria | Exit criteria | Rollback |
| :-- | :-- | :-- | :-- | :-- |

## 9. Open questions and decisions for the user

## 10. Approval record
| Date | Document versions | Decision | Approved scope | Conditions | Approved by |
| :-- | :-- | :-- | :-- | :-- | :-- |
```

## Short worked example: strangler proxy in front of a Python API

ICD excerpt:

| ID | Interface | Producer | Consumer(s) | Protocol | Changes in migration | Transition routing |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| IF-01 | `GET /orders/{id}` | Proxy | Web app, mobile | HTTPS + JSON | No external change | Phase 1 old; phase 2 shadow to new; phase 3 new |
| IF-02 | Proxy → new orders service | Proxy | New Rust service | HTTP + JSON (internal) | New | Mirrors IF-01 contract |
| IF-03 | Orders table | Old and new services | Both | PostgreSQL | Read by both; writes by one owner at a time | Single writer per phase |

IF-01 keeps the same response fields, error codes (`404` with `{"error":"not_found"}`) and p95 latency SLO; any difference found in shadow comparison blocks moving to phase 3.

RFC excerpt: alternatives were (a) rewrite in place behind the same process, (b) strangler proxy with a new service, (c) do nothing. (a) was rejected because it couples rollout to the legacy deploy; (c) because the measured p95 exceeded the SLO. Failure modes include proxy timeout to the new service (fallback to old during phases 1–2) and divergent writes (prevented by a single writer).
