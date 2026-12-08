# P0.8.3 qualification in progress — 2026-12-08

**Not released / not qualified.** The exact 269-file P0.8.2 tree was imported to GitHub in commit `1833849549258e7b633813d8bdd2720d833f3417`. Foundation CI succeeded. The existing dependency proposal workflow completed successfully (run `48136484786` on `660aa71ecd603c367b40c4d8a6846d4b51c295c9`); its artifact digest was independently verified. Candidate Cargo/npm and Linux x86_64 CPython 3.13 wheel locks are now provided for actual CI audit and testing, not represented as fully security/licence-approved. Rustfmt patch from this runner applied cleanly. No product features or scientific changes. Actual build, full E2E, vulnerability/licence review, SBOM, Docker and release gates still require evidence. See [CI artifact](https://github.com/nailuJ-dev/energy-twin-iceland/actions/runs/48136484786).


CI run `48136485161` on the earlier import confirmed all 158 existing unit tests including PDF pass, and the isolated Python runtime contract passes. Native qualification was 8 PASS, 2 FAIL and 8 BLOCKED: rustfmt, Python vulnerability audit, and missing locks. `pip-audit` reported 103 advisory rows (including duplicates) for test-only pypdf 5.9.0. Pin raised to 6.21.4 with wheel SHA-256 from the official PyPI release page, pending fresh CI audit and regression tests.

---

# P0.8.2 dependency evidence candidate — 2026-12-08

**Not qualified / not released.** Strict Python discovery, gate graph validation, target-specific candidate wheel-hash conversion, independent CI proposal steps and explicit Python consistency check. 157/158 local unit tests; 5/18 native gates pass, 3 fail, 10 blocked. No remote commits or actual locks. See docs/AUDIT_P082.md.

---

# P0.8.1 qualification evidence candidate — 2026-12-07

**Not released / not qualified.** Independent native gate runner, read-only dependency proposal workflow, migration-derived backup compatibility and logical recovery digests implemented. 148/149 local unit tests pass; PDF mismatch remains, Rust/React build, audits, real E2E and Docker blocked. See `docs/AUDIT_P081.md`. No new scientific scope or GitHub commit.

---

# P0.8 qualification source candidate — 2026-12-06

**Not released.** Baseline P0.7 archive and manifest verified; no architecture, schema, licence or solver equation change. P0.8 report validation, local SQLite recovery utility, isolated resource bootstrap, startup path guards, HTTP fallback fix, minor UI accessibility, Linux Compose candidate and additional oracle tests implemented. See docs/AUDIT_P08.md and docs/TEST_RESULTS.md for local evidence. Rust/Cargo, frontend build, PDF approved runtime, full server/browser recovery, Docker, dependency locks and scans remain blocked. No remote commit. P1.1 is draft only.

---

# EnergyTwin Iceland — P0.7 hardening source candidate

2026-12-05. Stage 3; P0.1–P0.6 retained. NOT a qualified release.

See `docs/AUDIT_P07.md` for findings, evidence and unresolved risks. Scientific and JS regression tests passed locally; new Rust changes and tests not compiled. PDF generation fails closed with installed ReportLab 4.4.9; approved target is 5.1.3. GitHub empty, no commit. No innovation features added pending user approval.

Next: install audited runtime, resolve/review Cargo and npm lockfiles, run Rust formatter, compilation, clippy, HTTP and actual browser tests, security scans and packaging/recovery. Run `make p07`; fix rather than waive failures.

## Historical P0.6 status (superseded)
# EnergyTwin Iceland — P0.6 source candidate

Date: 2026-11-19. **Source implemented and partially tested, NOT a qualified release.** All prior P0.1–P0.5 source retained.

## New P0.6 functionality

- Four read-only report exports from immutable P0.5 `scenario_runs`: standalone HTML (CSP sandbox), offline PDF, full-hour CSV and JSON provenance manifest.
- Report worker Python 3.13 / ReportLab 4.4.9, executed as `python -I`, no network or service credentials.
- Three-page illustrative PDF: assumptions, strict status/infeasibility warning, declared sources, costs, UTC series, SHA-256 evidence and limitations; full hours are in CSV.
- Axum scenario-bound report routes, actual HTTP test **source**, React download links, E2E test **source** and OpenAPI 0.6.
- PDF renderer has no external dependencies at request time and does not recompute scenarios. It verifies strict cost comparability and rejects scientific inconsistency.

## Local evidence and open blockers

- See `docs/TEST_RESULTS.md`, `benchmarks/raw/p06-report-*.json` for actual test and CPU-only renderer results. Sample PDF has been raster-inspected.
- **No Cargo, rustc or built API** available here: `cargo fmt`, clippy, compilation, Axum HTTP integration, app restart and real server are NOT EXECUTED.
- **No npm installed dependencies / browser**: Vite production build and Playwright NOT EXECUTED. No macOS-target PDF font validation or keyboard/accessibility audit.
- **No accepted GitHub CI**: latest repository inspection showed empty repository, earlier connector writes returned 403. No commit claimed.
- No source-data rights verification or field model calibration, production audit, on-prem installer, backup/restore or external security certification.

## Next P0.7

- Import archived code into the correct GitHub repository, generate & commit reviewed Cargo/npm lockfiles and run `make p06` in Codex Web with actual toolchain.
- Fix all build/test failures; run real Axum/SQLite/HiGHS/PDF integration and browser E2E on target OS; inspect all report types and their PDF fonts.
- Hardening, supply-chain audit, performance/resource/concurrency tests, WCAG/accessibility and recovery tests before calling a release.

No new database migration is needed in P0.6: reports derive from existing scenario snapshots.
