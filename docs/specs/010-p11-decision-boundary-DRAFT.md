# P1.1 — Decision Boundary & Resilience Engine
Status: proposed, not integrated; conditional on P0.8 qualification and owner approval.

## 1. User outcome and scope
A consultant starts from an immutable, qualified study snapshot, defines a bounded set of disturbances and obtains a verified sample of the feasibility domain, operational margins and evidence exports. No live control, hydraulics, forecast, or probabilistic guarantee. The existing dispatch/optimization worker remains authoritative. Exact existing API paths and schema must be reconciled after baseline intake; the following is a proposed contract, not an implemented interface.

## 2. Mathematical contract
Let demand d_t, source dispatch p_it, charge c_t, discharge u_t, unserved heat l_t (all MWth) and storage energy e_t (MWhth). For hourly step Δt=1 h, verify Σ_i p_it + u_t + l_t = d_t + c_t (include explicit spillage if the qualified baseline allows it); e_(t+1)=r_t e_t + Δt(η_c c_t − u_t/η_d). r_t is the retained fraction per step. Apply source availability, power limits, storage limits and all qualified baseline constraints including terminal SOC, min dispatch and no simultaneous charging/discharging where required. No free initial energy: fixed or explicitly costed initial SOC, identical comparison convention. The exact timing of loss and charge follows the qualified baseline; no silent change. Independent validator computes per-step and total residuals with documented absolute/relative tolerances and rejects nonfinite values.

Use a two-stage lexicographic decision: minimize total unserved heat L=Σ l_t Δt subject to physical constraints; then minimize cost with L constrained to the qualified optimal loss tolerance. The distinction between physical feasibility (a valid trajectory, possibly including load shedding) and service adequacy (all demand served within engineering tolerance) is explicit. Never equate cost-optimal dispatch with maximum adequacy. If the model contains no shedding variable, a separate diagnostic formulation may introduce one while preserving all other constraints; never label a relaxed trajectory as feasible for the original model. If the optimizer times out, a verified full-service incumbent can witness adequacy, but a deficit incumbent alone cannot establish inadequacy. Inadequacy needs a valid lower bound above tolerance or independently established infeasibility for the full-service problem. LP/MILP statuses and validation failures retained. Proposed labels: VERIFIED_ADEQUATE, VERIFIED_INADEQUATE, UNKNOWN, INVALID_INPUT. Distinguish solver-certified infeasible from verified physical trajectory with positive proven minimum deficit. Numeric proofs are conditional on solver tolerances and model assumptions, not physical-system guarantees.

## 3. Perturbation domain
- D01 demand multiplier (dimensionless, nonnegative), optional time window.
- D02 source availability multiplier (0..1), scoped source and interval.
- D03 source outage start (UTC index), duration (integer hours), depth (0..1), explicit end behavior; reject windows outside horizon.
- D04 storage capacity and power (MWhth/MWth), initial/terminal conditions stated and revalidated.
- D05 efficiency and retention, physically admissible ranges; map to baseline conventions.
- D06 cold demand profile: user-provided or calibrated temperature relationship only; synthetic inputs labelled exploratory.
Validate units, bounds, precedence, duplicate transformations, finite numbers, references and maximum scenario count. Canonical serialization uses existing snapshot convention; hash includes engine and solver versions, transforms, tolerance, seed, budget and study input digest. No user-controlled filesystem paths or arbitrary expressions. Do not silently clamp infeasible inputs.

