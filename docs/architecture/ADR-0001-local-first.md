# ADR-0001: Offline-first single-node application

Status: **proposed architecture, approved direction**, 2026-11-17.

## Context

An energy consultant uses the tool on macOS/Linux, often with client confidential data
and no guaranteed Internet connection. Costs must remain near zero. No persistent cloud
services, GPU or paid provider may be required for normal P0 work.

## Decision

- Browser-based UI built with React/Vite JS; production assets served on localhost by
  a Rust/Axum application process (not a remote SaaS).
- SQLite database stored on a local filesystem together with project file artifacts.
  One instance per local workspace. Use WAL, `busy_timeout`, foreign keys enabled,
  migrations and an application-level exclusive maintenance/restore protocol.
- Scientific algorithms live in **one** Python engine using SciPy/HiGHS. The service
  boundary is a process/job boundary, not a separately internet-exposed solver API.
- A bounded durable job queue stored in SQLite with idempotency keys and job leases;
  one worker process is enough initially. Workers write derived outputs atomically.
- REST+OpenAPI for frontend-to-backend contract; polling for long jobs. No always-on
  WebSocket, Redis, Kafka, Kubernetes, object storage or managed auth provider.
- In local mode, bind to `127.0.0.1`; never expose to `0.0.0.0` silently. Browser UI
  uses same-origin API. Remote multi-user support is a separately reviewed future mode.
- Docker Compose packaging is a secondary distribution path; retain native macOS/Linux
  support and do not require Docker inside Codex Web.

## Alternatives rejected for P0

PostgreSQL: strong multi-user DB but installation/service overhead. Cloud-only SaaS:
breaches offline and confidentiality goals. Separate solver microservice: needless
network complexity. Rust reimplementation of SciPy numerical solver: two scientific
sources of truth. Electron: additional desktop packaging footprint without established
need. Monolithic Python backend: possible, but violates the approved Rust server choice.

## Consequences

Simpler distribution and zero mandatory hosting cost; SQLite cannot be placed on NFS/SMB
for WAL use. Long tasks and backups require careful coordination. Docker images with a
scientific Python runtime are not necessarily tiny. Model and API boundaries must be
strict and testable. If measured concurrency or deployment requirements change,
revisit via a new ADR rather than preemptively adding infrastructure.

## Verification (Stage 3)

1. Launch app locally and verify port binds only to loopback.
2. Kill and restart during a long job; confirm durable state and controlled retry.
3. Restore SQLite and associated artifacts from a consistency-checked snapshot.
4. Block network at OS level, run complete demo without Internet after setup.
5. Test macOS/Linux distributions or clearly name unverified targets.
