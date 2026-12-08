# SPEC-011 — P0.8.1 evidence and recovery hardening

Status: implemented offline subset; **not qualified**. No change to science or public API. P1.1 remains approval-gated.

- E01: `make p08` executes independent gates without suppressing failures; dependent gates blocked when prerequisites are missing or failed. Fixed commands only, no shell expansion of input. Logs and incremental JSON in a new private output directory; nonzero exit unless all gates pass. Scope is automated native checks, not complete release certification.
- E02: check runtime and test dependency versions independently of report tests. Missing locks and tools block rather than masquerade as pass. Existing audit/build/real smoke operations retained. POSIX process-group deadline cleanup; not a sandbox and detached descendants not guaranteed contained.
- E03: manual read-only CI workflow proposes Cargo/npm locks, Python platform wheel-resolution report and formatting patch. Artifact names bind commit; no automatic commit or approval. Keep manual review and full CI. Existing CI retains synthetic logs even when failure occurs, where runner setup allows.
- E04: backup/restore validates tables, columns/defaults/PKs and foreign key metadata against migrations in a reference SQLite memory DB. Reject schema mismatch. Preserve SQLx metadata allowance. Does not verify every CHECK, trigger/index, migration history or authenticity; trusted local DB only.
- E05: real application smoke checks deterministic logical row digests for eight business tables before/after actual restart/restore and verifies study IDs through the API. Same counts with changed contents are detected. No data payloads in evidence other than synthetic study IDs; no real client tests.
- E06: backup hash checks deadline per 1 MiB chunk; individual disk operations/fsync can overrun deadline. Keep private local filesystem assumption.

Tests: `tests/foundation/test_qualification.py`, `tests/integration/test_p08_backup.py`, full `make p08`. Target release gates include dependency hash locking, security scans, actual Rust/React build, E2E, Docker, manual WCAG and operational evidence; none bypassed by this tranche.
