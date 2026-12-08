# Deployment — P0.8 candidate (not qualified)

Single-user, local-only. No unauthenticated LAN or remote deployment. Native macOS/Linux is the primary target. The optional Linux container is a source candidate; no Docker build/runtime has been executed. Use an owned local disk, never network-mounted SQLite WAL.

## Native setup in a connected development environment

Install official Rust stable, Python 3.13 and Node 24; use a private virtual environment. First resolve dependencies and review changes; do not generate fake locks. Commands from repo root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r services/solver/requirements.lock -r services/reports/requirements-test.lock pyyaml pip-audit
cargo generate-lockfile --manifest-path services/api/Cargo.toml
npm install --package-lock-only --ignore-scripts --prefix apps/web
# Review versions, advisories, licenses and transitive Python hashes before committing locks.
cargo fmt --manifest-path services/api/Cargo.toml --all
cargo install cargo-audit --locked
npm ci --ignore-scripts --prefix apps/web
npm exec --prefix apps/web -- playwright install --with-deps chromium
make p08
make demo
```

On macOS install browser via `npm exec --prefix apps/web -- playwright install chromium` instead of Linux OS dependencies. Use actual target hardware to qualify. Build-time downloads are not offline installation: after reviewed packages/image have been downloaded and installed, runtime can operate offline. Default `127.0.0.1:8080`; API rejects non-loopback bind. Configure private `ENERGYTWIN_DATA_DIR`, owned by current user, `chmod 700`. Static and database roots must be disjoint; no links or special files in the static tree. Keep static root immutable during service. Do not expose port through reverse proxy, tunnel or host forwarding. There is no remote authentication.

## Linux Docker Engine candidate

The single image bundles Python 3.13, SciPy/HiGHS, ReportLab, compiled Rust and built React. Docker Compose host networking is intentionally Linux-only; it keeps the server bound to the host loopback, without broadening the API bind. Requires existing lockfiles, reviewed image digests/dependency hashes, a free port 8080, Linux Docker Engine with host networking, and explicit non-root host identity.

```sh
export ETW_UID=$(id -u) ETW_GID=$(id -g)
# Do not run as root. Choose a private, absolute, local path.
export ETW_DATA_DIR="$PWD/.local-docker"
mkdir -m 700 "$ETW_DATA_DIR"
docker compose -f deploy/compose.yaml config
docker compose -f deploy/compose.yaml build
docker compose -f deploy/compose.yaml up -d
curl --fail http://127.0.0.1:8080/ready
docker compose -f deploy/compose.yaml logs
docker compose -f deploy/compose.yaml down
```

The Compose config is not a security sandbox: host network access is possible; no published ports, no external listener. Do not use shared host. Current tags are not digest-pinned; image review/scan is a gate. Linux container and native macOS need separate recovery, PDF/font and browser qualification. No guarantee of Docker Desktop host networking. Do not use `down -v` or delete data for update.

## Backup and rollback

See `RUNBOOK.md`. Stop the service before changing data directory or binary. Preserve a verified backup and old binary/image plus source/lockfile digest. Restore to a new directory, start previous compatible release against it, validate health and studies before switching. Never roll back a migrated database in place without compatibility checks.

After building a reviewed Linux image, generate source and runtime CycloneDX inventories with `scripts/generate_sbom.sh <local-image-id> <new-output-directory>` using a reviewed Syft installation. Inspect completeness and licence/advisory results; source lock inventories alone are not runtime SBOMs. Not executed here.

## P0.8.1 qualification bootstrap (not qualified)

For a repository containing this source, run Actions → **P0.8.1 propose dependency locks (review required)** → Run workflow on the intended branch. Download the `unreviewed-dependency-proposal-<commit>` artifact. Review and copy Cargo.lock to `services/api/`, package-lock.json to `apps/web/`, inspect the Python resolution JSON (platform-specific candidate hashes, not an approved hash lock), and review/apply the rustfmt patch only on its exact source revision. Do not replace existing reviewed locks without reviewing diffs. The workflow never writes to the repository. Review dependency versions, licenses, and advisories and create hash-locked Python environments per platform. Commit approved changes, then check the application qualification workflow and its `qualification-<commit>` logs. If a setup step fails before evidence is produced, inspect the Actions job log. A passing automated native gate alone does not close all production release conditions.

Local diagnostics: `ETW_QUALIFICATION_OUT="$PWD/.local/qualification-001" make p08` (create the private parent first, and choose a nonexistent output directory). Without this variable, the gate prints a new temporary evidence location. The runtime checker validates both runtime and report test dependency declarations. Keep the migration chain with `scripts/backup.py` in any package; container path is now `/app/scripts/backup.py`.

## P0.8.2 dependency proposal
The manual workflow now produces separate Rust/npm/Python proposals. It includes a target-specific `python-candidate.requirements.txt` if the official PyPI wheel report passes validation. Review provenance, the full resolved graph, hashes, licenses and vulnerabilities before approving; never install a candidate as an approved release lock. In a fresh target venv, install reviewed requirements with `python -m pip install --require-hashes --only-binary=:all: -r <approved-target-lock>`. CI uses a venv for diagnostic builds; it still needs reviewed hash-lock integration before release. Python test pins include `services/qualification/requirements-test.lock`. `pip check` detects incompatible installed packages, so avoid shared development Python environments.
