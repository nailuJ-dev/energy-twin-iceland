---
name: architecture-review
description: Review local-first Rust React SQLite Python boundaries and tradeoffs, threat model and costs
---

# Architecture review

Use before introducing a new dependency/service, changing a trust boundary,
changing numerical engine behaviour, or adding remote connectivity.

1. Reconstruct current verified architecture from code and ADR; distinguish intended
   components from actual implementation.
2. Find business justification and measured bottleneck, not a speculative scale claim.
3. Compare minimal viable approach with an alternative. Assess latency, resource
   limits, offline packaging, macOS/Linux support, operational cost and complexity.
4. Trace study data from browser/import to SQLite/files and solver; inspect secrets,
   path canonicalisation, network bind, auth and job/process boundaries.
5. Assess data model migration/rollback and cross-process transaction/lease design;
   SQLite WAL must stay on local filesystem.
6. For physical model, review units, source dispatchability, LP/MILP formulations,
   SOC terminal condition and numerical failure modes.
7. Emit ADR with decision, measured rationale, risks, rejected alternatives,
   reversible actions, migration and verification tests.

Don't introduce Kubernetes, multiple duplicative scientific engines, cloud managed
services or network APIs to Python absent a measurable need and an approved change.
