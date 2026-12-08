#!/bin/sh
# Current release gate. Every missing prerequisite or failure is blocking.
set -eu
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 scripts/check_foundation.py
python3 -m unittest discover -s tests/foundation -v
python3 -m unittest discover -s tests/integration -v
python3 -m unittest discover -s services/solver/tests -v
node --test apps/web/tests/*.test.js
python3 -m unittest discover -s services/reports/tests -v
python3 - <<'PYLOCK'
from importlib.metadata import version
from pathlib import Path
import yaml
for line in Path('services/solver/requirements.lock').read_text().splitlines():
    if '==' in line and not line.startswith('#'):
        name, expected = line.split('==',1)
        assert version(name)==expected, f'Runtime mismatch: {name}'
contract=yaml.safe_load(Path('docs/API.openapi.yaml').read_text())
assert contract['info']['version']=='0.6.0'
PYLOCK
for cmd in cargo npm pip-audit; do
  command -v "$cmd" >/dev/null || { echo "BLOCKED: missing $cmd" >&2; exit 3; }
done
for f in services/api/Cargo.lock apps/web/package-lock.json; do
  test -f "$f" || { echo "BLOCKED: missing reviewed lockfile $f" >&2; exit 3; }
done
cargo audit --version >/dev/null
cargo fmt --manifest-path services/api/Cargo.toml --all -- --check
cargo clippy --locked --manifest-path services/api/Cargo.toml --all-targets -- -D warnings
cargo test --locked --manifest-path services/api/Cargo.toml --all-targets
cargo audit --file services/api/Cargo.lock
pip-audit -r services/solver/requirements.lock
npm ci --ignore-scripts --prefix apps/web
npm audit --prefix apps/web --audit-level=high
npm run build --prefix apps/web
cargo build --locked --release --manifest-path services/api/Cargo.toml
./scripts/smoke_application.sh
