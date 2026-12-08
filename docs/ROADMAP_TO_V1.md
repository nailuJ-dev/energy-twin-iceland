# Roadmap and release gates — 2026-12-06

## Current release state
P0.7 canonical ZIP received, CRC and internal SHA-256 manifest verified. P0.8 cumulative source changes implemented and partially tested. See AUDIT_P08 and TEST_RESULTS. GitHub last reported empty; no writes or CI in this session. No release tag.

## Ordered P0.8 execution gates
| Gate | Required evidence | Current status |
|---|---|---|
| G00 baseline | canonical ZIP, internal manifest, inventory, source commit if any | PASS integrity; no Git history supplied |
| G01 source audit | inspect code/contracts, prioritize findings | PARTIAL; findings addressed, unresolved risks tracked |
| G02 build | Cargo/npm locks, hashed Python locks, rust fmt/clippy/test, JS tests/build | BLOCKED |
| G03 security | loopback/Host/Origin checks, CSV/XSS/SQL/path tests, worker limits, secrets, SCA/SBOM, image audit | PARTIAL; new direct Linux worker tests pass; full audit blocked |
| G04 E2E | real study workflow, persistence, adversarial cases and cross-study checks | BLOCKED; source tests added |
| G05 science | independent solver/physical validation, analytic/leap-year fixtures | PARTIAL; Python tests pass; real integrated validation open |
| G06 accessibility | axe/manual WCAG 2.2 AA, charts/table, keyboard and responsive tests | PARTIAL; skip link source and browser test added; browser unrun |
| G07 data | dataset-level attribution/licence and technical checks; optional connectors | PRELIMINARY REGISTRY ONLY |
| G08 operations | macOS/Linux install, Docker, backup/restore, rollback, health and resource limits | PARTIAL; SQLite recovery and Linux bootstrap tested; real server/Docker unrun |
| G09 release | clean commit, CI evidence, risk register, SHA-256, docs and benchmark artifacts | BLOCKED |

Use the actual commands in DEPLOYMENT.md. Full dependency, licence and vulnerability audits (cargo-audit/deny, pip-audit, npm audit, OSV, Gitleaks, Trivy), reviewed lockfiles, full CycloneDX/SPDX from resolved dependencies and real image/runtime smoke remain mandatory. No inferred pass from source inspection. ReportLab 5.1.3 remains the target; the runtime guard is unchanged.

## Path to V1.0 (proposed release semantics)
P0.8 qualified local release; P1.1 resilience boundary (draft attached), P1.2 evidence-based counterfactuals (LP duals only where valid, independently replay alternatives), P1.3 value of information (calibrated distributions for real economic claims), P1.4 uncertainty calibration (chronological holdout and interval calibration), P1.5 robust investment (transparent finance, Pareto and regret). Each P1 tranche requires approved specification, published baseline comparisons, evidence gates, and complete cumulative source. V1.0 RC integrates only qualified modules, two OS install checks, annual workloads, full threat model and backup restoration, consultant usability test on at least one representative real dataset with rights and documented calibration status, and documented limits. V1.0 tag only after RC gates and release review. No dates promised. Further spatial/hydraulic/GIS/coupling work remains separate.

## P0.8.2 update
Dependency proposal converter and independent CI steps implemented and tested locally on synthetic inputs. Real lock resolution and CI remain blocked. Next priority is actual toolchain/CI execution and correction of observed failures, not new scientific scope.
