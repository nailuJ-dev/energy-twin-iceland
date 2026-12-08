# P0.8.1 — qualification evidence and recovery audit (2026-12-07)

**Source candidate, not qualified.** Input `energy-twin-iceland-p08-qualification-candidate.zip` outer SHA-256 and internal manifest verified. GitHub API reported size 0, no commits, default main, push permission declared; no writes attempted. No schema migration, model or public API changes. Rust/Cargo and Docker not installed, rust-lang.org, npm and PyPI registry resolution failed. No lockfiles fabricated.

| ID | Finding | Correction / evidence |
|---|---|---|
| E01 | First failing test obscured subsequent independent checks | Independent stdlib gate runner, persisted JSON and logs, failure remains nonzero. 7 new foundation tests including failed prerequisites, deadline, missing files/tools and no evidence overwrite. |
| E02 | Missing reviewed locks prevent ordinary CI; no easy read-only preparation | Manual CI proposal workflow: Cargo/npm locks, pip dry-run wheel resolution and formatting patch. Artifact tied to commit. New upload action pinned to official v7.0.2 commit cf430e030ddbb5b0abf93d22962f4752f3646cd9 (https://github.com/actions/upload-artifact/releases/tag/v7.0.2). No actual workflow execution, dependency review or approved locks. |
| E03 | Wrong SQLite schema with all expected table names accepted | RED/GREEN regression; validate column/default/PK and FK metadata from actual migration chain. No complete DDL/authenticity guarantee. |
| E04 | Equal table counts can hide changed content after recovery | Ordered per-table logical hashes; actual SQLite backup/restore and equal-count mutation regression pass. Actual service restart remains blocked. |
| E05 | Backup digest could continue after requested deadline | Check elapsed time per chunk; direct expiry test passes. No guarantee of bounded OS I/O. |
| E06 | Foundation fixture copied entire repo, including potential build caches and local data folders | Exclude generated caches and named private data folders from the test copy. Always execute in a synthetic checkout, not a client workspace. |

Final native results in `audit/p081/native/`: 5 PASS gates, 2 FAIL gates (same ReportLab mismatch), 10 BLOCKED gates. 148/149 unit tests, no skipped tests. The two failure gates are not two distinct failing unit tests. `make p08` exit 2 (wrapper), runner exit 1. Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, ReportLab 4.4.9, pypdf 5.9.0, PyYAML 6.0.3, Node 22.16.0. OpenAPI check checks version, not complete schema semantics. No new benchmark; scientific source unchanged.

Remaining: Rust fmt/clippy/compile/HTTP, reviewed transitive locks and hash-locked Python environments, SCA/SBOM/licences/secret and image scans, Vite build, real E2E and restart/restore, Docker, macOS, manual WCAG, public dataset rights and actual pilot. CI YAML parsed locally but no Actions run. P1.1 remains a proposed scope awaiting approval after P0.8 qualification. No production-grade or certification claim.
