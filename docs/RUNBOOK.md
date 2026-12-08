# Runbook — P0.1 local development

## Startup

`make demo` after installing Rust toolchain and npm dependencies. Check
`http://127.0.0.1:8080/health`. Server binds only to loopback; no remote exposure.

## Data location

`./.local/energytwin.sqlite` by default; local disk only. The parent directory is
created on startup. Do not store data in the source tree under version control.

## Recovery

Stop the API, take a consistent backup of the SQLite database and any future artifacts,
then restart. Before upgrading, take an offline backup. Migrated schemas are automatic
and have no tested rollback in P0.1: keep a matching binary + snapshot before upgrades.

## Diagnostics

- HTTP 403: invalid Host or cross-origin write; access localhost only.
- HTTP 422: physical configuration/units invalid; no partial insert should occur.
- HTTP 404: wrong study or source ID.
- HTTP 500: storage problem; avoid logging study contents or secrets.
- Startup refusal on remote IP: correct safety behaviour for P0.1.

## Limitations

No job runner, no CSV ingestion, no numerical solver, no actual study report.
Full deployment and restoration verification are release blockers.


## P0.4 local optimizer operational note

Install pinned Python scientific dependencies with `python3 -m pip install -r services/solver/requirements.lock` in a dedicated virtual environment. `ENERGYTWIN_PYTHON` can select that interpreter for the Rust child. The Python optimizer path defaults to `services/solver/optimise.py` relative to Cargo's manifest path; override `ENERGYTWIN_OPTIMIZER_PATH` only with an explicitly trusted local file. Do not place secrets in CLI inputs, public exports or log messages. The HTTP call is synchronous, limited to one optimizer process, 2s admission and a 60s subprocess deadline; no cancellation or resume API is provided. A missing dependency or failed HiGHS certification returns an error and no success snapshot. Before production usage, verify backup/restore of the SQLite WAL database and audit resource limits on target hardware. Never bind a remote address without authenticated deployment review.

## P0.6 report support

Report generation invokes an isolated Python3/ReportLab child for at most 30s with 24 MiB input and 12 MiB output. Ensure the same local `ENERGYTWIN_PYTHON` venv used by the solver contains ReportLab 4.4.9. `ENERGYTWIN_REPORT_PATH` is an administrator-only optional path override; never derive it from user-controlled data. A missing package returns 503, not a placeholder PDF. For client confidentiality, do not log report bundles, titles or original CSV. Verify PDF text/visual output on target OS and supported fonts before delivery. The current Docker templates are NOT validated P0.6 installers.

## P0.8 backup and recovery procedure

Use `python3 scripts/backup.py backup /absolute/private/energytwin.sqlite /absolute/private/backup-001` on an existing live or stopped DB. Target directory must not exist; its parent must be trusted and private. The SQLite online backup API includes committed WAL data, not uncommitted transactions. Manifest is written last and contains exact size and SHA-256. Keep a second copy on private storage; encrypt via OS-managed encrypted volume as appropriate. Do not sync raw active DB files. A process/power crash can leave a partial directory without valid manifest; never treat it as a valid backup.

For recovery, stop the application and run `python3 scripts/backup.py restore /absolute/private/backup-001 /absolute/private/restored-001`. Verify checksum, SQLite integrity and foreign keys; tool refuses existing target. Start with `ENERGYTWIN_DATA_DIR=/absolute/private/restored-001 make demo` and validate study visibility, run IDs and report exports. Retain original data for rollback. Backup limit 16 GiB; timeout applies to SQLite backup and checks (disk fsync/hash time can add overhead). Manifest is not a signature or encryption. Only restore trusted locally produced backups; no hostile file ingestion service. Actual SQLite tests passed; service restart and recovery test source still requires Rust build.

P0.8.1: reference migrations must be present in their normal repository layout for backup/restore. Column/default/PK and FK metadata are compared; this is a compatibility check, not a proof of all DDL or authenticity. Hashing is deadline-aware, but individual disk operations can still overrun. Synthetic real-service smoke now captures ordered logical SHA-256 digests of all eight business tables and compares after restart/restore, not just row counts. The real-service gate remains not executed until compiled.
