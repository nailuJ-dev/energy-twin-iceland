#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 scripts/check_foundation.py
python3 -m unittest discover -s tests/foundation -v
python3 -m unittest discover -s tests/integration -v
python3 -m unittest discover -s services/solver/tests -v
python3 -m unittest discover -s services/reports/tests -v
python3 scripts/sync_agent_guidance.py --check
node --test apps/web/tests/*.test.js
python3 - <<'PY'
import yaml
p=yaml.safe_load(open('docs/API.openapi.yaml'))
for suffix in ('report.html','report.pdf','report.csv','report-manifest.json'):
    key='/api/v1/studies/{study_id}/scenarios/{run_id}/'+suffix
    assert key in p['paths'] and 'get' in p['paths'][key],key
assert p['info']['version']=='0.6.0'
print('PASS P0.6 OpenAPI spec: four report GET endpoints.')
PY
command -v cargo >/dev/null || { echo 'NOT EXECUTED: Cargo missing; P0.6 release gate BLOCKED' >&2; exit 3; }
command -v npm >/dev/null || { echo 'NOT EXECUTED: npm missing; P0.6 release gate BLOCKED' >&2; exit 3; }
cargo fmt --manifest-path services/api/Cargo.toml --all -- --check
cargo clippy --manifest-path services/api/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path services/api/Cargo.toml --all-targets
npm run build --prefix apps/web
# Run actual localhost Rust+Python worker and Playwright separately on a supported machine.
# Without a running server, do not claim the E2E test passed.
