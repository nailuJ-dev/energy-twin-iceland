# Security policy

## Release maturity

**No production release yet.** Stage 2 provides instructions and templates only.
There has been no external security audit, pentest, threat-model review by an
independent specialist, or certification. Do not use this package to control a plant.

## Reporting

If the GitHub repository supports private vulnerability reporting, use GitHub's
"Report a vulnerability" / private security advisory feature. Otherwise contact
maintainers privately through an independently verified channel; no unverified
email address is prescribed here. Do not include client data or secrets in public
issues. A response SLA is not promised at this stage.

## Operating rules

- Default local-only / `127.0.0.1`, no actuator/control features.
- No sensitive data/credentials shipped with demo or committed in test fixtures.
- All imports untrusted, resource bounded; server-side study access controls.
- Explicit review required before enabling remote/on-premise multi-user mode.
- Keep a tested backup before changes, and verify restoration separately.
- See `docs/THREAT_MODEL.md` and `docs/QUALITY_GATES.md`.

### P0.5 scenario input & execution threat boundary
Scenario payloads are treated as untrusted: study-bound dataset/source references and numerical windows validated at Rust and Python boundaries, size limits enforced, workers run in a single bounded subprocess with `python -I`, results checked for strict physics and infeasible status, and immutable JSON/HMAC-free SHA-256 provenance retained. A SHA-256 checksum is an integrity identifier, **not** a signature or authenticated source attestation. No P0.5 network or SCADA integration is implemented; deploying outside localhost requires authentication, TLS, rate limits and a new threat review. Source availability and uploaded temperature/price information are not verified plant telemetry.

## P0.7 hardening notice (2026-12-05)
ReportLab 5.1.3 is the approved target; older PDF runtimes are rejected. Local HTTP Host, Origin and Fetch Metadata checks do not constitute user authentication. Anyone with local OS access to the application or its data can access studies; do not expose to a shared host or network. A private data directory is required. Worker subprocesses are time/output/concurrency bounded but are not an OS sandbox. Pending supply-chain scans, build and E2E qualification are release blockers. See docs/AUDIT_P07.md.
