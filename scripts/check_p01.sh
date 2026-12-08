#!/bin/sh
# Focused, strict P0.1 gates. Full-P0 check.sh still fails until all required modules exist.
set -eu
cd "$(dirname "$0")/.."
python3 scripts/check_foundation.py
python3 -m unittest discover -s tests/foundation -v
python3 scripts/sync_agent_guidance.py --check
command -v cargo >/dev/null || { echo 'NOT EXECUTED: cargo unavailable' >&2; exit 3; }
command -v npm >/dev/null || { echo 'NOT EXECUTED: npm unavailable' >&2; exit 3; }
cargo fmt --manifest-path services/api/Cargo.toml --all -- --check
cargo clippy --manifest-path services/api/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path services/api/Cargo.toml --all-targets
npm run test:unit --prefix apps/web
npm run build --prefix apps/web
