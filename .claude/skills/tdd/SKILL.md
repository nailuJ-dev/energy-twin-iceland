---
name: tdd
description: Drive authentic test-first engineering with independent assertions and real integration tests
---

# Test-driven development

Use on every feature or bug after defining its spec and observable failure behaviour.

1. Start from an external user/system contract; construct input and expected output
   independently from code. For numerical tests use hand-computable oracles.
2. Add the smallest meaningful test, run it to see a **real expected red** where
   execution is possible. Record command and failure; never invent red phase.
3. Implement minimally to pass. Run targeted green then refactor and rerun.
4. Add malicious input, malformed dates, missing series, impossible constraints,
   duplicate jobs, interruption and cross-study negative cases.
5. Use actual SQLite, worker and HTTP for integration tests. Mocks are acceptable for
   deterministic unit seams, not an honest substitute for real integration tests.
6. Assert outcomes, not implementation internals; include regression fixture(s).
7. Run `scripts/check.sh` and report observed skipped/failing/blocked gates.

For Stage 2 only, use `python3 -m unittest discover -s tests/foundation -v`.
In Codex Web without runtime, write tests but label NOT EXECUTED and rely on CI after
pushing to GitHub. Never change test expectations simply to match a faulty algorithm.
