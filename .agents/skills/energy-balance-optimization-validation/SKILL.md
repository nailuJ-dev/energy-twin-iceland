---
name: energy-balance-optimization-validation
description: Validate thermal energy conservation, hourly storage dispatch, source constraints and LP/MILP solver statuses
---

# Thermal energy balance and optimisation validation

This domain skill is mandatory for any change to simulation, source configuration,
solver formulation, synthetic data generation or numerical report calculations.
Read `docs/architecture/ADR-0002-optimization.md`,
`docs/specs/001-energy-model-contract.md`, `docs/NUMERICAL_VALIDATION.md`.

## Required mathematical checks

1. Write dimensional analysis: MWth * hours -> MWhth; MWe/MWhe separate. Validate
   energy unit and price currency year/basis conversions.
2. Check `Σ source MWth + discharge + unmet = demand + charge + spill` each interval.
3. Verify `SOC[t+1]=(1-loss)*SOC[t]+ηc*charge*dt-discharge*dt/ηd`, initial/terminal
   SOC, physical bounds and losses. State per-step meaning of rate and dt.
4. Define individual source capacity, availability, min-load/ramp if supported;
   unsupported requested constraints must fail validation explicitly.
5. Verify LP linearity and conditions allowing relaxation. If simultaneous charge and
   discharge could be economically selected, use an approved MILP/constraint reformulation.
6. Check optimality status/gap, infeasible/unbounded/limit cases and compare output
   objective to an **independent evaluator** of costs and constraints.
7. Construct small analytic or exhaustive enumeration fixtures (2–4 hours); vary
   prices, outages, capacity, efficiencies, terminal SOC, zero-storage and no-demand.
8. Yearly synthetic test is for reproducibility/stability, not real-world validation.
9. Check scenario delta fairness: same demand/weather/horizon/price/provenance and
   terminal SOC basis unless differences are the scenario itself.
10. Report tolerances, conditioned scales, solver versions and violations; never
    claim plant-safe or calibrated operational recommendations.

For any failed numerical invariant, block release. A solver returning `success` does
not independently prove the thermodynamic model is valid.
