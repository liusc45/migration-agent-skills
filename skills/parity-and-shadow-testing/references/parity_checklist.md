# Parity Checklist

## Before porting
- [ ] Interfaces and units in scope listed.
- [ ] Input set defined: recorded traffic (redacted), logs, generated and edge cases.
- [ ] Golden masters captured from the old system and versioned.
- [ ] Nondeterministic inputs pinned or recorded (clock, seeds, external services).
- [ ] Approved behavior changes collected from the plan / ADRs.
- [ ] Schema migrations run on a fresh DB **and** as an upgrade of the real legacy schema seeded with dirty data (case-colliding duplicates, sentinels, oversized strings); no mid-DDL crash or half-applied schema.

## Normalization rules
| Field / output | Rule | Reason | Approved by |
| :-- | :-- | :-- | :-- |
| | | | |

## Approved differences
| Interface | Old behavior | New behavior | Reason | Approved by / date |
| :-- | :-- | :-- | :-- | :-- |

## A/B comparison
- [ ] Same inputs replayed on old and new.
- [ ] Responses, status codes, side effects (DB, events, files) compared.
- [ ] Each mismatch classified: new bug, old bug, approved difference, nondeterminism, environment.
- [ ] Full set rerun after fixes.

## Shadow safety
- [ ] User responses still served by the old system.
- [ ] Writes from the shadow path go to shadow storage only.
- [ ] Outgoing messages go to shadow topics or are dropped.
- [ ] External side effects (emails, payments, webhooks) stubbed or disabled.
- [ ] Personal data redacted in stored mismatches.
- [ ] Shadow load does not degrade the old system (sampling, limits).

## Exit criteria
| Metric | Threshold (approved) | Measured | Pass? |
| :-- | :-- | :-- | :-- |
| Golden master match rate | | | |
| Shadow match rate | | | |
| Unexplained mismatches | 0 | | |
| Error rate new vs old | | | |
| p95 / p99 latency new vs old | | | |
| p50 latency new vs old (`oha` / `k6`, same load) | | | |
| OpenTelemetry traces/metrics visible for migrated routes | yes | | |
| Sample size / duration | | | |

## Automatic rollback
| Trigger | Window | Action | Rehearsed? |
| :-- | :-- | :-- | :-- |
| Match rate below threshold | | Route back to old | |
| Error rate above budget | | Kill switch on new path | |
| Latency above budget | | Reduce canary / route back | |
| Reconciliation divergence | | Stop writes to new, reconcile | |

## Report
- [ ] Real command output attached.
- [ ] Results per interface.
- [ ] Recommendation: proceed / fix / stop.
- [ ] Comparison order follows the plan's static dependency graph (leaf-nodes-up).
- [ ] Uncovered Edge Cases — Manual Testing Before Cutover section is attached; every row `passed` or user-accepted.
- [ ] JSONL stage log path is recorded with no unresolved `fail`/`blocked` entries.
