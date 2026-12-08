# SPEC-008 — P0.7 hardening

Scope: repair concrete P0.6 defects without changing the approved stack or adding new product features. See `../AUDIT_P07.md` for detailed findings, evidence and residual risks.

Acceptance: bounded and shared worker execution; atomic input snapshots with verified digests; loopback-only service, private data directory and non-overlapping static root; strict scientific inputs, physically meaningful added-storage comparison and independent numerical bounds; no silent corrupt JSON, no cost conclusions on infeasible or legacy invalid comparisons; report content cross-check and PDF dependency fail-closed; one mandatory release gate. Preserve database schema and prior raw evidence. New research features require explicit scope approval.

Release is blocked until `make p07` passes, reviewed dependency locks and scans are available, real HTTP/browser/accessibility and recovery exercises are completed, and resource boundaries are qualified. See `../TEST_RESULTS.md` for executed versus non-executed tests.
