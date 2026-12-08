---
name: security-audit
description: Audit local thermal study data, uploads, job execution and supply chain for real abuse cases
---

# Security audit

Read `docs/THREAT_MODEL.md` and the code paths actually reachable. Treat all CSV,
project names, output templates and linked references as untrusted.

## Attack-oriented checklist

- Same-origin UI, localhost binding and remote-mode opt-in; no hidden auth bypass.
- Import bytes/rows/encoding/UTF-8/BOM limits; path confinement, CSV formula injection,
  decompression bombs if archives introduced, SSRF if remote import ever introduced.
- Every project/run/report route enforces ownership in Rust API, including background
  tasks and exports; UI hiding is not authorization.
- Worker time/memory/CPU/concurrency quotas, fixed subprocess environment, no shell
  interpolation, idempotent job claims and bounded retries.
- Sensitive data not in logs, CI fixtures or Git. SQLite/local files protected by OS
  permissions; backup is complete and verified.
- No private data sent to external AI services, public telemetry or automatic updates.
- Lockfiles, licenses, SCA/SBOM and PR action permissions; inspect third-party tools.

Use negative tests, identify severity with reproducible reproduction steps, affected
trust boundary, exploit preconditions and remediation owner. Report missing scanners
as NOT EXECUTED; a green regex scan does not imply the repository is secure.