## 4. Search algorithms
A1 exhaustive regular grid for 1–2 dimensions, including endpoints, as reference; use explicit bounded Cartesian product.
A2 seeded scrambled Sobol, powers-of-two initial samples; scale to declared bounds; deduplicate integer-rounded points; add named stress cases and endpoints within budget.
A3 adaptive refinement of mixed-label cells in 1–2 dimensions; sample new midpoints deterministically, prioritize normalized cell diameter and mixed labels, tie-break by lexicographic coordinates. Retain all unknown cells; a homogeneous sample is not a proof of homogeneous region. Pure grid/Sobol exploration in higher dimensions until validated adaptive policy. Maintain audit log of candidates, actual oracle calls, cache hits, budget stops.
A4 optional one-dimensional bracketed bisection only where nested feasibility or analytic monotonicity has been demonstrated for the specific model, fixed other parameters and consistent terminal conditions. Otherwise return sampled intervals without a global threshold. Unknown midpoint stops or triggers bounded retry; never coerce its label.
A5 surrogate/active learning postponed; uncertainty guides query selection only, not status assignment. Hold-out independent oracle samples and report false-safe predictions separately. No interpolation treated as proof.

## 5. Metrics and UI
Unserved MWhth, peak deficit MWth, number of hours above tolerance, first shortage, longest contiguous shortage, source utilization, min SOC, cost only for qualified comparisons. Maximum supportable outage duration reported conditional on start, depth, demand, SOC, and terminal convention; bracket and resolution disclosed. Demand margin is a verified bracket along a declared axis, not an aggregate resilience score. For an outage sweep with varying start, display each start separately; worst observed case not universal guarantee. 2D scatter/cell view shows verified points, unknown/unexplored areas and sample density, with keyboard-accessible data table. Hover and export include run ID, assumptions and solver status. No colour-only encoding.

## 6. Proposed architecture / contracts
Rust orchestration within the existing monolith, reuse worker and snapshot modules. Python scientific process receives bounded JSON spec, emits bounded per-point structured evidence; independent validation before persistence. SQLite additions only after actual migrations inspected. Proposed logical records: experiment (id, study_id, spec_digest, snapshot_digest, state, budgets, version); point (experiment_id, coordinates, input_digest, status, residuals, service metrics, solver evidence); execution log (ordered events). Transactional persistence and scoped reads; unique experiment+coordinate hash. Explicit states queued/running/completed/partial/cancelled/failed. Crash recovery and cancellation must not mislabel uncomputed points. API concepts: create experiment, get status, cancel, paginated points, export evidence bundle. All paths, DTOs and migrations TBD against source. Limit concurrency initially to one experiment, configurable point budget default 128 / hard cap proposed 2048; per-run and overall deadline inherited from qualified limits and configurable. Persist incrementally; immutable finalized evidence and explicit partial status. No new services or dependencies necessary for A1–A4 beyond existing SciPy stack.

## 7. Verification plan
- T01 analytic no-storage source 10 MWth, 8 MWth reference demand: boundary multiplier 1.25, expected exact service at equality.
- T02 10 MWth constant demand, outage of source with 20 MWhth initially usable storage, 5 MWth remaining capacity, unit efficiency, no terminal recovery requirement: exactly 4 hourly outage steps supportable at adequate discharge power; 5 steps minimum 5 MWhth deficit. Explicit initial energy is declared, not free in economic comparison.
- T03 same fixture with discharge limit 4 MWth: first outage hour inadequate; stored energy alone is insufficient.
- T04 losses/efficiencies, nonzero min source power, terminal SOC, no simultaneous charge/discharge; compare independent enumeration on tiny integer cases or analytic examples.
- T05 synthetic nonmonotone oracle with adequate islands; no monotonic shortcut and no inferred cell certification.
- T06 timeout, invalid residuals, NaN, malformed JSON, lower-bound/upper-bound cases; unknown never displayed as safe.
- T07 repeat identical snapshot and seed; stable coordinates and order, numeric metrics within documented tolerances, no stale cache after model/solver/tolerance changes.
- T08 24h, 168h, 8760h, 8784h; compare grid, Sobol and adaptive on fixed independent evaluation points and analytical boundaries. Report number of calls, wall time, peak RSS, bracket widths, unknown fraction and false-safe claims. No numerical target claimed achieved.
- T09 real HTTP study lifecycle, experiment creation, cancellation, restart, cross-study isolation, bounded export, provenance replay.
- T10 keyboard navigation, table equivalence and contrast; screenshots and axe plus manual review.

