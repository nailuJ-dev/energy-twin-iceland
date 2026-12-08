# SPEC-006 — P0.5 paired thermal scenario comparisons

Status: **source implemented; Rust/React end-to-end qualification pending**. Date 2026-11-18. User: consultant preparing client studies. Not an industrial plant controller.

## Business value and input flow
The consultant chooses a study, dataset, strict horizon (24/168/full available 8760 or 8784 hours), quality override and variant. Both reference and variant are optimized by the same P0.4 SciPy/HiGHS engine, under a single bus MWth and hourly timestep. Show all physical assumptions and different cases side-by-side with provenance and raw export. P0.5 defines a *scenario difference*, not an investment ROI.

## Four mutually exclusive scenario variants
- **cold_snap**: `demand_multiplier` >1 and <=3 over `[start_hour,start_hour+duration_hours)` (UTC zero-based indices). No weather/load forecast is implied.
- **demand_change**: multiplier 0.25..2.5 over every hour; no seasonal or causal model is claimed.
- **partial_outage**: study-bound `source_id` with `availability_fraction` 0..1 over a bounded hour window. Availability scales both must-run minimum and source maximum hourly, with no ramp/recovery assumptions. The source owner/ID must belong to selected study.
- **add_storage**: baseline has no storage; variant adds capacity (MWhth), charge/discharge power (MWth), efficiencies (0,1] and initial SOC. Terminal policy is free; no CAPEX/OPEX/discount rate is implied.
Only one perturbation per comparison in P0.5. Every parameter is validated by UI, Rust and Python; invalid windows, NaN, inf, unknown source IDs and unknown variant fields reject.

## Scientific kernel and independently audited constraints
P0.5 does not duplicate the optimizer. `scenarios.compute` normalizes the inputs and calls `optimise.compute` twice. P0.4 strict balances, LP/MILP, storage SOC and terminal rules apply to both; `thermal.compute` and HiGHS independently audit explicit `source_availability`. The loader rejects gaps. A full-year relaxed LP is accepted only after physical exclusivity checks; otherwise abort without a result.

## Comparison and status semantics
For each case expose strict `optimal|infeasible`, served/unserved MWhth, peak MWth, final storage MWhth, solver version/status and the independent max residual. **Only when both are strictly optimal** compute `variant_cost - baseline_cost` and optional percentage when reference cost >0. A demand or equipment change makes this a *difference between scenarios*, never a proof of operational savings from better dispatch. If either is proven infeasible, separate diagnostic totals/hours may be shown with unserved load, but strict `variable_cost` and pair delta must be null. Data graphics use dotted reference and solid variant, UTC horizon selectors and a tabular equivalent.

## API, storage, trust boundaries
- `GET/POST /api/v1/studies/{study_id}/scenarios` for list and strict paired solve.
- `GET /api/v1/studies/{study_id}/scenarios/{run_id}` and `/export` for immutable JSON inputs/results.
- Storage migration `202611180004_scenario_comparisons.sql` enforces valid statuses, cost-nullability and study foreign key. Model input/output are frozen in `scenario_runs`; dataset deletion doesn't cascade to past runs.
- Input <=3MB, output <=48MiB, one worker at a time with 2s admission and 150s outer limit; worker SciPy solves have 14s default per-solve cap. No unattended SCADA control. Host/Origin restriction is inherited from P0.1 and only safe on localhost. Only 25 stored scenario runs per study.
- Compute snapshot SHA-256 is based on input JSON; engine SHA-256 includes `scenarios.py`, `optimise.py`, `thermal.py`. Result identifies SciPy version, dataset SHA and synthetic/user origin.
- This is synchronous worker execution. A persistent cancelable jobs queue is not implemented; no “instant cancel” UI claim.

## Tests and acceptance
- Python tests cover analytic costs, windows, scaled must-run minimum, non-cycling, 24/168/8760/8784, out-of-bounds/unknown source and strict infeasibility.
- SQLite tests cover foreign keys, isolated study access, idempotency, `compared`/`not_strictly_comparable` cost invariants and saved snapshots after reopen.
- Node unit tests verify numeric controls, scenario data alignment and no false delta; Rust source tests cover real Axum + Python + SQLite + scope/idempotence/infeasibility; Playwright source tests cover browser workflows.
- Required but **not executed here**: Cargo builds/fmt/clippy and HTTP tests, Vite build, Playwright actual browser, heavy many-source resource tests, backup/restore and CI verification.
- Exit criteria: actual local install of complete P0.1–P0.5, restart persistence, correct and defensible 24/168/year scenario export, strict outlier and erroneous-input rejection, actual hardware and resource evidence, science/UX/accessibility inspection. Do not mark production-grade on numerical tests alone.
