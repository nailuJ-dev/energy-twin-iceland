# Claude Code guidance — generated from AGENTS.md

<!-- Do not edit directly. Run python3 scripts/sync_agent_guidance.py -->

# EnergyTwin Iceland — agent instructions

**Read first:** `STATUS.md`, `HANDOFF.md`, `PRD.md`, `ARCHITECTURE.md`, `BACKLOG.md`, `docs/INDEX.md`.
This repository is at **Stage 3 P0.8 qualification: source candidate**. The P0.3 Python reference heuristic and the P0.4 SciPy/HiGHS LP/MILP optimizer exist; Rust/React builds and full HTTP/E2E are not yet verified.

- Purpose: local-first, offline-capable Apache-2.0 thermal energy study tool for consultants.
- Stack approved: React/Vite/JS; Rust/Axum; Python/SciPy/HiGHS for the **single** scientific
  engine; SQLite on a **local disk**; REST/OpenAPI; Docker Compose as optional packaging.
- Safety: no actuator commands, no claims of calibrated geothermal accuracy, no client
  data in Git/CI/logs, no assumption that a generated profile is measured.
- Security: validate all inputs, isolate client studies, enforce access in the server,
  cap resources, use localhost by default, do not auto-enable remote exposure.
- Scientific invariants: MWth vs MWhth; separate electrical units; time zone and hourly
  step explicit; energy conserved within stated tolerance; infeasibility must be surfaced.
- Workflow: numbered spec -> independent failing test (if feasible) -> minimal code ->
  check -> evidence -> spec closure. Never fabricate a test, benchmark, audit or CI result.
- Truthful always-available commands: `python3 scripts/check_foundation.py`,
  `python3 -m unittest discover -s tests/foundation -v`,
  `node --test apps/web/tests/*.test.js`. Current full gate: `make p08` (also requires approved Python dependencies, lockfiles, Rust/Node and browser).
- `./scripts/check_p01.sh` and `./scripts/check_p02.sh` validate targeted subsets. `./scripts/check.sh` intentionally fails until the entire P0 is implemented; do not bypass it.
- Use `.agents/skills/<name>/SKILL.md` when applicable; check `docs/SKILLS.md`.
- Before changes: inspect files and `git status`; preserve existing working features.
- After changes: update `STATUS.md` and `HANDOFF.md` with commands, facts and next task.
- If an ambiguous specification changes a safety- or science-critical behaviour, **ask**;
  record noncritical assumptions in `docs/DECISIONS.md`.
- Do not install third-party skills, services, or MCP tools without provenance/permission
  review; never run blind remote install scripts. Never bypass a failing CI gate.

## P0.5 scenario workflow
- Read `docs/specs/006-p05-scenario-comparison.md`. Canonical solver: `services/solver/optimise.py`; `scenarios.py` only transforms study inputs and invokes it twice; per-hour availability defined in `thermal.py`.
- Never report a strict operating-cost delta if either run is infeasible. Never infer CAPEX ROI or weather-dependent load from a multiplier.
- `make p05` is blocking. Separate actual numerical/schema/JS pass evidence from not-run Cargo, browser and CI. Follow `HANDOFF.md` for unresolved build and GitHub permissions.

## P0.6 report invariants
- `services/reports/render.py` owns all report formatting. No separate report math engine or browser-side financial calculations.
- Saved P0.5 strict status controls report comparability; never show ROI or economic saving for infeasible runs.
- Report API is read-only, study-scoped, host-limited and uses an isolated Python subprocess; preserve HTML CSP.
- `make p06` checks reports plus all prior Python/SQLite/JS gates. If Cargo or browser unavailable, report NON EXECUTED; never claim release.
- See `docs/specs/007-p06-consultant-reports.md`, `docs/REPORT_GUIDE.md`.

## P0.7 audit invariants
- Read `docs/AUDIT_P07.md` and `docs/INNOVATION_ROADMAP.md`; no innovation implemented without user approval.
- `worker.rs` is the single subprocess boundary; `snapshot.rs` is the single scientific read transaction and input-integrity boundary. Never hold a SQLite transaction while the worker runs.
- Added storage comparisons must start empty. Historical preloaded-storage studies require rerun; a cost delta is not automatically a saving.
- PDF requires ReportLab 5.1.3. Never bypass the runtime guard or claim full PDF validation with 4.4.9.
- `make p07` is blocking; no release with missing lockfiles, failing audit, Rust compilation or E2E.

## P0.8 qualification invariants
- Read docs/AUDIT_P08.md and docs/specs/009-p08-qualification.md. `make p08` is blocking; no release with missing locks or tests.
- Use scripts/backup.py for consistent backups/restores to new paths; never copy live WAL DB alone.
- Preserve worker_limits.py and loopback binding; Linux-only optional Compose is unqualified. Do not claim a sandbox or verified remote deployment.
- P1.1 draft is not approved implementation. No scientific scope changes without approval.

## P0.8.1 evidence and recovery invariants
- `make p08` now executes independent native gates via `scripts/qualify.py`; FAIL/BLOCKED are nonzero, never a qualified release. Set `ETW_QUALIFICATION_OUT` to a new private directory to retain logs and JSON verdict. Do not publish customer data.
- Manual GitHub workflow `prepare-qualification.yml` produces **unreviewed** candidate locks, wheel resolution and formatting patch; never auto-commit these. Review provenance, security, licenses and diffs before using. CI and all deployment gates remain open until actually run.
- Backup/restore compares schema metadata with the trusted migration chain. Recovery smoke compares logical row digests and study visibility; preserve all migrations alongside the backup script. No claim of authentication or complete DDL equivalence.

## P0.8.2 dependency evidence
- Read SPEC-012 and AUDIT_P082. Never interpret empty or skipped Python suites as passes. Run in a clean venv. Manual CI candidate hashes are unreviewed and target-specific; review actual reports, lock files, advisories and licenses, then install approved locks with `--require-hashes`. Do not bypass missing locks or P1.1 approval.
