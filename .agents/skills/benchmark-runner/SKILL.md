---
name: benchmark-runner
description: Design and execute fair reproducible thermal-solver and application benchmarks with raw evidence
---

# Benchmark runner

Read `docs/BENCHMARK_PLAN.md` and `docs/NUMERICAL_VALIDATION.md` before modifying
benchmark scripts. If no working solver exists, return NOT EXECUTED and reasons.

1. Pre-register hypotheses, datasets, reference seed, dataset hashes, baselines and
   numerical criteria before seeing candidate results.
2. Capture OS, CPU/RAM, Python/HiGHS and Rust versions, commit, parameters,
   scheduler concurrency, cache conditions and limits.
3. Compare no-storage and greedy baseline against solver on identical feasible cases
   and fair resource budgets; classify invalid comparisons separately.
4. Re-run enough trials, warm up as needed, capture raw times/memory/solver diagnostics.
5. Verify output physics and solver statuses before measuring speed; a fast wrong
   answer is a failure.
6. Persist raw JSON/CSV, report median/spread, p95/p99 only if sample supports them,
   and name exclusions. No invented data or unsupported 'faster' claims.
7. Update `BENCHMARKS.md` and `TEST_RESULTS.md` only with actual observations.

Use a lightweight agent/script for logs and arithmetic, a stronger reviewer for
scientific inference and regression judgement. Never tune on held-out evaluation data.
