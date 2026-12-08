# SPEC-002 — P0.1 Study workspace, multi-source configuration and snapshot

Status: **implemented in source; compilation/E2E unverified in this environment**.

## Purpose

Consultant creates an identified thermal study; configures fixed equipment limits
and costs; stores, retrieves, and exports exactly the same configuration after restart.

## Inputs, validations, units

- Study: 1–120 character non-control name, uppercase ISO-style 3-letter currency,
  parsable IANA timezone. Currency choices constrained by UI, API validates syntax.
- Sources (up to 64 per study): name, kind (`geothermal`, `boiler`, `heat_pump`,
  `other`), min/max `MWth` and variable cost `currency/MWhth`. Physical bounds:
  0 <= min <= max, max > 0, all values finite, nonnegative and <= 1,000,000.
- Storage: optional positive `capacity_mwhth`, positive max charge/discharge `MWth`,
  charge and discharge efficiencies in (0,1], initial energy in [0,capacity].
- Every study and source has a UUID generated server-side. No user-chosen path.

## API operations

- `POST /api/v1/studies` creates study (201)
- `GET /api/v1/studies` lists known studies (200)
- `GET /api/v1/studies/{id}` reads configuration + sum of source nameplate maximums
- `POST /api/v1/studies/{id}/sources` adds source (201)
- `DELETE /api/v1/studies/{id}/sources/{source_id}` deletes a source in that study (204)
- `PUT /api/v1/studies/{id}/storage` upserts storage definition (200)
- `GET /api/v1/studies/{id}/export` downloads same configuration (200)
- `/health`, `/ready` return 200 when server routes are up; readiness does not claim solver ready.

## Security and failure states

Missing studies/sources -> 404; invalid values -> 422; invalid local host/origin -> 403.
Backend binds only a loopback IP. Request body limited to 64 KiB. SQL parameters
are bound; no remote import, shell invocation or unsafe file path from the user.
Single-machine/single-user workspace: access to the host means access to all local
studies. Do not expose over LAN until authentication and authorization are added.

## Scientific invariants and caveats

Installed capacity = sum of static `max_mwth` from source records. This is a
configuration metric, not dispatchable output, annual heat, validated production,
or savings. Costs are declared marginal thermal costs; no electricity conversion yet.
Storage does not have a simulated state trajectory. `simulation_status` is
`not_implemented`; `data_origin` is `user_configuration`.

## Acceptance evidence pending

- Rust HTTP+SQLite tests for create, add, storage, export, missing study, malformed
  values, origin/host filtering and database reopen.
- Node JS unit tests for numeric parsing.
- Playwright browser flow against actual running Rust API and real SQLite.
- Linux/macOS native launch, database backup and manual keyboard verification.

Do not mark spec CLOSED until builds and E2E pass on target environment.
