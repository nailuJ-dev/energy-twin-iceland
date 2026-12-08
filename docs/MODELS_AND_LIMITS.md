# Models and limits — declaration (Stage 2)

No model has been implemented or validated.

**Intended:** hourly thermal dispatch with multi-source configurable capacities,
variable costs, production availability and an optional finite thermal store.
Proposed LP/MILP using SciPy/HiGHS requires documented objective, physical equations,
losses/efficiencies, time discretization, initial and terminal SOC, exact units and
solver status mapping. See `architecture/ADR-0002-optimization.md`.

**Not intended:** geothermal reservoir physics, realistic geological flow, network
hydraulics, hard real-time operations, actuator commands, real-world calibrated
forecasts, field-validated efficiency guarantees or plant-safe control advice.

**Evidence limitations:** synthetic datasets can test code and explore scenarios but
cannot substantiate real asset savings. Public datasets must undergo source/licence
checks, harmonization and quality assessment. All uncertainty results must identify
input assumptions, method and distribution correlations.

## P0.3 reference heuristic (implemented)

At 1 hour: `Σ generator output + storage discharge + unserved = load + storage charge + curtailed`, in MWth. `SOC_next = SOC_prev + η_charge×charge×1h − discharge×1h/η_discharge` in MWhth. Minimum source outputs are always on. Surplus is charged to storage or curtailed; deficits discharge stored energy before optional sources in ascending marginal cost. This is **not** global optimality or verified industrial advice. No self-discharge, terminal SOC constraint, source availability series, forecasts, COP conversion or control. Imported production/prices are context only. Initial SOC is not priced.


## P0.4 HiGHS model (implemented, scientifically bounded)

**New compared with P0.3:** strict minimization of actual thermal generation variable cost across all hours. `g_i,t` (MWth) has must-run min/max and fixed cost per MWhth; store has bounded charge/discharge/SOC and efficiencies, with optional end SOC >= start SOC; a nonnegative curtailment variable absorbs unavoidable heat. `sum(g)+discharge=demand+charge+curtail` in strict mode, `SOC_t=SOC_(t-1)+ηc*charge*1h−discharge*1h/ηd`. For <=168h with storage, MILP binaries forbid simultaneous charging/discharging; longer horizons use a sparse LP whose returned solution must pass independent physics and non-cycling checks. Two-stage relaxed diagnosis after proven strict infeasibility minimizes unmet heat then cost, explicitly **not** a feasible dispatch plan.

Assumptions: one thermal bus; hour discretization; no charge/discharge ramping, startup costs, minimum up/down times, power thermal/electrical distinction beyond fixed thermal costs, changing source capability, field calibration, downstream network, reservoir model or temperature constraints; no value assigned to terminal energy unless constrained; no uncertainty model. Separate CSV price/production columns are metadata context, not applied to equipment. Terminal SOC not enforced for `free`. Strict baseline savings require equivalent conditions and no unmet heat.

Numeric limits: <=8784 hours; (sources+6)*hours <=150000; 14s HiGHS solve per phase (environment override 0.5..60s); 60s subprocess deadline; 3MB input, 48MiB output; exactly one active P0.4 optimization. No accepted optimization status without independent balance, storage, exclusivity and source checks. Synthetic data cannot support claims of real Icelandic system savings. `docs/specs/005-p04-highs-optimization.md` is canonical.

### P0.5 scenarios — methodological constraints
- Cold snap is **not** calculated from meteorological physics; it multiplies demand by a user-assumed positive factor on UTC hour indices. The original temperature remains contextual and unchanged.
- Whole-horizon demand change is multiplicative, not an endogenous forecast. Results cannot be extrapolated to a future site without calibration.
- Source outage is a consultant-specified interval and multiplier. It scales both minimum and maximum dispatch limits; no heat-source ramp, repair model, stochastic failure, dynamic COP or fuel price is inferred.
- Storage addition runs strictly without storage as baseline, then with a supplied thermal store. Variable cost excludes CAPEX and OPEX. Initial energy must be accounted for in a real commercial analysis; positive initial SOC can produce a misleading apparent operating benefit.
- Only one perturbation is applied to the reference at a time. There are no probabilistic uncertainty bands, multi-site network, hydraulic/thermal-network losses, geothermal reservoir physics, emissions or real-time control.
- Both runs call P0.4 strict HiGHS. Feasible cases permit an operating-cost **difference**, not savings attributable solely to efficiency when demand or infrastructure differs. Infeasible cases have a minimum-unserved *diagnostic* but no strict cost delta or payback.
- P0.4 physical constraints and LP/MILP caveats continue to apply. All results are planning hypotheses pending real data calibration and professional review.
