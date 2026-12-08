---
name: spec-writer
description: Write an evidence-driven numbered feature specification for EnergyTwin Iceland, with measurable acceptance and negative tests
---

# Specification writer

Use when the user requests a new P0 feature or a behaviour change. Do not implement
before a spec can be tested. Read `AGENTS.md`, `docs/DECISIONS.md`, the nearest ADR,
`docs/NUMERICAL_VALIDATION.md` (if scientific), and affected existing contracts only.

## Procedure

1. Define problem, consultant workflow and explicit non-goals. Classify the input as
   measured, synthetic, estimated or simulated.
2. Define actors, study ownership and exact input/output schemas with units, currency,
   time zone, time step, nullability and provenance.
3. Enumerate invariants and physical conservation / data ownership rules.
4. Describe trust boundaries, resource budget, error statuses and recoverable failures.
5. State acceptance criteria as observable behaviour, including failure and impossible
   cases, per-layer test IDs and machine-independent fixture expectations.
6. List required documentation and benchmark comparisons, including baselines.
7. Split implementation into shortest vertical slice and staged tasks in `BACKLOG.md`.
8. Log reversible assumptions; ask on safety/science-critical ambiguity.

## Output

Write `docs/specs/NNN-slug.md` with status DRAFT, numbered criteria and matching
coverage matrix entries. Do not claim tests or implementation exist.
