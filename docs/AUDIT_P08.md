# P0.8 intake and hardening audit — 2026-12-06

**Status: cumulative source candidate; NOT qualified.** Exact input: `energy-twin-iceland-p07-audited.zip`. CRC and provided file SHA-256 manifest checked before modifying any source. No remote writes, no new migration, no rewrite of solver. Previous P0.7 evidence reproduced (120/121). ReportLab 5.1.3 unavailable in local environment; Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, ReportLab 4.4.9, Node 22.16.0. Rust/Cargo and Docker missing; npm and Rust host DNS failed, pip dependency retrieval unavailable. No lockfiles fabricated.

| ID | Priority | Finding | Correction and evidence |
|---|---|---|---|
| Q01 | High / scientific | Reports trusted coherent aggregate summaries even when hourly heat service was impossible | Validate physical signs and served + unmet = demand. Four RED then GREEN tests in `audit/p08/report-*.log`. |
| Q02 | High / recovery | No operational consistent backup/restore tool; copying WAL database alone unsafe | `scripts/backup.py` uses SQLite online backup, private directory, standalone DB, integrity + FK checks, SHA-256, restore to new directory, no overwrite. Eight real SQLite tests pass, app recovery not executed. |
| Q03 | High / resource | Rust subprocess pipe/deadline limits not OS address-space/CPU limits | Embedded Python bootstrap enforces Linux 2 GiB address-space cap, CPU and individual file caps, core dump disabled. Three direct isolated bootstrap tests PASS; Rust bridge uncompiled; not network/FS sandbox, no process-group cap. |
| Q04 | High / local file exposure | Static tree could contain links to private files; private SQLite path/sidecars could be symlinks | Startup checks in `main.rs` and two Rust unit tests authored, NOT RUN. Assumes trusted local operator and static tree not modified after startup. |
| Q05 | Medium / routing | SPA fallback returned index for unknown API/asset paths | Remove fallback index for absent resources, preserve root index; Rust regression authored, NOT RUN. |
| Q06 | Medium / input | JS Number coercion accepted whitespace, booleans, arrays | Strict string/number input and whitespace rejection, red/green test logs. |
| Q07 | Medium / accessibility | No skip-to-main link; weak footer colour | Skip link, focusable main and darker footer, authored Playwright keyboard test NOT RUN; not WCAG conformance. |
| Q08 | High / deployment | Docker templates were nonfunctional | Combined API+Python+React image candidate; Linux host networking maintains localhost-only bind, explicit nonroot UID/GID, read-only root and resource limits. Removed obsolete unused worker template. Docker build and runtime NOT RUN. |
| Q09 | High / release | Smoke checked DB only once, not actual recovery | Actual E2E -> backup -> restart -> restore -> API visibility and table counts gate authored, NOT RUN. |
| Q10 | Medium / scientific | Limited independent solver comparisons on small storage and leap-year cases | Exact independent discrete enumeration fixtures and 8,784-hour merit-order test pass. No proof for arbitrary continuous system. |

## Residual risk and blockers

- Rust compilation, formatting, clippy, actual Axum tests, React Vite build, real Playwright and actual server recovery remain unexecuted. New Rust code is not claimed compiled. `make p08` remains fail-closed.
- ReportLab runtime guard remains unchanged. PDF output is intentionally blocked in this environment. Full dependency resolution, transitive hash locks, SCA, SBOM, licence, secrets, container and static scans remain open. Direct declared dependency inventory is not an SBOM.
- No same-UID attacker protection or authenticated multi-user access; no TLS remote mode. No claim of OS process tree containment, full sandbox, real plant validation or certification. Resource limits tested on Linux only. Disk/backup encryption is an operator responsibility. Do not restore an untrusted database simply because its digest matches; manifest is not a signature.
- Static tree startup check is not protection against runtime modification by a trusted-but-compromised process. No symlink/hardlink race guarantee for a malicious shared filesystem. Use local private roots and immutable deployed assets. No cross-tenant claim.
- No external dataset acquired. Preliminary source registry retained from prior research; licence and rights must be rechecked per dataset. No claims of actual Icelandic data or model calibration.
- P1.1 specification is for approval only; no new research functionality integrated. No changes to solver economics, initial or terminal SOC policies.
