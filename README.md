# Current delivery: P0.8.2 (not qualified)

Engineering qualification candidate; see [audit](docs/AUDIT_P082.md) and [handoff](HANDOFF.md). No change to scientific scope.

---

# EnergyTwin Iceland — P0.8.1 qualification evidence candidate

**Not a qualified release.** Cumulative P0.8 plus independent gate evidence and hardened backup/recovery. Run `make p08`; see [audit](docs/AUDIT_P081.md), [deployment](docs/DEPLOYMENT.md), [handoff](HANDOFF.md). The manual dependency proposal workflow supplies unreviewed candidates, never a release.

---

# EnergyTwin Iceland — P0.8 qualification candidate

Cumulative P0.1–P0.8 source; **not a qualified release**. See [current status](STATUS.md), [audit](docs/AUDIT_P08.md), [deployment](docs/DEPLOYMENT.md) and [handoff](HANDOFF.md). `make p08` is the current blocking gate. The P0.8 adds backup/restore, worker limits, reporting validation and local packaging candidate; earlier capabilities are preserved. No P1 innovation is implemented. Historical sections below describe prior source candidates and are not current installation instructions.

---

# EnergyTwin Iceland — P0.4 source candidate

Open-source (Apache-2.0), offline-first thermal study tool for energy consultants. The repository bundles P0.1 client studies/equipment, P0.2 hourly synthetic/CSV input and provenance, P0.3 real deterministic reference thermal simulation, and **P0.4 SciPy/HiGHS strict variable-cost optimization** with explicit infeasible diagnostics and comparable-reference safeguards. Source implementation and numerical/schema/JS tests exist; Rust build, UI E2E and full application qualification are not yet verified. Not a calibrated geothermal model, financial investment guarantee or industrial controller. No paid network service is required at runtime.

## Local development (macOS / Linux)

Prerequisites: Rust/Cargo, Python 3.13 recommended for pinned SciPy 1.17, Node 24 recommended, npm. Dependency download may be required for first build; generated lockfiles still missing and must be committed after validation.

```sh
make foundation
python3 -m unittest discover -s services/solver/tests -v
python3 -m unittest discover -s tests/integration -v
node --test apps/web/tests/*.test.js
cargo fmt --manifest-path services/api/Cargo.toml --all
cargo test --manifest-path services/api/Cargo.toml --all-targets
npm install --prefix apps/web
make demo
```

In another terminal while the Rust service is running:

```sh
python3 scripts/smoke_p03.py
cd apps/web && npx playwright test
```

The UI is served on `http://127.0.0.1:8080` from an existing `apps/web/dist` build. SQLite stores data under `.local/energytwin.sqlite` unless `ENERGYTWIN_DATA_DIR` is configured to a local disk. Do not use SQLite WAL on a shared filesystem.

## Consultant workflow

Create a client study, add one or more sources (must-run min MWth, maximum MWth, variable cost per MWhth), configure optional storage (MWhth, power, efficiencies), and generate a synthetic annual profile or import strict UTC-offset CSV. In *Thermal balance*, select a dataset, 24h/168h/full-year horizon, and whether to use configured storage. The calculation reports hour-by-hour source dispatch, served/unserved demand, curtailment, state of charge and variable cost. Export a versioned input/output JSON with SHA-256 of inputs and Python engine. Repeated identical inputs+engine return an existing saved run.

The reference is a **simple greedy heuristic**: must-run output is always produced; surplus is stored or spilled; deficits use available storage, then additional sources in increasing marginal-cost order. **It does not optimize storage across time, and its scenarios do not prove economic savings.** Any unserved heat is flagged *infeasible for strict service*. No terminal SOC constraint, self-discharge, source availability forecast, ramping, measured geothermal calibration or actuator commands. Imported production and price columns are contextual rather than silently treated as source limits or tariffs. See [P0.3 specification](docs/specs/004-p03-thermal-simulation.md).

## Delivery and qualifications

- `make p04` runs all available foundational and numerical tests, then Rust/React checks; it fails explicitly when Cargo or npm is unavailable.
- `make check` is still intentionally gated until the full P0 implementation and lockfiles exist.
- `docs/TEST_RESULTS.md` identifies which tests actually ran; full Rust compilation, browser E2E and deployment are not yet verified.
- `docs/API.openapi.yaml` declares the local API. `STATUS.md`, `HANDOFF.md`, `BACKLOG.md` provide the current truth and next tasks.

The GitHub repository was inspected but remained empty; the linked GitHub app returned 403 on a create-file attempt. This archive is a complete source delivery but **not** a GitHub commit.

## P0.4 strict cost dispatch (code present; full app acceptance pending)

P0.4 uses the same study and hourly data as P0.3. Specify one or more thermal sources with fixed nonnegative variable cost per MWhth; optionally configure a finite thermal store. The optimization panel computes least-cost dispatch under a strict requirement to serve all demand. Source minima are **must-run**, excess heat may be curtailed. The `terminal_soc_policy=at_least_initial` option prevents consuming initial stored heat without replenishing it. With storage and up to 168 hours it uses a mixed-integer storage on/off mode; for longer horizons it uses a sparse LP and rejects any non-physical simultaneous charge/discharge output.

