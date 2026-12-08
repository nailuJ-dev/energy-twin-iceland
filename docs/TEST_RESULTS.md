# P0.8.2 local evidence — 2026-12-08

157/158 tests pass: foundation 23/23, SQLite 48/48, science 47/47, JS 22/22, reporting 17/18. Native gate 5 PASS, 3 FAIL, 10 BLOCKED. PDF and version gate: ReportLab mismatch; pip check: unrelated MoviePy/Pillow conflict in shared environment. See audit/p082/native and AUDIT_P082.md. No CI, build, browser or Docker execution.

---

# P0.8.1 native evidence — 2026-12-07

| Group | Pass / total |
|---|---:|
| Foundation | 14/14 |
| Integration SQLite/workers | 48/48 |
| Scientific | 47/47 |
| JavaScript | 22/22 |
| Reports | 17/18 |
| Total | 148/149 |

Independent runner: 5 PASS, 2 FAIL, 10 BLOCKED; the two failed gates share the ReportLab 4.4.9 vs 5.1.3 blocker. Raw logs and JSON in `audit/p081/native/`. No release claim. See `AUDIT_P081.md`.

---

# P0.8 qualification evidence — 2026-12-06

**Cumulative source candidate, release BLOCKED.** The actual `make p08` gate ran and exited 2 (Make wrapper), at the PDF test; raw output in `audit/p08/full-gate.log`. Baseline archive and manifest verified; baseline tests repeated in `audit/p08/baseline.log` (120/121).

| Test group | Result |
|---|---:|
| Foundation | 7/7 |
| SQLite and isolated worker integration | 45/45 |
| Scientific solver | 47/47 |
| JavaScript helpers | 22/22 |
| Reporting | 17/18 |
| **Total** | **138/139** |

18 additional tests versus P0.7 (11 integration including 8 SQLite backup/restore and 3 isolated worker tests, 2 science, 1 JS, 4 reporting). Reporting regressions and JS coercion were observed RED then GREEN. Two outdated foundation assertions were updated to require the actual P0.8 blocking gate and explicit unqualified status; initial failure log retained. The final gate retains the failing PDF test; ReportLab 5.1.3 required, installed 4.4.9. No tests skipped in the Linux run. The separate isolated 8,784-hour worker test succeeded (see `audit/p08/annual-worker.json`), not included in the unit-test count. YAML and shell syntax, agent sync checked. No Rust/Cargo, Vite build, actual HTTP/Playwright/restart, Docker, external SCA/SBOM, real data or target OS acceptance. No remote commit. See AUDIT_P08.md.

---

# P0.7 hardening results — 2026-12-05

**Corrected source candidate; release gate BLOCKED.** The current local gate was actually executed and its raw output is preserved in `docs/audit/etw-p07-gate.txt`.

| Test group | Result |
|---|---|
| Foundation | 7/7 passed |
| SQLite integration | 34/34 passed |
| Scientific solver | 45/45 passed |
| JavaScript helpers | 21/21 passed |
| Reporting | 13/14 passed; one PDF test blocked by required ReportLab version |
| Total | 120 passed of 121 executed |

Six scientific regression cases were observed failing/erroring before the corrections, then passing afterward (`docs/audit/etw-red.txt`, `etw-green.txt`). The PDF runtime guard intentionally rejects installed ReportLab 4.4.9; the approved target 5.1.3 could not be installed. The full gate exited nonzero (Make exit 2). No Rust build, HTTP tests, browser tests, dependency vulnerability scan or target recovery exercise was executed. Cargo/rustc and frontend dependencies are unavailable; npm registry DNS resolution failed. OpenAPI/workflow YAML parsing, shell syntax and agent synchronization were checked separately. No remote commit or CI run. See `AUDIT_P07.md` for evidence, remaining risks and decisions. Previous results below are historical only.

---

# P0.6 test results — 2026-11-19

**Source candidate only.** Local Python/SQLite/JS and offline ReportLab PDF tests were executed on this environment, not on an actual Rust API, browser or the target GitHub CI. The earlier P0.5 evidence is retained below for auditability.

| Test group | Locally executed result | Command |
|---|---|---|
| Foundation | **7/7 PASS** | `python3 -m unittest discover -s tests/foundation -q` |
| SQLite migrations / constraints / persistence | **34/34 PASS** | `python3 -m unittest discover -s tests/integration -q` |
| Scientific P0.3–P0.5 | **39/39 PASS** | `python3 -m unittest discover -s services/solver/tests -q` |
| P0.6 ReportLab / CSV / XSS / status / manifest / PDF | **12/12 PASS** | `python3 -m unittest discover -s services/reports/tests -q` |
| JavaScript / link and prior helper tests | **19/19 PASS** | `node --test apps/web/tests/*.test.js` |
| **All executed unit/integration-level tests** | **111/111 PASS** | All above groups |
| P0.6 OpenAPI schema parse and routes | PASS | Python PyYAML parse |
| Canonical agent guidance sync | PASS | `python3 scripts/sync_agent_guidance.py --check` |
| Offline PDF page raster/visual inspection | PASS (3 page illustrative fixture) | PDF skill render script, manual inspection |
| `make p06` gate | **BLOCKED** | Tests execute, release gate exits 3 on missing Cargo (Make wrapper code 2) |

