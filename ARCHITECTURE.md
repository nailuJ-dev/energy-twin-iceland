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
| P0.6 reproducible report | TODO | input hashes, export and HTML/PDF |
| P0.7 hardening/benchmarks/E2E/accessibility | TODO | test evidence and UX reviews |
| P0.8 offline release candidate | TODO | lockfiles, packaging, restore, target OS |

Do not mark P0.1 DONE until cargo tests and Playwright pass, lockfiles are
committed and smoke/CI evidence is recorded. Do not claim full P0 readiness.

P0.2 cannot be marked accepted before Rust compile/integration, browser E2E,
version locks, actual API smoke, and target-machine persistence evidence.

## P0.4 solver integration

The existing Rust/Axum server exposes a study-scoped `/optimizations` resource and invokes `services/solver/optimise.py` as an isolated Python child (semaphore concurrency 1, 2-second queue admission, 60-second outer deadline). Solver input is bounded and read from validated SQLite hourly snapshots; worker use is ephemeral, without network service, and only local host access is permitted. SciPy+HiGHS is the **sole** cost-optimization implementation; P0.3 `thermal.compute` is reused as the independent baseline and physical source validator. SQLite `optimization_runs` records input/output JSON and source/input SHA-256 for provenance.

The Rust worker runs synchronously within the request; it is **not yet** a durable cancellation/recovery queue. A protected multiuser server, historical capability curves, expensive cloud runs, and production-grade resource isolation are outside this stage. See SPEC-005 for LP/MILP formulation, independency audit, scale caps and constraints.

### P0.5 scenario-comparison extension
`services/solver/scenarios.py` is the deterministic scenario transformer and two-run orchestrator; it does not introduce a second solver. Per-hour `source_availability` is validated and applied in `thermal.py` and `optimise.py` to both must-run minima and maximum capacity. No uploaded production or price profile is silently treated as an equipment limit or tariff. `services/api/src/scenarios.rs` authorizes the study-bound source and dataset, builds a canonical input snapshot, hashes the three worker files and serializes execution through a bounded Python subprocess. SQLite migration `202611180004_scenario_comparisons.sql` stores immutable model inputs and solved outputs in `scenario_runs` independently of deleted datasets. The React `ScenariosPanel.jsx` offers real API-backed inputs, side-by-side indicators and an accessible chart/table. Execution is synchronous and bounded (one scenario comparison at a time, 2s admission and 150s outer deadline); a persistent restartable job queue and client authentication on a non-local deployment are NOT implemented.

## P0.6 report boundary

Report generation does not add another scientific decision engine. The Rust API reads an immutable P0.5 scenario snapshot (checks saved input SHA-256, scopes SQL by study_id+run_id), serializes it as a P0.6 bundle and invokes `services/reports/render.py` with `python -I --format ...` in a bounded child process. Python renders HTML/PDF/CSV/manifest from **one validated report view**. PDF uses ReportLab; HTML contains no scripts/remote assets and is served with sandbox CSP. Source definitions, solver status, UTC hours and engine hashes are frozen; study name/timezone are explicitly identified as current display metadata. No PDF files are persisted in SQLite, and no third-party API is needed. The only PDF support dependency is ReportLab, installed in the same Python venv as the scientific solver. Containerized multi-user/off-loopback hosting is not part of P0.6.

## P0.7 shared boundaries
`worker.rs` centralizes deadline, bounded pipe IO, process lifecycle and concurrency. `snapshot.rs` centralizes scoped transactional reads and stored-input validation. The numerical worker remains the sole Python scientific engine. Rust compilation pending.
