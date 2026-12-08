# EnergyTwin Iceland — P0.7 hardening audit

Date: 2026-12-05. Scope: exact cumulative P0.6 ZIP, inspected source, local tests and corrected source candidate. The original ZIP passed its CRC check. The GitHub connector reports an empty `nailuJ-dev/energy-twin-iceland`; no remote commit or CI run was performed. No new research/innovation feature has been implemented.

## Findings and remediation

Severity is an engineering prioritization for this **local-only** product, not a CVSS score or proof of a remote exploit. Python/JS corrections have regression tests; Rust changes below remain **uncompiled**.

| ID | Priority | Evidence in P0.6 | Corrected candidate | Verification |
|---|---|---|---|---|
| A01 | High | Four independent Python subprocess implementations; deadline starts after stdin write; output allocated without cap before length check; separate semaphores | `worker.rs`: one bounded concurrent pipe transfer with full deadline, per-instance one-worker permit, 48 MiB numerical/12 MiB report output cap, restricted inherited environment | Rust tests authored, NOT RUN |
| A02 | High | `ReportLab==4.4.9`; upstream later fixed unsafe evaluation issues | Pin target 5.1.3, guard PDF renderer and demo against unapproved versions | Guard tested; new dependency unavailable locally, PDF qualification BLOCKED |
| A03 | High | Study, dataset metadata, source list, storage and samples read separately | `snapshot.rs`: single read transaction, committed before subprocess, reusable input loader and strict requested horizon length | Rust not compiled; SQLite baseline tests passed |
| A04 | High | Configurable static root could overlap private DB path; default directory permissions uncontrolled | Private Unix directory, reject overlapping canonical roots; require built index | Rust not compiled; symlinks inside static tree and shared-host hardening still open |
| A05 | High | Only non-GET Origin checks; expensive GET reports callable cross-site; no general no-store/framing headers | Cross-site Fetch Metadata rejection, all-method supplied Origin checks, no-store, nosniff, framing/referrer and CSP headers; preserve report sandbox | HTTP tests authored, NOT RUN |
| A06 | High (scientific) | Added storage can be precharged at no cost in comparison with zero storage | New storage begins empty; Python, API and UI enforce; legacy comparisons flagged, reports rejected until rerun | Red/green regression and JS pass; Rust not compiled |
| A07 | High (scientific) | Storage capacity scaled bus/source tolerance; diagnostic could exceed per-hour demand | Separate physical tolerances, per-hour unserved bounds, independent diagnostic optimum checks | Red/green numerical tests PASS |
| A08 | Medium | Optional scenario windows serialized as null by Rust rejected by Python | Null treated like omitted with bounded default | Red/green numerical test PASS |
| A09 | Medium | Empty storage object silently treated as absent; non-object sources raise AttributeError; near-zero efficiency ill-conditioned | Strict object validation; finite conversion; efficiency floor 0.0001 (dimensionless) | Red/green tests PASS; Rust path pending |
| A10 | Medium | Run snapshots malformed JSON silently decoded as null; ordinary reads did not verify stored input SHA | Common decoder checks original input digest and object shape; report cross-checks identifiers and summary against hourly evidence | Python report tests PASS except dependency-blocked PDF; Rust tests NOT RUN |
| A11 | Medium | `/ready` returned unconditional 200 | Bounded real SQLite SELECT; readiness is DB only, not solver health | Rust tests authored, NOT RUN |
| A12 | Medium | UI briefly displayed previous study details after selection; stale action responses could update another study | Guard details by study ID, disable navigation during top-level writes, remount study-specific panels | Pure JS tests pass; UI/E2E NOT RUN |
| A13 | High (release) | Obsolete global gates required nonexistent pyproject/scripts; `smoke_p01` checked old not_implemented state; repeated version CI | One canonical P0.7 gate, lockfile/scan/build/actual server/browser prerequisites, historical workflows manual, corrected stale smoke expectation | Shell syntax and YAML parse PASS; gate intentionally fails on PDF runtime before Cargo |

## Source changes and compatibility decisions

- Stack, Apache-2.0 licence, local-first scope and database schema retained. No migrations were rewritten; model/schema identifiers remain backward compatible, scientific source digests change. Historical results are **not retroactively certified**; report output is refused for legacy precharged added-storage comparisons. Rerun prior studies for new scientific guarantees.
- Added storage initial SOC zero is a deliberate scientific constraint, not a new investment model. Existing storage can retain user-declared initial SOC. Free terminal SOC still permits inventory depletion; compare terminal states and use the at-least-initial policy where appropriate.
- All worker categories share one execution permit per server instance, deliberately trading parallelism for low-resource predictability. HTTP 429 means retry later; no persistent async job/cancellation protocol added.
- PDF fails closed until approved ReportLab 5.1.3 is installed. No claim that installed 4.4.9 can be made secure by input escaping alone, nor that upstream CVEs were reproduced against this app.
- Input hashes verify stored input bytes, not signatures or tamper resistance against an OS administrator. Existing output snapshots have no independently persisted output digest; semantic checks improve detection but do not constitute authenticated provenance. Future engine cache keys should incorporate runtime/dependency lock digests as well as source hashes.

## Verification and release blockers

The raw local test logs are in `docs/audit/`; historical benchmarks/results remain historical, not claimed for the changed code. New Rust source and tests could not be compiled because Cargo/rustc are absent. npm registry DNS resolution failed, and frontend dependencies are missing. ReportLab 5.1.3 could not be installed; full PDF deterministic/extractable test is intentionally blocked. No external CVE database scan, secret/SBOM audit, cross-platform build, browser accessibility or full integration was completed. SQLite tests include offline backup/restore, not an actual deployed-service recovery exercise. The full qualification gate cannot be green until these are resolved.

Remaining high-priority actions: generate reviewed Cargo/npm locks and pin/transitively hash Python dependencies; install updated libraries and run `make p07`; format/compile/lint all Rust changes; run browser and HTTP tests, fuzz import boundaries; verify max-memory and OS sandbox/resource limits, static-tree symlink safety, backup/restart and disk quotas; avoid exposing remotely (no auth or TLS; study scoping is logical, not tenant authorization). Persistent jobs/cancellation and a hardened installer remain outside this candidate. No production-grade, vulnerability-free, security certification or field-calibration claim.

## Sources for dependency decision

- ReportLab 5.1.0 release notes: https://docs.reportlab.com/releases/notes/whats-new-51/
- ReportLab 5.1.3 release notes (1 December 2026): https://docs.reportlab.com/releases/notes/whats-new-513/
- ReportLab 5.1.3 package: https://pypi.org/project/reportlab/5.1.3/
- Ubuntu security notice USN-9507-1 (3 December 2026): https://ubuntu.com/security/notices/USN-9507-1