If a strict schedule is impossible, the API explicitly returns `status=infeasible`, `totals=null` and a separate `diagnostic` with minimum unserved heat; diagnostic cost is **not** a valid fully-served cost. Savings are only displayed when the P0.3 reference meets the *same* strict demand and terminal conditions. Uploaded production and prices do not automatically change equipment availability or source variable cost. No forecast or real site savings are asserted.

### Setup (macOS/Linux with Rust, Python 3.13 and Node 24 installed)

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r services/solver/requirements.lock
npm install --prefix apps/web
make p04                       # full gate; may first require Rust formatting/fixes
make demo                      # browser http://127.0.0.1:8080 (loopback only)
# In a second shell, with the local server running:
python3 scripts/smoke_p04.py
```

P0.4 adds `GET/POST /api/v1/studies/{study_id}/optimizations`, `GET .../{run_id}` and `GET .../{run_id}/export`; see `docs/API.openapi.yaml` and `docs/specs/005-p04-highs-optimization.md`. Native local `make demo` is the intended development path. Stage 2 Docker templates are **not a qualified runnable production deployment**.

Source code and Python/SQLite/JS tests have been checked. The **Rust build, integrated server, browser and CI have not** in this environment. `Cargo.lock`/`package-lock.json` are pending dependency resolution and must be generated and committed; no CI-green or production-ready claim.

Standalone scientific tests and repeatable microbenchmarks:

```sh
python3 -m unittest discover -s services/solver/tests -v
python3 -m unittest discover -s tests/integration -v
node --test apps/web/tests/*.test.js
python3 scripts/bench_optimization.py --hours 8760 --repeats 7 --output benchmarks/raw/p04-python-optimization-8760.json
```

## P0.5 — compare an hourly reference with a scenario (source candidate)

The Scenarios panel provides four *single-perturbation* variants: a bounded cold-snap demand multiplier over selected UTC hour indices, a whole-horizon demand multiplier, a partial heat-source outage, and additional thermal storage against a no-storage baseline. Each case is independently solved with the strict SciPy/HiGHS optimization from P0.4. Result and original input snapshots are persisted, hashed and downloadable as JSON. Infeasible cases have separate diagnostic data **but no defensible cost delta**.

- For storage addition, operating-cost delta excludes equipment CAPEX, maintenance and financing. A nonzero initial store is precharged energy; the model does not monetize its supply.
- For cold snaps, the multiplier is a consultant assumption, **not** an Icelandic weather prediction. Source outages multiply both minimum must-run and maximum generation output for the chosen hours.
- The chart compares reference (dotted) and variant (solid), with a UTC hour selector and matching accessible table; at most 168 points are visible per chart. The full series is saved in the JSON export.
- Routes: `GET/POST /api/v1/studies/{study_id}/scenarios`, `GET /{run_id}` and `GET /{run_id}/export` under this collection. The caller must use a dataset and source from the specified study.
- Local-focused check: `make p05` requires Python/NumPy/SciPy, SQLite, Node, Cargo and a frontend build; if Cargo is unavailable the gate fails with code 3 rather than pretending the API works. Start the actual app using the existing `make demo` once dependencies are available, then run the HTTP smoke and browser tests.

**Qualification:** source and local numerical/schema/JS tests exist. Rust build, Vite production build, Playwright, whole-system performance and user hardware backup/restore remain NOT EXECUTED in this environment. See `docs/specs/006-p05-scenario-comparison.md` and `docs/TEST_RESULTS.md`.

## P0.6 — Offline consultant reports

Reports are generated directly from **saved scenario runs**. No re-optimization, public service or internet access is needed:

- `GET /api/v1/studies/{study_id}/scenarios/{run_id}/report.html` — self-contained HTML print preview, restrictive CSP;
- `.../report.pdf` — ReportLab A4 PDF download;
- `.../report.csv` — all UTC hours and both strict/diagnostic outcomes;
- `.../report-manifest.json` — SHA-256 evidence, renderer/model version and limitations;
- original `.../export` — complete P0.5 JSON for solver replay.

Install Python/NumPy/SciPy/ReportLab in the **same local virtual environment**:

```bash
python3 -m pip install -r services/solver/requirements.lock
python3 -m pip install -r services/reports/requirements-test.lock  # PDF test reader only
make p06
```

For an independently runnable illustrative example (no Rust server), regenerate the fixtures and reports with:

```bash
python3 scripts/build_p06_fixture.py
python3 -I services/reports/render.py --format pdf < tests/fixtures/p06-feasible.json > report.pdf
python3 -I services/reports/render.py --format html < tests/fixtures/p06-feasible.json > report.html
```

**Scientific scope:** P0.5 solver statuses govern what the reports may claim. An infeasible case has no cost-difference or ROI claim. All demonstration data are synthetic and not calibrated. Reportlab is open-source and runs offline; it does **not** require a cloud PDF API. Target macOS/Linux font support, Rust build, real-server HTTP E2E, Playwright and backup/restore remain release blockers.
