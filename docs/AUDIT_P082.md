# P0.8.2 — dependency evidence candidate (2026-12-08)

**Not qualified / not released.** Input `energy-twin-iceland-p081-evidence-candidate.zip`: outer SHA-256 and internal package manifest verified. GitHub API: size 0, no commits, main, push permission declared; no write performed. No Rust/Cargo or Docker installed; DNS resolution of index.crates.io, registry.npmjs.org and pypi.org failed. No actual dependency resolution, workflow execution or release tag. No changes to scientific code, migrations or architecture.

| ID | Finding | Correction / evidence |
|---|---|---|
| Q01 | Python unittest discovery can succeed with zero tests or skipped tests | Strict runner; empty and skipped fixtures exit 1. |
| Q02 | Invalid gate names or duplicate IDs could corrupt evidence namespace | Reject malformed or non-topologically ordered gates before output creation; regression test. |
| Q03 | Python proposal lacked usable exact hashed requirements | Offline converter, rejects wrong direct pins, duplicate names, unsupported sources, missing hashes and injection; seven synthetic tests. No real wheel or reviewed lock produced. |
| Q04 | Rust resolution failure prevented npm and Python proposals | Independent conditional CI steps, source commit and platform metadata; YAML parsed locally, not executed. |
| Q05 | YAML parser version and report test dependencies were not consistently covered by audit | Explicit qualification test pin, audit arguments include all three direct manifests; added `pip check`; isolated CI venv. |

Local `make p08`: 18 gates, 5 PASS, 3 FAIL, 10 BLOCKED. Unit tests 157/158 (23 foundation, 48 SQLite/worker, 47 solver, 22 JS, 17/18 report). Nine new tests. The PDF test and runtime version gate both fail because installed ReportLab 4.4.9 differs from required 5.1.3. The new pip consistency gate detects an unrelated MoviePy 2.2.1 / Pillow 12.3.0 conflict in the shared execution environment, not a confirmed application dependency defect. Logs in `audit/p082/native/`. No fresh scientific benchmark because solver code is unchanged.

Open: upload actual source to GitHub; review and commit real Cargo/npm locks and platform-specific Python wheel lock; use fresh venv; actual fmt/clippy/compile/HTTP, Vite, browser, SBOM, security, license scans, Docker and macOS, manual WCAG, pilot. Do not waive gates or change approved ReportLab version for convenience. P1.1 remains a draft pending qualification and scientific approval.
