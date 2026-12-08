# P0.8.1 additions

| Requirement | Evidence | Status |
|---|---|---|
| E01–E02 | test_qualification.py, native summary | Local PASS for runner; real connected gates blocked |
| E03 | prepare-qualification.yml | Source only, no CI execution |
| E04–E06 | test_p08_backup.py | SQLite PASS; actual HTTP recovery blocked |

---

# Requirements, tests and observed evidence — P0.1

| Requirement | Implementation | Planned/available test | Observed |
| --- | --- | --- | --- |
| Stage 2 foundation and eight skills | scripts and .agents/skills | Python validator + 7 tests | Re-run with this package |
| API study create/read/list | Rust Axum/sqlx | Rust HTTP test + smoke P0.1 | NOT EXECUTED (no cargo locally) |
| Multi-source static constraints | Rust + SQLite migration | Rust valid/invalid and boundary tests | Rust API NOT EXECUTED; SQLite schema tests PASS |
| Storage with finite efficiency & SOC | Rust + DB checks | Rust HTTP storage test | NOT EXECUTED (no cargo locally) |
| Localhost/Origin guard | Rust middleware | Rust requests with foreign host/origin | NOT EXECUTED (no cargo locally) |
| Persistence after restart | Sqlite WAL + migrations | Rust pool reopen test | NOT EXECUTED (no cargo locally) |
| P0.1 UI/forms | React / Vite | Playwright real browser E2E | NOT EXECUTED (npm dependencies unavailable) |
| UI numeric validation | JS helper | Node built-in test | PASS (2 tests) |
| Export configuration | endpoint + UI download | Rust HTTP + browser E2E | NOT EXECUTED (no server locally) |
| Energy balance & optimisation | NOT IMPLEMENTED | numeric oracles from SPEC-001 | N/A before P0.3/P0.4 |
| E2E full P0 | NOT IMPLEMENTED | P0 acceptance suite | N/A |
| Production packaging + restore | NOT QUALIFIED | target hardware + recover | NOT EXECUTED |

P0.1 source creation is **not** a passing system acceptance test.

## P0.2 additions (2026-11-18)

| Requirement | Source/test | Actual evidence |
|---|---|---|
| Hourly SQLite schema and FK | `202611180001_hourly_datasets.sql`, `test_hourly_schema.py` | 7/7 schema tests PASS |
| Deterministic 8760/8784 rows | `synthetic_csv`, Rust tests | Rust NOT EXECUTED |
| Strict CSV RFC3339 UTC, gaps, flags | `parse_csv`, Rust tests | Rust NOT EXECUTED |
| Atomic ingestion, study-scoped reads | Rust HTTP integration tests | Rust NOT EXECUTED |
| Query max 744 hours, daily chart | `data.rs`, `DatasetsPanel.jsx` | API/browser NOT EXECUTED |
| Client-side validation, chart series | `dataset.test.js` | 5/5 JS tests PASS |
| End-to-end browser flow | `e2e/datasets.spec.js` | Playwright NOT EXECUTED |
| Imported source rights | always user-imported unverified | policy in code; server NOT EXECUTED |
| Generator scientific realism | explicitly NOT CALIBRATED | not a validated physical model |


## P0.4 evidence matrix (2026-11-18)

| Requirement | Source | Actual evidence | Release blocker |
|---|---|---|---|
| Strict cost minimization / analytic cost | `optimise.py` | P0.4 numerical unit tests PASS | Rust-worker HTTP missing |
| Must-run bounds, no simultaneous storage | `optimise.py` | MILP 168h and LP 8760h storage test PASS | Calibrated plant model out of scope |
| Strict infeasible separate diagnosis | `optimise.py` | Numeric tests and SQLite constraints PASS | Frontend Playwright pending |
| Terminal SOC and efficiency | `optimise.py` | Analytic tests PASS | Browser E2E pending |
| SQLite study isolation and idempotency | `optimization.rs`, migration | SQLite 6 tests PASS | Actual Rust HTTP integration pending |
| Consultant optimizer panel/JSON export | `OptimizationPanel.jsx` | JS helper tests PASS | Vite/Playwright pending |
| Source/hash provenance | `optimization.rs` | Source review, SQLite schema | Rust tests pending |
| Whole-system benchmarks | API and UI | Only Python in-process benchmark observed | VPS/macOS/Linux target measurements pending |

## P0.5 requirement/test mapping
| Requirement | Checks | State |
|---|---|---|
| Four scenario transformations with independent canonical optimizer | `test_scenarios.py` | Executed locally |
| Dynamic source min/max, time-window integrity | `test_scenarios.py`, `test_optimise.py` | Executed locally |
| Strict infeasibility diagnostics, no invalid savings | `test_scenarios.py`, `test_scenario_schema.py`, `scenario.test.js` | Executed locally |
| Study-scoped API and worker invocation | `services/api/src/tests_p05.rs` | Source only; cargo not executed |
| Dotted/solid comparison, accessible table and export | `apps/web/e2e/scenarios.spec.js` | Source only; Playwright not executed |
| Reproducible user inputs, JSON exports and hashes | SQLite test + API source | Partial; server restart not executed |
| 24/168/8760 Python pair runtime | `scripts/bench_scenarios.py` | Executed Python only |

## P0.6 matrix

| Requirement | Implementation | Test executed | Test remaining |
|---|---|---|---|
| Report from saved run without re-optimizing | `reports.rs`, `render.py` | Python renderer fixture only | Rust/SQLite worker HTTP |
| Strict feasible/infeasible financial labels | `render.py` | Python negative tests PASS | HTTP and browser E2E |
| HTML injection protection | escaped user fields, HTML sandbox CSP | Python injection test PASS | browser CSP confirmation |
| PDF readable and reproducible | ReportLab 4.4.9 renderer | pypdf and page raster PASS | macOS fonts and target OS |
| Hourly CSV and traceable manifest | frozen P0.5 snapshot | CSV/hash and CLI tests PASS | real HTTP downloads |
| Study isolation and persistence after dataset deletion | Rust SQL and saved `scenario_runs` | Source reviewed only | Cargo `tests_p06.rs` |
| Batch and output resource limits | bounded API and worker | Small Python fixtures only | load/timeout/concurrency CI |


## P0.8 qualification traceability

| Spec | Evidence | State |
|---|---|---|
| Q01 | ZIP CRC + original package manifest; baseline.log | PASS intake |
| Q02 | test_p08_evidence.py, report RED/GREEN | PASS Python |
| Q03 | test_p08_backup.py | PASS SQLite |
| Q04 | test_p08_worker_limits.py, annual-worker.json | PASS direct Python/Linux; Rust pending |
| Q05 | main.rs and tests.rs regressions | NOT RUN Rust |
| Q06 | Dockerfile.api and compose.yaml; YAML parse | source only |
| Q07 | validation.test.js, accessibility.spec.js | JS PASS, browser NOT RUN |
| Q08 | test_p08_oracles.py | PASS synthetic cases |
| Q09 | smoke_application.sh | NOT RUN actual service |
| Q10 | make p08, generate_sbom.sh | BLOCKED PDF and dependencies; full release open |
