#!/bin/sh
# Current automated native gate. Preserve independent evidence even on failure.
set -eu
cd "$(dirname "$0")/.."
if [ -n "${ETW_QUALIFICATION_OUT:-}" ]; then
  out=$ETW_QUALIFICATION_OUT
else
  parent=$(mktemp -d)
  out=$parent/evidence
fi
printf 'Qualification evidence: %s\n' "$out"
exec python3 scripts/qualify.py --out "$out"
