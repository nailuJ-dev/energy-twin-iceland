# Practical agent-driven workflow

1. Read `AGENTS.md`, `HANDOFF.md`, current spec and relevant skill only.
2. Inspect available tools and repository `git status`; report what cannot be checked.
3. Produce or refine a numbered spec: user behaviour, invariants, interfaces,
   security, negative cases, observable acceptance and tests.
4. For critical science/safety ambiguities, stop and ask; otherwise log reversible
   assumptions in `docs/DECISIONS.md`.
5. Author independent tests first and run them to confirm legitimate failure when
   execution is available. Never invent red/green evidence.
6. Implement the smallest complete vertical slice and update only relevant docs.
7. Run quick focused checks, then `./scripts/check.sh` once application code exists.
8. Record outputs in `TEST_RESULTS.md`; no invented numbers, screenshots or CI links.
9. Update `STATUS.md` and `HANDOFF.md` concisely; keep next action unambiguous.

## Token economy and tool selection

Use a low-cost model or deterministic script for N0 clerical operations: search,
file inventory, simple formatting, tests, log filtering, hash, lint and repetition.
Reserve more capable models for product decisions, architecture, threat modelling and
nontrivial numerical debugging. Agents can change model only when the actual runtime
supports it; do not assume subagents/model routing is available in Codex Web.

Avoid copying full chat logs or documentation into prompts. Read the affected module,
focused spec and targeted examples first. Keep shared policy in `AGENTS.md` and
skills on demand. Do not silently install third-party tools or use Serena.

## Codex Web limitations

Inspect actual shell, network, Docker, browser and credentials; do not assume any
exists. Use GitHub Actions for external validation once repo access is available.
A generated archive is a valid fallback but is not a GitHub commit.
