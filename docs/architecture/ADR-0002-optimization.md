# ADR-0002: Hourly thermal energy dispatch and storage

Status: **P0 model proposal with scientific choices awaiting detailed specification**.

## Goal and validity domain

For one physical site, compare reference and variant operating costs and service
quality over 24h, 7d or ~1y hourly horizons. This is **dispatch**, not geothermal
reservoir simulation, hydraulic engineering, unit commitment with unverified physics,
or automatic plant control.

## Initial physical components

- N independently configurable thermal sources (`i=1..N`): thermal capacity MWth,
  availability/time-varying bound, minimum output if meaningful, variable cost per
  MWhth, optional energy input conversion parameters, and source provenance.
- Hourly thermal demand MWth; any demand estimate must be labelled.
- Storage: energy MWhth, charge/discharge MWth, efficiency, self-discharge, initial
  and terminal state-of-charge assumptions, optional upper/lower SOC limits.
- Curtailment and unmet demand: report explicitly, never silently absorb them.

## Discrete model (illustrative; not a validated implementation)

At each hourly interval `t` with duration `Δt` hours:

`Σ_i P[i,t] + discharge[t] + unmet[t] = demand[t] + charge[t] + spill[t]`

`SOC[t+1] = (1-loss_rate[t]) SOC[t] + η_charge*charge[t]*Δt
            - discharge[t]*Δt/η_discharge`

`0 <= P[i,t] <= available_capacity[i,t]` and all storage / source bounds apply.
`unmet >= 0` records infeasibility; strict-feasibility mode must instead return
INFEASIBLE if demand cannot be met. An exploratory soft-constrained model may report
unmet demand with explicit high penalty, not an acceptable operational solution.

`min Σ_t Δt*Σ_i variable_cost[i,t]*P[i,t] + start/other documented costs` only when
those terms have an explicitly implemented, validated formulation. Do not introduce
nonlinear or integer terms without implementing the corresponding actual model.

## Critical pending decisions for Stage 3 specification

- Terminal SOC: equal initial SOC vs freely chosen; free terminal SOC can create
  deceptive savings and must not be defaulted without documentation.
- Simultaneous charge/discharge: forbid via validated linear arguments (if justified)
  or MILP binary variables; test pathological tariffs / zero-loss cases.
- Source min-load, ramping and start-up costs: implement only when known necessary;
  otherwise mark unsupported, not silently ignore requested constraints.
- Heat pump COP and electricity prices: strictly separated MWe/MWth conversions.
- Currency, year, tax / fixed costs, price indices: labels and data source essential.
- Initial dispatch: no-storage baseline and deterministic greedy heuristic.
- Solver statuses: OPTIMAL, FEASIBLE_WITH_GAP, INFEASIBLE, UNBOUNDED, LIMIT, ERROR;
  map HiGHS return codes explicitly without implying objective optimality on timeout.

## Non-negotiable oracle tests

Tiny hand-solvable 2–4h problems, energy-residual properties, zero-storage identity,
charge/discharge bounds, SOC terminal constraints, price perturbations, infeasibility,
independent check of objective and feasibility outside the LP setup, time-zone/step
issues and regression fixtures with known expectations. See NUMERICAL_VALIDATION.md.
