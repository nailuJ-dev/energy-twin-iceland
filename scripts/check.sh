#!/bin/sh
# Canonical P0.8 application gate; missing tools, dependencies and locks fail closed.
set -eu
cd "$(dirname "$0")/.."
exec ./scripts/check_p08.sh
