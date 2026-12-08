#!/bin/sh
# Compatibility alias for the single current application gate.
set -eu
cd "$(dirname "$0")/.."
exec ./scripts/check_p08.sh
