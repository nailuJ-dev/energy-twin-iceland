# Capability matrix — P0.4 source candidate (2026-11-18)

| Capability | Source implemented | Checks run here | Blocker |
|---|---|---|---|
| Study/source/storage model | Yes | SQLite schema, JS helpers | Rust HTTP/build unexecuted |
| Synthetic hourly and CSV import | Yes | SQLite & JS | Rust HTTP/browser unexecuted |
| Reference thermal simulation | Yes | Python 11 numerical tests | HTTP/E2E unexecuted |
| HiGHS strict economic dispatch | Yes | Python 13 tests, 24/168/year benchmark | Rust HTTP/E2E unexecuted |
| Proven strict infeasibility diagnosis | Yes | Python tests and DB constraints | Actual HTTP E2E unexecuted |
| No simultaneous storage charge/discharge | Yes MILP <=168; audited LP on long horizon | Numerical test and benchmark | Field model unqualified |
| Savings vs feasible P0.3 baseline | Yes | Python+JS tests | No real customer data |
| SQLite optimization snapshots/exports | Yes | 6 DB tests and migration | Rust HTTP and browser not run |
| Scientific benchmark raw evidence | Yes | 24/168/8760 Python-only | No whole-system profiler |
| Scenario perturbation/comparison | No | N/A | P0.5 |
| Consultant export report/PDF | No | JSON snapshots only | P0.6 |
| Native release/backup/restore/browser audit | Not qualified | SQLite tests only | P0.7–P0.8 |

Source or a single successful test **does not imply an accepted application release**.

## P0.5 addendum
| Capability | Source present | Direct evidence | Blocking evidence |
|---|---|---|---|
| Demand/cold/outage/storage variants | Python transformation + Rust API + React | Python analytic tests + JS validation | Rust HTTP/Playwright not run |
| Dynamic per-hour source bounds | P0.3/P0.4 shared model | Python tests for outages/must-run | Field plant mapping unknown |
| Strict cost-delta integrity | Python/Rust/SQLite/JS | Python/SQLite/JS negative tests | Full API not validated |
| Immutable scenario inputs & outputs | SQLite schema / export | SQLite tests + hash conventions | Persistence through actual server restart not run |
| P0.5 paired benchmark | Python only | Raw JSON results (24/168/8760) | End-to-end and RAM measurement not run |
| Financial ROI, uncertainty bands, printable consultant report | Not implemented | N/A | P0.6+ |

## P0.6 addendum — overrides older "PDF not implemented" text above

| Capability | Source in this cumulative package | Local evidence | Release blocker |
|---|---|---|---|
| Standalone consultant HTML | Python escaped template + Rust route | HTML sanitization tests PASS | Actual server/CSP browser verification |
| Offline downloadable PDF | ReportLab PDF + Rust route | 3-page PDF raster/reader tests PASS | Cargo HTTP and macOS/Linux fonts |
| Full UTC hourly CSV + provenance manifest | Read-only snapshot renderer | Python JSON/CSV tests PASS | Rust HTTP/browser E2E |
| Financial infeasibility abstention | P0.5 strict status enforced in P0.6 | Negative tests PASS | Real integrated API test pending |
| Saved-input SHA verification, study scope | Rust report API source | Code review only | Cargo/HTTP cross-study test pending |
| P0.6 renderer benchmark | Python in-process | Raw JSON results | Whole-system latency and RAM missing |