Local runtime: Python 3.13.5; NumPy 2.3.5, SciPy 1.17.0, ReportLab 4.4.9, pypdf 5.9.0; Node 22.16.0; Linux container. CPU model unreported. No GPU needed. Source-level HTML and PDF were generated from synthetic P0.5 scenario outputs. No scientific calibration to a real site is implied.

### Mandatory NOT EXECUTED

- Rust `cargo fmt`, clippy, real Axum HTTP tests `tests_p06.rs`, API startup/restart and worker integration: Cargo/rustc missing.
- `npm run build` and Playwright actual browser E2E `reports.spec.js`: frontend dependencies/browser not installed, API not running.
- GitHub push/PR and remote CI: repository previously empty and connector writes previously refused (403); no commit claim.
- macOS/Linux field installation, PDFs with arbitrary customer font/language, keyboard and WCAG manual review, security dependency audit, SBOM, offline packaging and backup + actual restore.
- Low-memory worst-case source count and 8784h report HTTP path, worker timeouts, load concurrency, real-client data quality and publication licenses.

### Scientific and reporting caveats

- Source data remain synthetic, no geothermal calibration or forecast accuracy claim.
- No ROI, payback, NPV or verified savings. Costs are only variable thermal operating costs between model scenarios.
- Infeasible scenario report contains diagnostics but no comparable operating cost delta.
- PDF equality is tested within one fixed runtime only; cross-platform fonts and versions may differ.
- Renderer benchmarks under `benchmarks/raw/p06-report-*.json` measure Python **in-process** processing only; never use as API/browser latency figures.

---

# P0.5 test results — 2026-11-18

**Local source candidate, not a released or production-qualified application.** The actual tests were executed against this local archive, NOT against GitHub Actions, a live customer site or a compiled Rust API.

## Checks executed in the current container

| Check | Actual result | Command |
|---|---|---|
| Foundation Python tests | **7/7 PASS** | `python3 -m unittest discover -s tests/foundation -q` |
| SQLite migration/integration tests through P0.5 | **34/34 PASS** | `python3 -m unittest discover -s tests/integration -q` |
| Python thermal/optimization/scenario numerical tests | **39/39 PASS** | `python3 -m unittest discover -s services/solver/tests -q` |
| JavaScript pure-helper tests | **17/17 PASS** | `node --test apps/web/tests/*.test.js` |
| Combined executed test cases | **97/97 PASS** | Script-level tests above |
| Foundation structural check | PASS | `python3 scripts/check_foundation.py` |
| Canonical agent guidance sync | PASS | `python3 scripts/sync_agent_guidance.py --check` |
| OpenAPI 3.1 YAML parse + expected scenario routes/schema | PASS | Python PyYAML parse |
| Python P0.5 isolated subprocess (`python -I`) | PASS | JSON stdin/stdout validated using a short 2-hour case |
| `make p05` end-to-end gate | **BLOCKED** | All Python/SQLite/JS/OpenAPI checks completed; shell script returned 3 because Cargo is missing; `make` wrapper exits 2 |

Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0. Linux-6.18.57-x86_64-with-glibc2.41. CPU model not reported by this container. No GPU required.

## Paired strict solve microbenchmarks — Python only

The same two-source, no-storage, synthetic partial-outage comparison uses **two separate sparse HiGHS LP solves** per iteration. No benchmark here includes API, SQLite, React, startup, resource peak or calibrated real-world performance. Raw JSON evidence is under `benchmarks/raw/`.

| Horizon | Repetitions (1 warmup) | Observed median | Range |
|---|---:|---:|---:|
| 24 h | 5 | 7.486 ms | 6.751–9.661 ms |
| 168 h | 5 | 17.997 ms | 17.543–19.920 ms |
| 8760 h | 3 | 864.156 ms | 792.836–873.991 ms |

A few samples are insufficient for p95/p99 or regression thresholds. Workloads and machine differ from real sites; source counts, worker-process startup, peak memory, timeouts and full-year LP with storage require further testing.

## Mandatory checks NOT EXECUTED

| Gate | Status / blocker |
|---|---|
| Rust `cargo fmt`, clippy, compile/test (including actual Axum/SQLite/worker HTTP tests) | **NOT EXECUTED**: Cargo/rustc unavailable |
| Vite production build / npm dependency install | **NOT EXECUTED**: packages unavailable; no `node_modules`/`package-lock.json` |
| Actual localhost server, persisted scenario snapshots after process restart, HTTP smoke script | **NOT EXECUTED**: Rust binary not compiled |
| Playwright browser E2E, keyboard/contrast/manual responsive inspection | **NOT EXECUTED**: server/browser dependencies unavailable |
| CI GitHub commit/PR/workflow pass | **NOT EXECUTED**: repository was empty; previous GitHub write access returned 403 |
| Backup/restore on target OS, 64-source performance, resource bound/timeout/worker failover, user validation | **NOT EXECUTED** |
| SBOM, production dependency audit, live license check / secrets scan | **NOT EXECUTED** |

**Important:** P0.1–P0.4 Rust/React source, inherited from prior archive, has likewise not been compiled or qualified; the P0.5 gate cannot be declared successful. The P0.5 Rust HTTP and Playwright tests are source files only. No plant safety certification, geothermal calibration, investment ROI or customer saving claims.
