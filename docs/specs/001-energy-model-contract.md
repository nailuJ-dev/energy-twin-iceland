# SPEC-001 — Hourly thermal optimisation model (DRAFT — Stage 3)

Status: NOT IMPLEMENTED. This is a specification input, not proof of code.

## User problem

Energy consultant compares alternative dispatch and thermal storage configurations
for one client site, with cost, service and provenance explainable in a report.

## Inputs (to formalise into a versioned schema)

- Site time zone and horizon, sampling interval in hours, currency and price basis.
- Demand `[t]` MWth and provenance/quality labels.
- Source collection: `id`, `max_mwth[t]`, `min_mwth`, dispatchability,
  `marginal_cost_per_mwhth[t]`, optional conversion efficiency/COP with units.
- Storage: `capacity_mwhth`, `p_charge_mwth`, `p_discharge_mwth`, efficiencies,
  loss rate, initial and terminal SOC, leakage convention.
- Scenario modifications: demands, outages, source capacities, storage and pricing.

## Expected outputs

Run identity and hash of inputs/code/version; solver status and warnings; objective
currency, energy served/unserved MWhth; source dispatch and curtailed heat; hourly SOC;
violations of constraints and energy residual; runtime and solver gap when available.
Never present a soft-constrained run as a strict feasible solution.

## Security and failure behaviour

Reject nonfinite values, NaN, negative physical capacities, invalid units, duplicate
timestamps or unsupported time steps; report holes, DST ambiguities and conversions.
Resource-limit oversized horizons / source counts and handle cancellation honestly.

## Acceptance strategy (not run)

Analytic 2/4-hour cases, property-based conservation tests, independently calculated
objective/constraints, tie-price cases, no-storage equivalence, infeasible demand,
missing data and path/ownership tests. See `docs/NUMERICAL_VALIDATION.md`.

## Out of scope

Reservoir geology, network hydraulics, actual plant control, calibrated savings,
SCADA connectivity, automatic forecasting.
