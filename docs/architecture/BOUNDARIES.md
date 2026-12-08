# System boundaries — logical architecture, not running code

```text
Browser (untrusted)
    | same-origin HTTP JSON + cookies / CSRF strategy TBD
    v
Rust Axum app (validation, authorization, orchestration, local UI)
    | SQLite transactions / outbox-style job records
    +------> SQLite (local disk; projects/jobs/series metadata)
    +------> private local project artifact directory (CSV/results/reports)
    | bounded worker invocation + versioned JSON job/result contract
    v
Python solver worker (scientific computation only; no public network API)
```

| Boundary | Responsibility | Core negative test |
| --- | --- | --- |
| Browser -> API | Validate schemas, sizes, pagination, paths, ownership | Reject malformed/foreign project ID |
| API -> database | Transactions, foreign keys, migrations, job lease/idempotency | Concurrent duplicate requests do not duplicate work |
| Import -> file store | Canonical path confinement; sniff CSV, limit bytes/rows | `../` cannot escape project directory |
| API -> worker | Versioned DTO, bounded runtime/memory, fixed working dirs | Invalid/oversized job cannot exhaust resources |
| Solver -> persistence | Atomic result publication and partial-output cleanup | Interrupted job does not publish a completed report |
| Reports -> UI | Encoded text, no unsanitised HTML/JS injection | Injected CSV cell never runs script |
| Local app -> LAN | Bind loopback by default, remote opt-in only with auth/TLS | No listening address on external interface |

Client studies may contain commercially confidential material even without public SaaS.
Local user accounts do **not** automatically confer OS-level tenant isolation. A multi-
user deployment demands a separate security review and server-enforced permissions.

SQLite and artifact files form a **single logical dataset**; backups must capture both
consistently. Do not use SQLite WAL on a network filesystem.

## Future API contract (Stage 3 draft, not implemented)

`POST /api/v1/studies`, `GET /api/v1/studies/:id`, `POST /api/v1/studies/:id/imports`,
`POST /api/v1/studies/:id/scenarios`, `POST /api/v1/runs`, `GET /api/v1/runs/:id`,
`GET /api/v1/runs/:id/export`. Each route requires a concrete OpenAPI contract with
request limits, status/error schema, access requirements, examples and contract tests.
A public endpoint list is **not** evidence an endpoint exists.
