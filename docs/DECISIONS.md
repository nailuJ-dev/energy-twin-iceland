# Decision log

2026-11-17 — **Accepted by user**: Energy consultants (not operators) are the main
persona. Local/on-prem/offline distribution comes first, open-source Apache-2.0; multiple
configurable sources in P0; synthetic data plus individually qualified public datasets;
Codex Web + GitHub as development environment; zero mandatory hosting budget.

**Engineering proposal, subject to implementation validation:** SQLite local WAL;
React/Vite JS + Rust/Axum + Python SciPy/HiGHS; REST/OpenAPI; single-site heat bus;
separate managed compute process; localhost exposure only. No SaaS identity provider.

**Unknown / nonblocking:** actual target
hardware, source-specific heat costs, heat-source min load and ramping, exact simulator
units for electric heat pumps, installed Docker support, permitted public data series.

**Critical ambiguity rule:** for any physical, scientific or safety assumption that
changes the recommended decision, record two alternatives and obtain approval before
implementing it. Choose conservative reversible assumptions for routine UI details.

2026-11-17 — Stage 3: GitHub repository `nailuJ-dev/energy-twin-iceland` verified public and empty at inspection. P0.1 configuration-first vertical slice; scientific engine remains intentionally unimplemented. Use read-only localhost interface until network authentication exists.


## ADR-P04 (2026-11-18): controlled scientific optimization

Adopt SciPy/HiGHS as canonical cost-optimization backend in an isolated Python worker while retaining the P0.3 dispatch heuristic as a baseline. Require strict service first; never disguise relaxed shortage as a feasible optimal operating plan. With storage use mixed-integer exclusivity for short horizons, sparse audited LP for the full year, optional end SOC >= initial, and reject non-auditable solver outputs. Keep source costs fixed and source availability constant until a new validated equipment model is designed. Retain SQLite and synchronous local HTTP within documented limits; long jobs need a durable queue before remote/multiuser deployment. See SPEC-005.

## P0.8 reversible implementation decisions

- Linux worker address space 2 GiB; individual file cap 64 MiB; CPU deadline + 2 s. Keep one worker per instance. Measure target workloads before raising limits. No macOS RAM guarantee.
- Backup to a standalone SQLite database and manifest in a new private directory; restore never overwrites. No new schema or dependency.
- Linux host-network Compose preserves loopback without weakening server bind; native macOS retained. No separate worker image; monolith spawns Python.
- React is a root-only workspace, so ServeDir missing files should be 404 rather than a blanket HTML success. No P1 implementation.

## P0.8.1
Use a standard-library independent gate runner rather than suppressing failures or requiring all tools to be present before any test. Connected CI prepares lock candidates without committing; exact approval stays with the maintainer. Recovery shape validation derives from existing trusted SQL migrations, and logical digests avoid false success from equal row counts. No new dependency or scientific model change.
