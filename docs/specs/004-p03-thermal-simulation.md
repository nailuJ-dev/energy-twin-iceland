# SPEC-004 — P0.3 deterministic hourly reference balance

**Status: source implemented, Python unit tests passing; Rust compilation, HTTP E2E and browser unverified.**

One *canonical* Python engine in `services/solver/thermal.py`. Study/dataset/source and optional storage configuration loaded from SQLite by Rust and submitted to Python subprocess through JSON, with 30-second timeout and one concurrent worker. Accepted horizons: first 24/168/8784 available UTC hours; any missing UTC hours is rejected, and quality flags require opt-in. Localhost only; no user network authentication, no equipment control.

## Energy balance

`Σ(source_generation) + storage_discharge + unserved = demand + storage_charge + curtailed` in MWth, per hour. `SOC_next = SOC_prev + η_charge × charge × 1h − discharge × 1h / η_discharge` in MWhth.

All configured source minimums are must-run. If mandatory output exceeds demand, charge storage to its power and energy constraints, then spill surplus. Otherwise use available stored energy first, then increase dispatch of sources sorted by variable cost and source ID. Any unserved demand marks the whole run `infeasible` for strict load service. Charge/discharge never occur simultaneously. The imported CSV production and price series are context, not silently mapped to source capacities or marginal costs. No source availability variation, startup cost, forecasting, self-discharge or terminal SOC fairness rule. Costs account for gross generation. Initial stored energy is not priced. Not an optimal dispatch or validated investment savings.

## API

`POST /api/v1/studies/{study_id}/simulations` body `{dataset_id,max_hours,use_storage?:boolean,allow_flagged_data?:boolean}`. `GET` same collection lists immutable runs. `GET /simulations/{run_id}` returns full input/output snapshot; `GET /simulations/{run_id}/export` downloads JSON. Input & Python worker SHA-256 recorded, duplicate input/engine requests return prior run. Database retains snapshot even after the source CSV is deleted; deleting the study deletes its runs.

## Acceptance tests

11 Python numerical tests include analytical 2h cases, incomplete service, source-order tie-break, SOC, 8760h, missing-hour rejection and independent balance assertions. SQLite snapshot constraints/scoping tests included. Rust integration and Playwright browser tests are **not executed** in this environment. P0.4 is cost optimization via HiGHS, separately specified and unimplemented.
