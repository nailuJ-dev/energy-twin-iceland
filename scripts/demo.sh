#!/bin/sh
# Local development/demo launcher. No hidden dependency installations or fake services.
set -eu
cd "$(dirname "$0")/.."
command -v cargo >/dev/null || { echo 'Rust/cargo required. Install using official rustup instructions and retry.' >&2; exit 3; }
command -v npm >/dev/null || { echo 'Node/npm required.' >&2; exit 3; }
python3 -c 'import scipy, numpy; from importlib.metadata import version; assert version("reportlab")=="5.1.3"' || { echo 'SciPy, NumPy and approved ReportLab runtime required: python3 -m pip install -r services/solver/requirements.lock' >&2; exit 3; }
if [ ! -d apps/web/node_modules ]; then
  echo 'Install web dependencies first: cd apps/web && npm ci' >&2
  exit 3
fi
npm run build --prefix apps/web
ENERGYTWIN_HOST="127.0.0.1" ENERGYTWIN_STATIC_DIR="$(pwd)/apps/web/dist" ENERGYTWIN_DATA_DIR="${ENERGYTWIN_DATA_DIR:-$(pwd)/.local}" \
  cargo run --locked --manifest-path services/api/Cargo.toml
