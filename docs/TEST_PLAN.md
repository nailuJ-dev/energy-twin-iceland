# Test plan — live foundation vs proposed application tests

## Stage 2: executable now

- `python3 scripts/check_foundation.py`: required files, skill structure and sync,
  generated adapters, expected workflow guardrails, basic accidental-secret regex.
- `python3 -m unittest discover -s tests/foundation -v`: independent positive/negative
  tests of adapter drift, malformed skill, app absence and bootstrap safety.
- `./scripts/bootstrap.sh`: environment inventory, no implicit installs.

## Stage 3: tests to implement before closing each spec

| Target | Coverage | Test environment |
| --- | --- | --- |
| Rust API | input/ownership, limits, idempotency, errors | real HTTP server + SQLite temp DB |
| Data/CSV | time zones/DST, holes, units, source labels, provenance | deterministic fixtures |
| Numeric engine | hand-solvable LP/MILP, conservation, bounds, infeasible/unbounded | SciPy+HiGHS, independent result checker |
| Worker | claim/lease, restart, timeout, cancellation semantics | actual worker and persisted jobs |
| Frontend | forms/keyboard, loading/error/recovery, chart alternatives | component tests and Playwright |
| Report | CSV formula escaping, source labelling, manifest reproducibility | real generated report and parse |
| Packaging | offline import/simulation/export, backup/restore, rollback | supported macOS/Linux or documented container |
| Security | injection, cross-project, resource exhaustion, path traversal | isolated test data |

## Non-negotiable P0 E2E

`E2E-01` create client study; `E2E-02` ingest 8760h synthetic data and show QC;
`E2E-03` configure N sources with units; `E2E-04` baseline vs storage; `E2E-05`
infeasible strict run labelled correctly; `E2E-06` report and manifest reproduce
inputs/solver config; `E2E-07` restart and persisted study; `E2E-08` rejected path
and ownership violation; `E2E-09` cancellation/recovery clearly communicated.

## Exit evidence

Commit SHA, OS/CPU/RAM and versions, exact command, start/end time, test count,
failed/skipped tests, fixture SHA, logs without confidential data, links to raw
outputs. Do not retroactively claim a red phase if it was not observed.

## P0.2 focused test protocol

1. `make foundation`, `python3 -m unittest discover -s tests/integration -v`
   (real SQLite schema), `node --test apps/web/tests/*.test.js`.
2. `make p02` with cargo, npm and resolved dependencies: Rust fmt, clippy,
   Rust unit/HTTP tests, web unit tests and React release build.
3. Start `make demo` using a **disposable** `ENERGYTWIN_DATA_DIR` and execute
   `python3 scripts/smoke_p02.py` against the actual local Rust process.
4. With server and browser provisioned, execute
   `npm run test:e2e --prefix apps/web` for the real React UI and download flow.
5. Restart server, verify study and dataset still exist; run an actual SQLite
   online backup and restore on a target OS.
6. Benchmark 8760/8784 generation and CSV import, 20 datasets, UI daily chart,
   744-hour page and concurrency. Record actual wall time, RAM/CPU, system and
   commit; report violations and recommend queueing if needed.
7. Import invalid and malformed-offset CSVs, wrong headers, oversized JSON,
   cross-study IDs, unavailable study and missing/duplicate UTC hours.

No full acceptance may be claimed before steps 2–6 are run, reported and pass.


## P0.4 mandatory acceptance tasks

- `python3 -m unittest discover -s services/solver/tests -v` with NumPy/SciPy installed, plus SQLite/schema and Node tests.
- `cargo fmt` / `clippy` / `cargo test` with a **real** Python 3.13 SciPy environment: P0.4 Rust HTTP test exercises strict optimum, idempotency, export, study scope and a second proven infeasible dataset.
- `make demo` on localhost and `python3 scripts/smoke_p04.py`. Verify no persisted false `optimal` result on timeout or invalid source data.
- Playwright actual browser (`apps/web/e2e/optimization.spec.js`) including strict optimum persistence/export and a visible infeasible diagnostic. Run manual keyboard/mobile inspection.
- Target hardware 24h/168h/8760h/8784h, peak memory, 2s concurrency admission, input/output size limits, and 60s hard worker kill; record source/version, commit, OS and CPU/RAM.
- Dependency audit, restore test, permission isolation and source/data provenance before a release tag.

## P0.5 acceptance tests
1. Run `make p05`; this must fail on missing runtime, never return a false green result. Verify `python3 -m unittest discover -s services/solver/tests`, `tests/integration`, `apps/web/tests` and foundation checks separately.
2. Test strict physical balances, min/max under outages, non-overlapping storage charge/discharge, year 8760/8784, full horizon cap, missing time windows, invalid costs, cross-study source IDs, multiplier bounds, malicious unknown fields, nonnumeric NaN/Infinity, bad storage initial SOC and input/output size caps.
3. With Rust/Cargo and SciPy installed, execute `cargo test` (P0.5 HTTP tests), launch the real app, run `scripts/smoke_p05.py`, and verify read/export/idempotence after process restart.
4. Run `npm run build --prefix apps/web` and actual `npm run test:e2e --prefix apps/web`. Manually inspect accessible keyboard/contrast, chart/table data equivalence and desktop/tablet/mobile.
5. Use an independent small analytical case with known cost and infeasible outage. Verify only strict feasible pairs have `variable_cost_delta` and `compared`, and diagnostics cannot be mistaken for valid dispatch costs.
6. Benchmark 24h/168h/8760h/8784h, source counts 1/2/64, memory/CPU, timeout, 48MiB output limit, single worker admission and cancellations. Record hardware, versions, OS, seeds and raw samples. Validate restore with source dataset deletion and immutable run snapshots.
7. Check dependency locks, license scan, secrets audit and release configuration before closing the version.

## P0.6 tests

Mandatory: Python `services/reports/tests/test_reports.py` (determinism, statuses, no invented ROI, escaping, malformed values, all four formats); SQLite and P0.5 prior suites; Node `report.test.js`; Rust actual HTTP test `tests_p06.rs` with ReportLab and SciPy installed; Playwright `reports.spec.js` on a localhost server; visual PDF and screen-reader/keyboard review; restart and verify frozen snapshot after source dataset deletion. No mock should substitute for integration. Use `make p06`; it stops on a missing compiler rather than marking success.