## 8. Proposed acceptance gates
G1 P0.8 qualified; G2 all analytical fixtures pass; G3 zero unverified labels promoted to verified; G4 deterministic replay within documented tolerance; G5 no regression to P0.8; G6 adaptive approach is optional and ships only if measured to reduce oracle calls against grid at comparable boundary accuracy on declared fixtures (proposed research target 30%, not a promised result); G7 clear disclosure of perfect foresight when each perturbation is optimized with full horizon knowledge. Robust operational policy with nonanticipativity belongs to a separately approved scope. G8 model limitations visible in UI and reports.

## 9. Research starting points, checked 2026-12-06
- Robust energy system design via semi-infinite programming (2025): https://link.springer.com/article/10.1007/s11081-025-10016-x — defined uncertainty sets and all-realization adequacy motivate later robust certificates; pointwise samples do not establish this. Code licence/reproduction not checked.
- A framework for flexibility assessment of district heating and cooling systems (2026): https://doi.org/10.1016/j.apenergy.2026.127973 — multi-dimensional flexibility KPIs motivate explicit metrics rather than a single score. Code licence/reproduction not checked.
- Phase-Adaptive Constrained Active Sampling for Simulation-Verified Planning of Renewable Energy Bases (2026): https://www.mdpi.com/1996-1073/19/16/3917 — motivates comparison of adaptive boundary sampling against fixed designs; no claim that its performance transfers to heating. Code licence/reproduction not checked.
- SciPy Sobol: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html — use powers-of-two samples to preserve balance properties.
- SciPy linprog and milp: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html and https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html — status/bounds must be interpreted using installed versions.
This is a preliminary bibliographic screening, not an exhaustive state of the art or a novelty claim. No external code imported. Full-text method/result comparison, licence and reproducibility review remain before implementation.

## 10. Owner decisions required before integration
Approve adequacy-first objective, conditional pointwise exploration vs robust guarantee, initial 1–2D boundary workflow, no surrogate certification, and the proposed performance gates. P1.1 is not implemented by this document.

## 11. P0.8 integration review (source inspected; proposal only)

- `services/api/src/snapshot.rs::load` reads study, dataset quality, sources, storage and hourly samples in one transaction. Reuse it for an immutable experiment snapshot; existing API only supports 24, 168 or full-year horizon selectors.
- `services/solver/scenarios.py::changed_inputs` accepts exactly one variant: `cold_snap` (multiplier >1 to 3, optional hour window), `demand_change` (0.25 to 2.5), `partial_outage` (availability_fraction 0..1, source ID and optional window), or `add_storage` (empty initial storage, no-storage reference). P1.1 multi-axis transforms need a separately versioned composition contract, not repeated calls to the paired scenario API.
- `optimise.py::compute` returns strict `optimal` or `infeasible` with a separate minimum-deficit diagnostic; other solver statuses raise. Initially classify exceptions UNKNOWN rather than infer infeasibility. Long-horizon LP may fail non-simultaneity validation; retain UNKNOWN, do not claim a boundary. Strict status and checked output witness are necessary for adequate labels.
- Current model has no thermal self-discharge (retention = 1). Do not implement D05 retention or a new loss model without approval. Curtailment is explicit. Source availability multiplies both minimum and maximum, so source-outage monotonicity is not assumed.
- Existing worker deadline, one-worker semaphore and snapshot size caps preclude a synchronous 2,048-point HTTP call. P1.1 needs persisted bounded orchestration with incremental results and cancellation; no new DB engine. Validate max memory/disk/point count and actual workload after P0.8 gate.
- First release should use existing physical parameters and 24/168h fixtures. Proposed budgets (128 default, 2048 cap) must be measured and adjusted before integration. No P1.1 code/migration in P0.8.
