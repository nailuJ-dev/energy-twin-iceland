# Numerical validation plan — before scientific code exists

## Conventions

- Thermal power `MWth`; thermal energy `MWhth` with `Δt` hours.
- Electrical power/energy `MWe`/`MWhe`; convert heat pump electric consumption
  according to documented COP and time-specific price, not a unit label substitution.
- Positive source output, charge demand and discharge supply; unmet load >=0.
- Explicit UTC timestamps, local wall-clock display and IANA zone identifiers.
  Handle DST missing/repeated hours using instant-indexed storage.
- State unit efficiencies and whether losses are per hour or interval.
- Choose terminal storage constraint before claiming cross-scenario fairness.

## Independent scientific oracles

1. **Single source**: 2h, 3 MWth demand, cap 4 MWth, no storage => 6 MWhth.
2. **Insufficient capacity**: 2h, 5 MWth demand vs cap 4 MWth, no storage =>
   strict model INFEASIBLE; diagnostic unmet energy exactly 2 MWhth.
3. **Ideal storage**: 2h, source 2 MWth each hour, demand [1,3] MWth,
   1 MWhth storage initially empty with 100% efficiency; feasible via 1 MWh charge
   and then 1 MWh discharge; final SOC=0.
4. **Loss test**: 1 MWh charge with η_charge=0.9 => SOC change 0.9 MWh,
   before losses, not 1.0 MWh.
5. **Zero storage**: output/cost identical to validated no-storage baseline.
6. **Stress**: year-long case with seasonal profiles, intermittent outages,
   declared seed and version; check finite outputs, conservation and bounds.

For all cases, compute residuals using a second, minimal checker that reads the output
rather than duplicating LP construction logic. The tolerance depends on solver scaling
and precision, not a single arbitrary fixed epsilon. Benchmark scripts must record
solver status, primal feasibility, duality/gap when supported, hardware and source SHA.

## Scientific independence

Do not evaluate forecasts using synthetic training-like data alone. If prediction is
added later, use chronological splits, seasonal baseline, MAE/RMSE, interval coverage
and separate evaluation sets. Report uncertainty distributions, correlations and
sampling assumptions. P10/P90 output quantiles are **not** statistical confidence
intervals by definition.


## P0.4 SciPy/HiGHS numerical validation

A sparse multi-source model is generated with one-hour steps and **proven strict** service (`unserved=0`) before any diagnostic. Test coverage includes hand-solved one-source and two-cost cases, storage arbitrage (14 vs 23 variable-cost units), 168h MILP with binary storage exclusivity, 8760h independently audited LP with/without a store, mandatory generation/curtailment, quality/gap rejection and terminal SOC constraints. A cost comparison is only valid when reference heat is fully served and terminal SOC comparable. Solver timeout/limits do not count as optimality.

For infeasible strict problems, two-phase relaxed diagnosis (minimize unmet first, then cost within 1e-7 MWhth of minimum unmet) is independently tested but explicitly excluded from feasible total costs. `status=infeasible` always includes `totals=null` on the strict result. Postsolve checks evaluate hourly generation balance, SOC recurrence, equipment bounds, nonnegative served heat and charge/discharge exclusivity; violations cause a numerical error rather than fake a feasible schedule. See SPEC-005. Field accuracy, real energy price modeling and industrial qualification remain untested.

### P0.5 differential verification
Reference and variant call the same SciPy/HiGHS `optimise.compute()` using independently audited conservation, source bounds and SOC. Partial outages apply `source_availability` to min and max at each affected hour. Test the mathematical boundary (zero outage capacity, 25% available, must-run zero at blackout), demand multiplier and storage initial conditions. Reject any output from a solver that fails status or independent audit. Do not compare optimized cost when the strict problem is infeasible: diagnostics are separate relaxed solutions. Yearly LP may be rejected if charge/discharge exclusivity audit fails. The model is not calibrated to an Icelandic geothermal facility.

## P0.7 regression fixes
Heat-bus residual, storage state residual, source bounds and diagnostic shortfall now use separate checks. Added storage must start empty; existing-storage free terminal SOC is still an explicit assumption. Efficiencies below 0.0001 are rejected to avoid ill-conditioned coefficient scaling. Old outputs are not retroactively certified.
