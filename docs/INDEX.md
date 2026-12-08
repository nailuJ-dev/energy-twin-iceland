# Documentation index — P0.1

1. `../README.md`, `../STATUS.md`, `../HANDOFF.md` — what exists and what remains.
2. `../PRD.md`, `../ARCHITECTURE.md`, `../BACKLOG.md` — product & architecture.
3. `specs/002-p01-study-configuration.md`, `API.openapi.yaml` — current API contract.
4. `specs/001-energy-model-contract.md`, `NUMERICAL_VALIDATION.md` — future solver.
5. `REQUIREMENTS_TEST_MATRIX.md`, `TEST_PLAN.md`, `TEST_RESULTS.md`, `QUALITY_GATES.md` — tests.
6. `THREAT_MODEL.md`, `DEPLOYMENT.md`, `RUNBOOK.md`, `DATA_SOURCES.md` — safeguards.
7. `BENCHMARK_PLAN.md`, `BENCHMARKS.md` — future benchmark design, no actual scores.
8. `SKILLS.md`, `DEV_WORKFLOW.md`, `DECISIONS.md` — agent and development process.
9. `CAPABILITY_MATRIX.md`, `RELEASE_NOTES.md` — current source vs verified capability.

Documentation is English; P0.4 optimizer source and Python microbenchmarks exist, but Rust/React E2E remain unverified.

- [SPEC-003: P0.2 hourly datasets](specs/003-p02-hourly-ingestion.md)

- [SPEC-004: P0.3 thermal reference simulation](specs/004-p03-thermal-simulation.md)

- P0.3: `specs/004-p03-thermal-simulation.md`, `BENCHMARKS.md` and `TEST_RESULTS.md`.

- [SPEC-005: P0.4 HiGHS strict thermal optimization](specs/005-p04-highs-optimization.md)
- P0.4 evidence: `TEST_RESULTS.md`, `BENCHMARKS.md`, `../benchmarks/raw/p04-python-optimization-*.json`.

- [SPEC-006: P0.5 strict scenario comparison](specs/006-p05-scenario-comparison.md) — assumptions, route schema, negative tests and qualifications.

- [SPEC-007: P0.6 consultant report generation](specs/007-p06-consultant-reports.md) — offline HTML/PDF/CSV/manifest and strict evidence policy.
- [Consultant report workflow](REPORT_GUIDE.md) — supported formats, example commands, caveats and troubleshooting.
- P0.6 raw renderer evidence: `../benchmarks/raw/p06-report-{24,168,8760}.json`. Browser/Rust E2E not yet verified.

- [P0.7 audit](AUDIT_P07.md) — findings and qualification blockers.
- [Innovation roadmap](INNOVATION_ROADMAP.md) — proposals only, not implemented.

- [P0.8 qualification spec](specs/009-p08-qualification.md), [P0.8 audit](AUDIT_P08.md), [deployment](DEPLOYMENT.md), [test evidence](TEST_RESULTS.md).
- [P1.1 decision-boundary draft — approval pending](specs/010-p11-decision-boundary-DRAFT.md).
- [Roadmap to V1](ROADMAP_TO_V1.md), [preliminary data-source register](DATA_SOURCES_PRELIMINARY.md).
- [P0.8.1 evidence and recovery specification](specs/011-p081-evidence-and-recovery.md), [audit](AUDIT_P081.md).

- [P0.8.2 dependency evidence](specs/012-p082-dependency-evidence.md), [audit](AUDIT_P082.md).
