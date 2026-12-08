#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 scripts/check_foundation.py
python3 -m unittest discover -s tests/foundation -v
python3 -m unittest discover -s tests/integration -v
python3 -m unittest discover -s services/solver/tests -v
python3 scripts/sync_agent_guidance.py --check
node --test apps/web/tests/*.test.js
python3 -c 'import scipy,numpy; print("SciPy",scipy.__version__,"NumPy",numpy.__version__)'
python3 - <<'PY'
import yaml
p=yaml.safe_load(open('docs/API.openapi.yaml'))
assert '/api/v1/studies/{study_id}/scenarios' in p['paths']
print('P0.5 OpenAPI is parseable')
PY
command -v cargo >/dev/null || { echo 'NOT EXECUTED: Cargo missing; P0.5 release gate BLOCKED' >&2; exit 3; }
command -v npm >/dev/null || { echo 'NOT EXECUTED: npm missing; P0.5 release gate BLOCKED' >&2; exit 3; }
cargo fmt --manifest-path services/api/Cargo.toml --all -- --check
cargo clippy --manifest-path services/api/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path services/api/Cargo.toml --all-targets
npm run build --prefix apps/web
