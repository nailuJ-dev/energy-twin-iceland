# SPEC-009 — P0.8 qualification candidate

Status: implemented subsets, release BLOCKED. No changes to scientific dispatch equations or SQLite migrations. See `../AUDIT_P08.md` for exact verification scope.

- Q01: preserve P0.7 archive and validate input manifest; regression tests retained.
- Q02: reject corrupted hourly report data that violates service balance or sign constraints, even with matching totals. Preserve small numerical tolerance. No report recalculation.
- Q03: backup via SQLite online backup, standalone database plus SHA-256 manifest, no overwrite, private directories, integrity and FK checks, restore to a new directory. No encryption or authenticity claim. Trusted local parent required.
- Q04: subprocess isolation continues with -I, a shared Rust permit and deadline; embed resource bootstrap, Linux address-space cap 2 GiB, CPU limit deadline+2 seconds, max individual file 64 MiB, no core dump. Not a complete OS sandbox or total process-tree memory limit. macOS address-space cap not enforced.
- Q05: reject static tree symlinks/special files and DB sidecar symlinks at startup; static assets and DB roots must be trusted, disjoint, not writable by untrusted processes. No SPA catch-all for unknown API or asset URLs.
- Q06: preserve loopback-only service. Linux host-network container candidate with explicit user, read-only root, no capabilities, bounded resources. Native macOS path remains. Docker acceptance requires real build and smoke; no Windows/remote support.
- Q07: UI skip link and main focus, footer contrast, reject whitespace or non-form numeric input. Browser tests added, manual WCAG remains open.
- Q08: independent discrete lossless storage oracle and exact leap-horizon cost. Do not equate exact fixture matches with field validation.
- Q09: real server E2E followed by DB backup, process restart, restored startup and API/table-count comparison. Full actual app gate must execute successfully.
- Q10: reviewed dependency locks, transitive hash locks, SBOM, SCA and licences, browser, deployment, recovery and release evidence are mandatory. No bypass. P1 draft is not implementation.
