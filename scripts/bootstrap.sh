#!/bin/sh
# Non-destructive, POSIX-compatible macOS/Linux tool availability report.
set -eu
printf '%s\n' 'EnergyTwin Iceland environment inspection — no packages installed.'
for tool in git python3 node npm cargo rustc docker; do
  if command -v "$tool" >/dev/null 2>&1; then
    printf 'FOUND %-12s %s\n' "$tool" "$(command -v "$tool")"
  else
    printf 'MISSING %-12s %s\n' "$tool" 'required only for matching future app checks'
  fi
done
if command -v git >/dev/null 2>&1; then
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    printf '%s\n' 'Git repository detected.'
  else
    printf '%s\n' 'Not a Git working tree (archive copy is supported).'
  fi
fi
printf '%s\n' 'Stage 2 verification: python3 scripts/check_foundation.py'
printf '%s\n' 'No installation, privilege escalation or data deletion was performed.'
