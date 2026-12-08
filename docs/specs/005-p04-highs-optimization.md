# SPEC-005 — P0.4 strict economic thermal dispatch (source candidate)

Status: implemented in source; numerical and schema tests executed, Rust/React/E2E pending. Owner: energy-balance-optimization-validation skill. Date: 2026-11-18.

## User story and P0 boundary

As an energy consultant, I can optimize a **single thermal bus** with up to 64 thermal sources and optional storage using a selected contiguous 24h, 168h or year-long dataset. I can inspect the dispatch, its true variable cost, solver status, physical residuals and reference heuristic, and export inputs/results. This is **not** geothermal reservoir simulation, financial NPV, real-time process control, or field calibration.

## Input contract

Local P0.1 study with ISO currency and configured named sources (must-run min MWth, capacity max MWth, nonnegative variable cost per MWhth). Optional P0.1 store: capacity MWhth, charge/discharge MWth, 0<efficiency<=1, initial SOC MWhth. P0.2 contiguous hourly UTC `demand_mwth`; synthetic or user CSV labelled. CSV `production_mwth`, weather and `price_per_mwhth` are **context only**, not automatically allocated to sources or changed into generation cost. The P0.4 API requires dataset ID, horizon [24,168,8784], optional storage toggle, explicit approval of QC flags and terminal SOC policy `free|at_least_initial`. Missing hours reject optimization. Server and Python enforce a total size cap of `150,000` model variable positions, maximum 8784 hours; input JSON <=3MB and output <=48MiB.

## Dispatch formulation

Each hour `t` (Delta t=1 h), for sources `i`, variables `g_it` in `[min_i,max_i]` MWth, storage `c_t`/`d_t` in MWth, `SOC_t` MWhth, `spill_t` MWth and only for diagnostics `unserved_t` MWth.

**Strict thermal balance:** `sum_i(g_it)+d_t = demand_t+c_t+spill_t`; `unserved_t=0`. **Storage:** `SOC_t=SOC_(t-1)+eta_c*c_t*1h-d_t*1h/eta_d`, with 0<=SOC<=capacity, 0<=c<=charge MWth, 0<=d<=discharge MWth, explicit initial SOC. Optional final `SOC_end >= SOC_initial`; otherwise free. `min_i` is must-run, not an availability factor. `spill` permits shedding excess heat, not silently reducing must-run production.

**Objective:** minimize `sum_t sum_i(g_it * cost_i * 1h)` plus `1e-7` solver tie-breaker for charge/discharge to avoid degenerate cycles. Reported `variable_cost` excludes the tie-breaker and includes actual generation cost even if curtailed. No electricity tariffs, CAPEX, emissions, networks, startup/ramp limits, thermal stratification, self-discharge or uncertainty in P0.4. No terminal-energy value is credited unless policy explicitly constrains SOC.

**Short horizons <=168h with configured storage:** MILP with binary `z_t`: `charge<=charge_limit*z_t`, `discharge<=discharge_limit*(1-z_t)`. **Full-year with storage:** sparse LP relaxation; a physical admissibility audit independently rejects simultaneous charge/discharge and out-of-range SOC rather than pretending the relaxed solution is feasible. Therefore `optimal` on an LP year implies an audited admissible LP solution under these assumptions. No guarantee that a differently modelled real plant obeys the same constraints. Without storage both regimes use LP.

All matrix constraints are built explicitly in SciPy sparse form and submitted to HiGHS. The solver has a configurable [0.5,60] second **per solve** wall limit (14 s default); outer Rust worker deadline is 60 s; at most one P0.4 optimization active, with up to 2 s for admission.

## Strict feasibility and diagnostic separation

1. Solve strict demand service with `unserved=0`.
2. If HiGHS returns **optimal (0)**: check independent hourly thermal balances, storage recurrence, source/storage bounds, nonnegative served energy and no simultaneous cycling. Return `{status:'optimal',totals,hours,diagnostic:null}`.
3. If HiGHS returns **proven infeasible (2)**: run a **separate** relaxed model in two passes: minimize `sum_t unserved_t`, then minimize generation cost with `sum unserved <= minimum + 1e-7`. Verify physics. Return `{status:'infeasible',totals:null,hours:[],diagnostic:{status:'minimum_unserved_relaxation',totals,hours,warning:...}}`. The diagnostic's generation cost **is not a strictly feasible cost**.
4. If solver limit/numerical error/failed audit: return a worker error, no certified output, no DB run. Do not map a time-limited incumbent to proven optimality.

The reference heuristic P0.3 runs on precisely the same source snapshot and dataset. `cost_saving` is non-null only if the baseline meets strict demand and the same terminal SOC policy. Never compare costs as savings if either scenario is infeasible or incomparable. `mip_gap` and SciPy version are retained when available.

## Storage, routing and provenance

SQLite migration `202611180003_optimizations.sql`: study ownership, immutable JSON snapshots, dataset and input/engine SHA-256, status, strict cost or diagnostic unmet quantity, idempotency unique by study/input/engine hashes, max 25 completed runs per study. The original dataset can be removed without destroying the reproducible input snapshot. API:

- `GET/POST /api/v1/studies/{study_id}/optimizations`
- `GET /api/v1/studies/{study_id}/optimizations/{run_id}`
- `GET /api/v1/studies/{study_id}/optimizations/{run_id}/export`

All API requests are bound to localhost Host/Origin controls, study-scoped, and require source/dataset references in the same study. Run-level compute is synchronous for now, with bounded concurrency/timeouts and idempotency, **not yet a persistent cancellable job queue** (future hardening for a general local release).

## Negative cases, threats, gates

Missing dataset/study/source, future-year unsupported horizons, flagged data without acknowledgement, invalid units, gaps/duplicate timestamps, unknown terminal policy, disallowed terminal storage, malformed numeric values, huge matrices, cross-study run IDs, expired worker, solver failure, untrusted CSV, missing SciPy, back-end input limit and output size limit. Reject rather than silently mock or report success.

Tests: `services/solver/tests/test_optimise.py` (analytic cheap/expensive dispatch, storage arbitrage, zero/fixed source, curtailment, terminal SOC, strict infeasibility with diagnostic, independent conservation, 168h MILP, 8760h LP with/without storage); `tests/integration/test_optimization_schema.py` (real SQLite constraints/scoping/idempotency/reopen); `apps/web/tests/optimization.test.js` (no false savings); `services/api/src/tests_p04.rs` (real router+SQLite+Python worker, NOT yet run); browser E2E and smoke test to run in Codex. Test all resource limits, memory/timeouts and solver status separately before any release claim.

## Out of scope P0.5+

Scenario/reference comparisons across outages and investments, time-varying source availability and costs, source-specific COP/electricity conversion, multi-site optimization, sensitivity/Monte Carlo and a consultant PDF report. They require new scientifically reviewed contracts. This specification is a runnable LP/MILP modeling baseline, not a qualified Icelandic thermal system digital twin.
