---
name: spec-closer
description: Verify a feature specification is truly complete using traceable tests and release evidence
---

# Specification closer

Use after implementation of a numbered specification, before marking it DONE.

## Procedure

1. Re-read the current spec; enumerate every invariant, contract, negative case and
   P0 user journey. Record observable evidence for each criterion, not narratives.
2. Compare actual changed files with planned boundaries, identify new dependencies,
   flags, cross-client paths and documentation drift.
3. Run targeted tests then the complete `scripts/check.sh` **when runtime exists**.
   Confirm the gate fails on a deliberately invalid test only in a safe test branch;
   never modify protected main merely to prove CI failure.
4. Link test reports with commit SHA, commands, environment, failures and skips.
   Missing CI environment => NOT EXECUTED, not PASS.
5. Verify numerical outputs independently when relevant; record versioned benchmark
   artifacts, no invented improvements.
6. Check security, licence of data/deps, logs, migrations, rollback, help text,
   desktop/mobile keyboard operation and public documentation.
7. Mark COMPLETE only when every P0 requirement passes and evidence is saved.
   Otherwise keep OPEN with precise blockers and regression risk.
8. Update `STATUS.md`, `HANDOFF.md`, `BACKLOG.md` without claiming a release.

## Output

Spec closure matrix: criterion -> code -> test ID -> output -> status -> caveat.
