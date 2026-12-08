# P0.8 measured solver microbenchmarks — 2026-12-06

Synthetic two-source, one-storage deterministic fixture; Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, Linux x86_64, five logical CPUs reported; OPENBLAS/OMP threads=1; one warmup, three sequential repetitions. This is in-process computation only, not a product latency or a comparison to historical machines.

| Hours | Method | Median ms | Max absolute balance residual MWhth |
|---:|---|---:|---:|
| 24 | highs_milp | 8.407 | 1.11e-16 |
| 168 | highs_milp | 51.572 | 9.77e-15 |
| 8760 | highs_lp_independently_audited | 649.242 | 2.22e-16 |
| 8784 | highs_lp_independently_audited | 653.928 | 2.22e-16 |

Raw JSON `benchmarks/raw/p08-python-optimization-{24,168,8760,8784}.json`. Reproduce with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/bench_optimization.py --hours 8784 --repeats 3 --output benchmarks/raw/p08-python-optimization-8784.json`. Separate actual Python isolated worker leap-year run includes process startup and JSON transfer, recorded in `docs/audit/p08/annual-worker.json`; no Rust/HTTP. Peak RSS, target hardware, API/UI latency and batch scalability remain unmeasured.

---

# P0.7 — post-correction solver measurement (2026-12-05)

Annual deterministic synthetic scenario, two sources and storage, 8,760 hours; Python 3.13.5 / SciPy 1.17.0 / NumPy 2.3.5; Linux, one warmup, three sequential repetitions, BLAS and OMP threads set to 1. Median 1,090.771 ms (range 928.301–1,697.915 ms), status optimal, maximum absolute heat-balance residual 2.22e-16 MWhth. Raw evidence: `benchmarks/raw/p07-python-optimization-8760.json`. Command: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/bench_optimization.py --hours 8760 --repeats 3 --output benchmarks/raw/p07-python-optimization-8760.json`. Exploratory in-process measurement only; not a controlled comparison with prior environments, no API or UI timing. Historical evidence below is retained.

---

# Benchmarks — observed results and scientific scope (P0.4)

P0.4 measured **only the in-process Python SciPy/HiGHS solver** on a two-source, one-storage, deterministic synthetic hourly case. Metrics below are not an API, frontend, VPS, target-hardware or production benchmark. No real-site savings can be inferred.

| Horizon | Solver | Median of 7 runs | Range measured | Input SHA256 |
|---|---|---:|---:|---|
| 24 h | `highs_milp` | 8.712 ms | 7.774–9.748 ms | `9b6087acd9e5…` |
| 168 h | `highs_milp` | 72.571 ms | 68.296–74.013 ms | `06cea38a67fb…` |
| 8,760 h | `highs_lp_independently_audited` | 846.622 ms | 807.599–891.096 ms | `7dfd28f9d46b…` |

Procedure: `python3 scripts/bench_optimization.py --hours 8760 --repeats 7 --output benchmarks/raw/p04-python-optimization-8760.json` (similarly 24 and 168). One warmup, seven repetitions, in the same Python process. Inputs use a constant hourly source capability, cheap geothermal supply and expensive peak supply, and an illustrative peak demand cycle. Output includes the full SHA-256 of the input. Program/benchmark sources are available in the archive. No claim of statistical significance or comparative algorithm superiority; median on seven samples is exploratory.

Environment (from raw evidence): Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, OS `Linux-6.18.57-x86_64-with-glibc2.41`, CPU count 5, single sequential calculation, no GPU. CPU model was not reported. Benchmark does **not** control CPU frequency/power state, cold-cache memory, solver implementation across machines, subprocess launch or HTTP overhead. Source code SHA and commit are unavailable because repository is not yet published.

Raw results:
- `benchmarks/raw/p04-python-optimization-24.json`
- `benchmarks/raw/p04-python-optimization-168.json`
- `benchmarks/raw/p04-python-optimization-8760.json`

Other P0.3 Python reference dispatch benchmark remains in `benchmarks/raw/p03-python-thermal-8760.json`; it is not a direct apples-to-apples objective-comparable optimization benchmark. Cost comparisons are calculated on the **same** inputs and only when both reference and optimized dispatch meet strict service and terminal SOC constraints.


Additional leap-year-sized benchmark: **8,784 h**, same two-source, one-storage model, median **812.015 ms** across 7 measured runs; raw `benchmarks/raw/p04-python-optimization-8784.json`. This is 8,784 contiguous hours beginning in 2024, *not field evidence*.

## Pending

Measure 8784h leap year, 64 sources, multiple studies, peak resident memory, worker cold launch, p50/p95/p99 API latency with adequate repetitions, Rust+SQLite persistence, browser first load and 168-point chart, timeout path and concurrency under realistic low-resource VPS conditions. Document solver node counts/gap where applicable and pin the full dependency chain on the target architecture.

## P0.5 paired strict solver microbenchmark
Raw records: `benchmarks/raw/p05-python-paired-scenarios-{24,168,8760}.json`. These tests perform **two independent LP solves**, with two named sources and no storage. Synthetic, deterministic daily load and 12h partial outage. Warmup = 1, repeats = 5 for 24/168 hours, 3 for 8760 hours. OS and exact SciPy/NumPy/Python versions are saved alongside the measurements. A small number of observations does not support p95/p99 claims. **No Rust/API, database, browser, startup, memory or real field accuracy claim** is implied. Repeat on actual target laptop/VPS with measured resource utilization and 64-source cases before acceptance.

P0.5 observed median for this specific synthetic Python-only paired LP task: 24h **7.486 ms**, 168h **17.997 ms**, 8760h **864.156 ms**. Details in raw JSON and `docs/TEST_RESULTS.md`.

## P0.6 CPU-only renderer measurements — 2026-11-19

Same illustrative deterministic two-source P0.5 scenario class. The dataset SHA-256 and input SHA-256 are recomputed from the actual generated hourly fixture for each horizon. 24/168/8760 hourly input/output bundles, one warmup and three recorded repetitions per report format. All are **Python in-process** rendering of saved run snapshots, without Rust HTTP, SQLite, process spawn, frontend, memory profiling or calibrated field data. Only median and range; insufficient observations for p95/p99. See raw evidence `benchmarks/raw/p06-report-*.json`.

| Hours | HTML median | PDF median | CSV median | Manifest median |
|---|---:|---:|---:|---:|
| 24 | 1.332 ms | 20.357 ms | 1.066 ms | 0.732 ms |
| 168 | 4.510 ms | 24.129 ms | 4.701 ms | 3.444 ms |
| 8760 | 197.426 ms | 210.571 ms | 238.188 ms | 201.463 ms |

These local timings are not target-machine acceptance scores. Varying CPU scheduling/caches, PDF font substitution, full-year 64-source inputs and concurrency may change runtime; do not claim comparative superiority.
