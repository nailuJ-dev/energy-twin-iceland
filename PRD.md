# Product requirements — EnergyTwin Iceland

Status: **approved P0 scope; P0.1 implementation candidate**. 2026-11-17.

## Persona and decision

Energy consultants conducting studies for district heating, industrial heat or geothermal
facilities, beginning with Iceland. A consultant must document assumptions, compare
thermal-source and storage scenarios, identify infeasibility and prepare a reproducible
client deliverable. No claim of live telemetry, geothermal-reservoir accuracy or plant
control.

## Invariants

- Local-first, offline after installation; no paid provider; no data exfiltration.
- User configuration never passes as measured or simulated output.
- MWth is thermal power; MWhth is thermal energy. Any electric conversion must be
  explicit. Currency for costs must accompany results.
- Multiple configurable sources from the outset. Storage is optional.
- Scientific code has one Python/SciPy/HiGHS owner, not a parallel Rust implementation.
- A strict infeasible scenario must be reported as such; never invent a feasible result.
- Preserve raw imports; record seeds, provenance, time zones and transformations.
- No actuator command, SCADA control, or unsafe recommendation implied.

## P0 user journeys

1. Study workspace: create/select study, source types and constraints, storage configuration.
2. Import time series: demand, heat source availability, temperature and prices with QC.
3. Inspect chronology, quality flags and units.
4. Define baseline and variant scenarios for weather, outages, demand, storage.
5. Simulate energy balance; optimise bounded multi-source dispatch and storage.
6. Compare metrics and export a reproducible consultant report with limitations.

## Out of scope

Multi-tenancy/cloud SaaS, SCADA write, reservoir model, hard real-time operation,
fully calibrated forecasts, investment advice, large multi-site network optimisation.

## Incremental acceptance

- P0.1: actual HTTP + SQLite + browser forms, multi-source records, optional storage,
  readable configuration export. Must persist on restart and reject malformed values.
  **No simulation, dispatch, weather/CSV import, savings or PDF report claim.**
- P0.2: deterministic 8760-hour generator and robust CSV ingestion, data provenance.
- P0.3: reference energy balance with independent numerical conservation oracle.
- P0.4: LP/MILP optimisation, baselines and explicit infeasibility status.
- P0.5: scenario comparisons and plots.
- P0.6: actual report/reproducibility, export.
- P0.7: security/E2E/benchmarks/a11y and packaging verification.
- P0.8: qualifying release candidate, offline recovery, restore, cross-platform QA.

See `docs/REQUIREMENTS_TEST_MATRIX.md` for evidence and `BACKLOG.md` for sequence.

## Implemented source milestones at P0.4 (not yet production qualified)

The validated P0 scope remains energy consultants performing reproducible offline studies. P0.4 adds strict per-hour cost-optimized thermal dispatch using SciPy/HiGHS and a separate infeasibility diagnostic. Consultant-facing economics are limited to fixed variable generation cost: no CAPEX, tariff modeling, actual industrial control or plant calibration. See SPEC-005 for minimum operating conditions, single-bus storage model, mandatory audit and baseline validity. End-to-end UI/API and deployment require Cargo/Node build and test evidence before declaring release.

## P0.5 single-change scenario comparisons
A consultant selects a study/dataset/horizon and defines one of: cold snap demand multiplier over a window; change in whole-horizon demand; source availability fraction over a window; or adding thermal storage relative to a no-storage reference. Both conditions must be run with the same strict P0.4 physical model, with independent diagnostics for infeasibility. The UI must show reference (dotted) versus variant (solid), an accessible hourly table, units, UTC times, assumptions, strict statuses, energy served/unserved, peak, variable generation cost and an explicit operating-cost delta only if both solves are strictly feasible. The source snapshots and full hourly results must be exportable and reproducible. No financial payback, weather model or plant-control assertion.

## P0.6 consultant reporting deliverable (source candidate)

As an energy consultant, I can export any persisted strict P0.5 scenario comparison as a client-readable standalone HTML document, offline A4 PDF, full hourly CSV and JSON evidence manifest, including input/model/renderer hashes, explicit source assumptions, quality/provenance, status and scientific limitations. No comparative cost is published if either scenario is infeasible. CAPEX/maintenance/financing are excluded, so no ROI or guaranteed saving is claimed. This is a local read-only derived view, not a modified scientific model. Acceptance requires actual Cargo/Playwright E2E and PDF visual inspection on supported macOS/Linux. See SPEC-007.
