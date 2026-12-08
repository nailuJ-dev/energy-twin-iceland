# P0.8 current qualification gate

`make p08` and `make check` invoke the same current executable gate. It runs tests, validates approved runtime/locks, formats and compiles Rust, scans dependency vulnerabilities, builds the frontend, starts a real disposable server and runs Playwright. It remains blocked in this environment. Python/JS static lint and manual WCAG, SBOM/licence review, OS sandboxing and actual recovery verification still require explicit evidence before release. Historical P0.1–P0.6 workflows are manual; foundation and current application qualification run on PR/push. No ignored failures.

## Historical policy (retained for context)
# Verification gates and honest build state

This package has two distinct checkpoints:

1. **Foundation gate (Stage 2)**: Python standard library validator, unittest suite,
   agent-sync check and basic repository hygiene. Does not prove an app exists.
2. **Application gate (Stage 3 onward)**: Rust, React, Python engine, boundaries,
   numerical, E2E, accessibility, packaging and smoke tests. Not runnable today.

## Required full gate sequence (fixed contract; adapt commands once code exists)

1. Formatting/lint for each supported language (`cargo fmt`, `cargo clippy`,
   JS format/ESLint, Python formatter/linter).
2. Targeted unsafe patterns, secret scan, dependency integrity, licence/SBOM review.
3. Rust compiler/types, JS static analysis and Python type checks where applicable.
4. Unit tests (including math oracles) with deterministic fixtures.
5. Architecture boundary and module-dependency tests.
6. Real integration: SQLite migrations, API contracts, worker, artifact storage.
7. UI component tests and API-backed flows, not mock substitutes.
8. Playwright E2E: create/import/model/solve/compare/export; negative, interrupted
   and cross-study tests on a running actual service.
9. Automated accessibility + manual keyboard/focus + visual desktop/tablet/mobile.
10. Release builds, offline demo smoke test, backup AND restore exercise.
11. Security, dependency and numeric validation gates relevant to P0.

The `scripts/check.sh` entrypoint **will fail** until the Stage 3 code/configuration
and operational checks exist. Never use `|| true`, `if: false`, `continue-on-error`,
ignored assertions, or placeholder green tests for the app gate. Any intentionally
unavailable test must be recorded NOT EXECUTED with reason; it cannot count as PASS.

## CI policy

`foundation.yml` runs Stage 2 checks on PR/push. `application.yml` is manually
triggerable and intentionally fails while the runtime is missing; Stage 3 must enable
PR/push triggers and branch protection after implementing required checks. Dependency
checks need actual lockfiles; absence is a release blocker, not an audit pass.

For noisy performance measurements, use multiple repetitions, same machine class and
thresholds with declared variability; do not fail a build on a single noisy p95.

## P0.8.1 independent evidence
`make p08` invokes `scripts/qualify.py` with a new private evidence directory. Each fixed gate records PASS/FAIL/BLOCKED, duration, exit code, prerequisites and a log when executed. The aggregate remains nonzero if any gate fails or is blocked. `complete` means the gate list was traversed, not that tests passed. This covers automated native checks only. Missing Cargo/npm locks, transitive Python hash locks, SBOM, real Docker and manual WCAG remain release blockers. See SPEC-011 and `AUDIT_P081.md`.

## P0.8.2 qualification integrity
Python suites fail on zero tests, skips and expected failures. Gate graph is checked before evidence creation. `pip check` is an additional independent gate and must run in a clean project environment. All three direct dependency manifests are included in version/audit checks; platform-specific reviewed hash locks and wheel provenance remain release gates.
