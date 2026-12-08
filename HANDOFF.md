# P0.8.3 handoff — actual CI, scope frozen

Use the GitHub main branch as source of truth. Run the existing application gate against the candidate locks committed from dependency proposal run 48136484786. Fix real failing steps, do not add features or invent more P0 subversions. Linux x86_64 Python 3.13 wheel lock is target-specific; other targets must get independently reviewed locks. No release until all mandatory gates and security/licence review are complete. P1.1 remains a draft pending P0 qualification and scientific approval.

---

# P0.8.2 handoff

1. Import cumulative source into the intended repository; verify manifest and preserve existing work. No GitHub write made.
2. Run **P0.8.2 propose dependency locks (review required)**. Inspect target, source commit, reports, lock proposals, and formatting diff. Candidate Python requirements are not approved; review per target and use fresh environment with pip --require-hashes --only-binary=:all:.
3. Run application workflow and make p08 in a clean venv. Repair actual compilation, E2E, PDF and audit failures; capture evidence. Resolve Docker/SBOM/macOS/WCAG gates before P1.1 approval.

---

# P0.8.1 handoff

1. Verify archive manifest and import into the intended GitHub repository; preserve any existing commits. No remote commit was made.
2. Run the manual dependency proposal workflow on this exact revision, review Cargo/npm locks and Python wheel graph/hashes plus formatting patch. Resolve ReportLab 5.1.3, create approved hash-locked platform environments, apply verified locks and formatting.
3. Run application CI and `make p08`; obtain actual Rust/React/HTTP/browser results. Logs in `qualification-<commit>` or local `ETW_QUALIFICATION_OUT`. Fix failures, do not bypass.
4. Complete actual Docker/macOS, SBOM, security and accessibility gates; rerun recovery with actual service. No P1.1 integration until qualification and scientific approval.

---

# P0.8 qualification handoff

1. Import this cumulative source snapshot into a Git working tree without overwriting user work. Verify PACKAGE_MANIFEST.sha256. Read AGENTS.md, STATUS.md, docs/AUDIT_P08.md and SPEC-009.
2. Follow docs/DEPLOYMENT.md to resolve reviewed Cargo/npm/Python dependencies; pin and verify transitive hashes, scan licences and vulnerabilities; do not downgrade ReportLab 5.1.3.
3. Run cargo fmt, clippy, tests, Vite build, actual browser and `make p08`. Fix any Rust compilation or frontend failures; no green claim before real execution. The smoke gate now includes actual server restart/restore and count checks.
4. Generate full resolved SBOM; run security/static/secret/container scans, Docker Linux smoke and macOS native qualification. Manual WCAG and target recovery/resource evidence remain required.
5. Close remaining gates and update evidence; then review P1.1 draft before implementation. No remote exposure.

---

# Codex Web handoff — P0.7 hardening candidate

1. Import archive root into the repository, inspect diff and preserve user work. Read AGENTS.md, STATUS.md, docs/AUDIT_P07.md.
2. Install approved Python runtime using requirements.lock and test requirements. ReportLab 5.1.3 is required; do not lower the guard. Verify transitive package locks and licenses.
3. Generate and review Cargo.lock and package-lock.json; commit locks. Run `cargo fmt --manifest-path services/api/Cargo.toml --all` and address clippy/compile errors.
4. Install pip-audit/cargo-audit and Playwright Chromium with browser dependencies. Run `make p07`; require real HTTP/E2E, including restart/recovery, security, access and report tests. Existing audit candidate is not fully compiled.
5. Ensure data directory is private (0700 Unix), bind only loopback, and do not deploy in remote mode. Legacy preloaded add-storage comparisons must be rerun before relying on operating costs.
6. Update test/benchmark evidence, perform manual accessibility and OS-level worker isolation/recovery qualification. Do not start new innovation work until user chooses from docs/INNOVATION_ROADMAP.md.

## Historical P0.6 handoff
# Codex Web handoff — P0.6

This is a **cumulative source archive**, Stage 2 and P0.1–P0.6. Review diffs if the GitHub repository now contains any newer code. Previous connector writes failed 403; verify the repository's installed GitHub app permissions and active account.

1. Read `AGENTS.md`, `STATUS.md`, `docs/specs/007-p06-consultant-reports.md`, `docs/REPORT_GUIDE.md` and the previous P0.4/P0.5 scientific contracts.
2. Install Python 3.13, NumPy/SciPy/ReportLab (`services/solver/requirements.lock`), report test-only `pypdf`, Rust and Node. Create and commit reviewed `Cargo.lock` and `package-lock.json` before claiming release. Check actual dependency compatibility and licenses.
3. Execute `make p06`. If blocked, run individual test groups and address every failure. The top-level check deliberately exits 3 if Cargo is missing; no test masking.
4. Compile Rust; run `cargo fmt`, clippy, tests incl. `tests_p06.rs` (real Axum+SQLite+P0.5 solver+ReportLab worker). Verify duplicate/invalid routes, integrity checks, 404 study isolation, no uncontrolled PDF memory, 30s deadline and failed renderer behavior.
5. Build React and run Playwright `apps/web/e2e/reports.spec.js` on a real localhost server; manually review mobile/tablet/desktop, keyboard access, PDF/HTML readability and Icelandic glyph rendering on supported macOS/Linux.
6. Confirm report HTML has `sandbox` CSP, no remote scripts/assets, file downloads work, original data delete does not invalidate run snapshots, and infeasible cases never advertise cost savings or ROI.
7. Re-run 24/168/8760h reports with adequate repetitions on target hardware, including worst-case 64-source input and 8784h, memory use, timeouts, cold process startups and resource caps. `benchmarks/raw/p06-report-*.json` is Python **in-process only**, not HTTP or product-level latency evidence.
8. Perform software dependency, license, secret and SBOM audit; verify backup AND restore, offline installations, security and regression gates. Update actual evidence/README before labeling P0.6 accepted.

Do not pass a simulator or mock as a real deployment and do not claim any client saving or field calibration. Only commit to GitHub if the integration has write permission and tests genuinely pass.
