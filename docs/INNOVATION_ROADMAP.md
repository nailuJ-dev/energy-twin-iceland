# EnergyTwin Iceland — innovation proposals (not implemented)

2026-12-05. Prioritize a small, testable decision-support layer on top of the existing canonical physics and optimizer; do not build a second solver or AI platform. None of the following proposals has been approved or added to the app.

## Competitive reality

Energy-system optimization and design are established fields. oemof.solph/oemof.thermal and DHNx already support energy and network models; nPro and energyPRO support planning, scenarios and sensitivity. Robust and stochastic district-heating optimization is documented in 2024–2026 research. Novelty is therefore a **product hypothesis**, not a patent or scientific priority claim.

## 1. Decision Boundary & Resilience Engine (recommended first)

Find the combinations of temperature-driven demand assumptions, availability and outage duration at which a site ceases to meet its heat-service objective. Use explicit perturbation envelopes, worst-case feasible/failed scenario witnesses, adaptive sampling/bisection only where monotonicity is justified, solver-derived exact labels, and maps of safe/unsafe/unknown regions. Quantify unserved energy, maximum consecutive deficit, cost and minimal additional firm capacity/storage. Never label an untested region safe. Start with 24/168h, bounded runs, cached snapshot IDs, no live control.

Acceptance: reproduce analytic small-system boundaries; compare with exhaustive grid on small fixtures; report missed-failure rate on held-out scenarios, runtime/solve count, bracket width and uncertainty. Stress-test fixed designs and non-anticipative operating policies, not independently perfect-foresight solutions masquerading as robust policies. Keep deterministic results separate from probabilities requiring calibrated joint distributions.

## 2. Value of Information & Measurement Planner

Use parameter uncertainty, sensitivity and decision regret to determine which measurement, calibration, or engineering study is worth doing next. Examples: hourly heat demand, source availability, storage roundtrip efficiency or variable price. Start with finite scenario sets and decision alternatives; rank by regret reduction and information value relative to measurement cost. Explicitly distinguish EVPI (upper bound), EVSI (requires a likelihood/measurement model) and simple sensitivity. No invented distributions from synthetic data. Benchmark against exhaustive small cases and transparent one-at-a-time sensitivity.

## 3. Robust investment options / no-regret sizing

Compare storage and firm-capacity investments across fixed future scenarios with CAPEX, maintenance, discounting, lifetime, currency and terminal conditions. Use Pareto fronts (annualized cost versus heat shortfall) and minimax regret; avoid monetizing safety by an arbitrary penalty without decision-owner approval. Use operational policies with causal information and hold-out stress tests. Requires finance assumptions and P0 qualification. No current ROI claim.

## 4. Calibration with uncertainty-aware forecasts

Calibrate heat-load models using temperature, lagged demand and calendar variables; baseline degree-day regression plus quantile methods before advanced ML. Evaluate time-separated backtests, MAE, peak errors, empirical interval coverage/width and performance in cold extremes; use conformal calibration with explicit time dependence assumptions. Use source profiles only after real measured dataset availability and rights verification. Add Icelandic Meteorological Office and Orkustofnun adapters with caching/provenance; public data are not automatically redistributable or hourly plant telemetry.

## 5. Evidence-driven counterfactual explanations

Answer 'why did the optimum change?' with active constraints, exact perturb-and-resolve witnesses, and shadow prices only when their LP interpretation is valid. Discrete MILP constraints require counterfactual re-solving rather than unsupported dual interpretations. Each report links inputs, solver status, limits, and hashes; optional offline LLM may summarize structured evidence but cannot invent or change results. Benchmark exactness of explanations and independent replay.

## Proposed sequence

Close P0.7 build/security/browser/recovery; P0.8 reproducible offline release and verified data connectors; then P1.1 decision boundaries (1), P1.2 explanations (5), P1.3 value of information (2). Real data/calibration (4) and investment economics (3) after validation of client needs and assumptions. Proposed sequencing, not user-approved scope.

## References (external research, not code dependencies)

- oemof libraries: https://oemof.org/libraries/
- nPro district heating design: https://www.npro.energy/main/en/knowledge/energy-systems/software-tool-calculation-district-heating
- energyPRO district heating: https://www.emd-international.com/district-heating-in-energypro
- Stochastic district-heating production optimization (2024): https://link.springer.com/article/10.1007/s12667-024-00698-0
- Decision-robust planning (2026): https://doi.org/10.1016/j.enconman.2026.121793
- Sequential district-heating investment under uncertainty (2026): https://doi.org/10.1016/j.enconman.2026.121433
- Uncertainty-aware thermal load forecasting (2026): https://link.springer.com/article/10.1186/s42162-026-00702-0
- Climate-resilient system stress events (2025): https://doi.org/10.1016/j.adapen.2025.100235
- Icelandic weather API: https://api.vedur.is/weather/ ; conditions: https://en.vedur.is/about-imo/the-web/conditions/
- Orkustofnun heat statistics: https://orkustofnun.is/en/information/numerical_data/heat
