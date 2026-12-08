# P0.8.1 remaining gates

Priority: import source, run manual lock proposal, review and commit real locks, execute connected CI and fix actual build/test defects. Continue P0.8 residual gates below. No new science until qualification.

---

# P0.8 remaining qualification backlog

- P0: resolve and review Rust/npm/Python transitive locks and exact ReportLab 5.1.3; run format/clippy/build and fix failures.
- P0: execute full `make p08` against actual Rust+SQLite+Python+React, PDF and Playwright; include backup/restore restart.
- P0: complete SCA, license, SBOM, secret, static and image scans; validate Linux worker worst-case memory and disk limits.
- P0: real Linux Docker and native macOS qualification; accessibility audit and actual UI performance.
- P0: public source rights and actual representative dataset, no rights assumed; current offline path preserved.
- P1: owner approval for P1.1 draft only after P0.8 qualification; see docs/ROADMAP_TO_V1.md.

Historical backlog below.

---

# Backlog — EnergyTwin Iceland

P0 is approved. Implementation proceeds only in independently verifiable vertical batches.

| Work item | Status | Blocking acceptance |
| --- | --- | --- |
| Stage 2 foundation and eight skills | COMPLETE — foundation tests locally verified | Keep adapter sync green |
| P0.1 PRD/ARCHITECTURE/API/spec, unit and CI | SOURCE CREATED, BUILD UNVERIFIED | Rust compile, GitHub CI, real-browser E2E |
| P0.1 study creation and listing | SOURCE CREATED, BUILD UNVERIFIED | HTTP SQLite persistence and restart test |
| P0.1 64 configurable sources/study | SOURCE CREATED, BUILD UNVERIFIED | numeric validations, CRUD isolation |
| P0.1 optional thermal storage | SOURCE CREATED, BUILD UNVERIFIED | server-side bounds, saved values |
| P0.1 JSON configuration export | SOURCE CREATED, BUILD UNVERIFIED | export content equals persisted config |
| P0.2 hourly data model/fixtures/CSV | SOURCE CREATED, BUILD/E2E UNVERIFIED | QC, provenance, UTC/DST handling, fixture, Rust API test |
| P0.3 reference simulation and energy balance | SOURCE IMPLEMENTED, API/FRONTEND BUILD UNVERIFIED | independent energy conservation oracle |
| P0.4 SciPy/HiGHS LP/MILP optimisation | TODO | strict infeasible status, baselines |
| P0.5 scenario management and comparisons | TODO | comparison of reference and variant |
| P0.6 reproducible report | SOURCE IMPLEMENTED; PYTHON TESTED, BUILD/E2E UNVERIFIED | full HTTP + browser and PDF test on targets |
| P0.7 hardening/benchmarks/E2E/accessibility | TODO | test evidence and UX reviews |
| P0.8 offline release candidate | TODO | lockfiles, packaging, restore, target OS |

Do not mark P0.1 DONE until cargo tests and Playwright pass, lockfiles are
committed and smoke/CI evidence is recorded. Do not claim full P0 readiness.

P0.2 cannot be marked accepted before Rust compile/integration, browser E2E,
version locks, actual API smoke, and target-machine persistence evidence.

## P0.4 — Optimization economic dispatch (implemented in source, not closed)

- [x] SPEC-005 model contract with strict LP/MILP / terminal SOC / separate infeasible diagnostic.
- [x] SciPy/HiGHS sparse formulation, bounded inputs, status mapping and independent physics audit.
- [x] P0.3 same-scenario heuristic comparison with savings eligibility guard.
- [x] SQLite run migration, study-bound API endpoints, snapshots, SHA-256 and idempotency.
- [x] React optimization panel, text warning on infeasibility, chart/table and JSON export.
- [x] Python scientific/SQLite/JavaScript source tests and measured in-process microbenchmarks.
- [ ] Rust compilation, fmt/clippy, HTTP integration and process restart.
- [ ] Frontend production build, real browser test, accessibility review.
- [ ] End-to-end 8760h resource measurements on target and local packaging/restore test.
- [ ] GitHub repository import, lockfiles, CI run and source-based release verification.

P0.5 only after P0.4 gates: explicit scenarios (cold, outage, demand growth, storage), reference vs variant comparison, export of scenario assumptions.

## P0.5 — Single-perturbation comparisons (source implemented; not closed)
- [x] SPEC-006 scenario taxonomy and scientifically limited transformations.
- [x] Per-hour source-availability support in both reference heuristic and strict optimizer.
- [x] Baseline/variant strict optimizer with separate relaxed infeasibility diagnostics and defensible cost-delta guards.
- [x] SQLite immutable snapshots + hashed worker files + study-scoped API and exports.
- [x] React parameters, UTC selection, dotted baseline/solid variant, tabular alternative, clear units and warnings.
- [x] Python numerical, real SQLite migration, Node pure-helper tests and raw Python-only microbenchmarks.
- [x] Cargo API HTTP test source, Playwright source, OpenAPI and CI gate definitions.
- [ ] Real Rust compilation + clippy + Axum HTTP tests including source outage, idempotency and strict infeasibility.
- [ ] React production build + real Playwright browser tests and accessibility inspection.
- [ ] Full year with largest allowed source count, RAM profiling and slow/failed worker resource-limit tests.
- [ ] GitHub commit and passing CI, lockfiles, target OS restart and backup/restore.
- [ ] **Do not mark P0.5 complete or P0.6 accepted until these requirements are checked.**

Next P0.6: consultant-quality HTML/PDF printable report, method summary, provenance and scenario assumptions, explicit scope/uncertainty, strict financial disclaimer, export tests.

## P0.6 — Consultant reports (source implemented; not qualified)
- [x] SPEC-007 contract: strict financial disclaimers, no infeasible savings, embedded provenance.
- [x] Deterministic offline HTML, PDF, CSV and JSON manifest renderers from frozen P0.5 results.
- [x] Rust study-bound read-only API routes + original snapshot SHA check + Python worker limits.
- [x] React report links, accessible HTML chart alternative via full CSV, no remote assets.
- [x] Executed Python ReportLab/PDF text validation, XSS/invalid-input negative tests, Node URL helper tests and renderer microbenchmarks.
- [x] Authored real Axum HTTP integration and Playwright tests, OpenAPI 0.6 and CI source.
- [ ] Compile Rust, run Clippy/fmt/HTTP integration and start real worker-backed server.
- [ ] React build, browser Playwright, keyboard/mobile inspection and macOS font validation.
- [ ] Target-machine benchmark 8760/8784h and worst-case inputs, timeouts, CPU/RAM and concurrency.
- [ ] GitHub commit, passing CI, lockfiles, security audit, offline packaging and backup/restore.

**P0.7 should close all inherited release gates, not merely add more code.**

## P0.7 hardening candidate (2026-12-05)
Source corrections completed, release qualification open. See docs/AUDIT_P07.md. P0.8 packaging and proposed P1 innovation are not approved or implemented.

## P0.8.2 open gates
- Obtain reviewed real Cargo/npm and target-specific Python hash locks via proposal workflow; no candidate auto-approval.
- Run CI on actual repository revision and close compilation, E2E, ReportLab, security, SBOM, deployment and accessibility gates.
