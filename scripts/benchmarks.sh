#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ ! -f 'services/solver/pyproject.toml' ] || [ ! -f 'scripts/benchmark_application.py' ]; then
  printf '%s\n' 'NOT EXECUTED: no scientific solver or benchmark harness exists (Stage 3).' >&2
  exit 3
fi
exec python3 scripts/benchmark_application.py "$@"
