# Benchmark plan (pre-registration; no results yet)

Status: protocol planned for full-product qualification. P0.3/P0.4 **Python-only** measurements have been executed; consult `BENCHMARKS.md` and raw JSON rather than treating this preregistration as observed results.

## Scientific hypotheses

H1: Optimised dispatch meets all declared constraints within numerical tolerance.
H2: Given fair terminal SOC conditions and same inputs, the optimised objective is no
worse than the explicit feasible no-storage or heuristic baseline (when comparison is
mathematically valid). H3: Observed benefits are sensitive to prices, outages,
storage losses and source bounds, not guaranteed.

## Reproducible datasets

- S: 24h analytic cases (feasible, impossible, price-flat, zero-storage).
- M: 168h seasonal representative with a documented deterministic generator seed.
- L: 8760h synthetic complete year; alternate leap year (8784h) and DST tests.
- XL: many independent client studies generated with distinct deterministic seeds.
- I: held-out independent evaluation fixtures, never used for heuristic tuning.

No public data will be bundled until file-level licences and right to redistribute
have been documented.

## Baselines and metrics

Baselines: no storage, reproducible greedy heuristic, LP/MILP optimum or best bounded
feasible result. For exactly identical data/constraints and comparable CPU budgets:
energy served/unserved MWhth; total and marginal cost with currency and price basis;
peak load; hourly SOC; constraint violations; conservation residual; solve wall time;
solver status and MIP/LP gap if applicable; numerical sensitivity.

Performance: CSV ingestion, chart rendering with large series, API requests, 24h/7d/
8760h optimisation and batches; wall time p50/p95/p99 only with enough independent
measurements; peak RAM, CPU, concurrency, IO, cold vs warm cache, timeouts and errors.

## Protocol

Record commit, source SHA, random seeds, data manifest, solver/version, hardware/OS,
CPU/RAM/GPU (GPU not needed), concurrency, repeated runs and exact commands. Keep raw
CSV/JSON and plots in untracked benchmark-results; publish sanitised summaries if
licensing permits. Warm up when relevant; isolate from parallel heavy jobs.

## Acceptance

Proposed targets (NOT OBSERVED): 7d simulation <3s, 7d optimisation <10s,
8760h optimisation exploratory <120s on a defined baseline host. Hard acceptance
thresholds and machine specification are to be approved after pilot measurements.
No quantified speed/savings superiority claim without fair comparator data.

## P0.2 profiling (NOT EXECUTED)

Benchmark fixed seeds 2024/2025 at 8760/8784 hourly points, JSON payload size,
CSV parse and SQLite transaction time, local SSD and VPS economy hardware.
Repeat at least 10 times under controlled CPU/RAM/cache; compare median and
p95 where sample count justifies it. Record memory peak and disk size after 20
datasets. Test 744-hour pages and 366-day overview requests. No synthetic
input is presented as real weather or a scientific accuracy benchmark.

Initial acceptance is functional validity plus no resource-limit violations.
Set performance limits only after actually measuring on the supported hardware.

## P0.5 comparative simulation benchmark protocol
Generate a deterministic 24/168/8760/8784-hour dataset with two sources (cheap geothermal and costly backup) and one 12-hour partial outage of the geothermal source. Use exactly the same two-input, two-solve task for every repeat; keep scenario parameters, hardware/versions, concurrency and warmup fixed. Record Python-only paired solve durations and raw JSON, strict feasibility, violations and output size separately from Rust HTTP, SQLite and UI latency. Run at least five warm repeats for small horizons and seven for meaningful statistical analysis of a candidate release. Include 64-source stress, 2-second worker admission and cancellation failure behavior, and memory peaks on target hardware. Do not claim p95/p99 from three or five measurements. A comparative benchmark is not a field validation, nor does it imply price/availability forecasts.

## P0.6 offline-report benchmarking

Measure all four exports for the same 24/168/8760/8784-hour frozen study: HTML/PDF/CSV/provenance JSON. Include payload bytes, structural validation, Python in-process median with warmup, separate real HTTP end-to-end p50/p95 when sample count justifies, peak RAM, CPU, process startup, two-worker concurrency and 30s timeout. Include an infeasible strict case and non-ASCII client names. Compare renderer versions only on equal input/source settings with fixed fonts. A small-sample microbenchmark must not become an SLA.

P0.6 in-process 24/168/8760 runs were executed and recorded in `benchmarks/raw/p06-report-*.json`; all API, memory and browser measurements remain NOT EXECUTED.
