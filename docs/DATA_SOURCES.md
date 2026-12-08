# Data provenance and rights policy

Stage 2 bundle contains **no third-party Icelandic datasets**. Only human-readable
proposed source URLs appear here. Before redistribution or ingestion, verify the
exact file-level licence, attribution, processing constraints and date of access.

## Candidate sources, not approved bundled datasets

- Icelandic Meteorological Office (Veðurstofa Íslands): weather/station histories.
  https://en.vedur.is/about-imo/the-imo/terms-of-use/ . Obtain exact dataset metadata,
  preserve source/attribution/date/transformations and verify applicable conditions.
- National Energy Authority (Orkustofnun): geothermal and energy statistics;
  https://orkustofnun.is/ . Public availability alone does **not** give redistribution
  permission. Inspect each table/file/licence separately.
- Other Icelandic energy sources: only after data-resolution, licence, completeness
  and source-geography checks. Never fabricate measured site profiles.

## Data manifest required for every import

`dataset_id`, `file_sha256`, `origin_uri_or_generated`, `licence_identifier_or_unknown`,
`attribution`, `retrieved_at`, `period_start_utc`, `period_end_utc`, `time_zone`,
`interval_seconds`, `variables`, `units`, `quality_flags`, `transformations`,
`version`, `synthetic_seed` (when relevant), `provenance_class`.

Classes: `MEASURED`, `PUBLIC_HISTORICAL`, `ESTIMATED`, `SYNTHETIC`, `SIMULATED`.
Raw values must be retained unchanged; cleaned series and transformations are derived
and versioned. Generator training inputs must not overlap independent evaluation
fixtures. No reliance on a live public API for demo or tests.

## Upload validation requirements

Fixed max size and rows; CSV not executed, all paths confined; encoding and delimiter
reported; timestamps monotonic after UTC conversion; duplicate/repeated DST instants
flagged; no silently interpolated holes; physically impossible fields rejected with
human-readable error; file remains private to its study.

## P0.2 actual capability (no third-party data bundled)

- Synthetic generator `synthetic-v1`: profiles derived only from seed, year and
  simplified harmonics; never calibrated to Icelandic assets or external weather.
- Uploaded CSV metadata is stored as `user_import_unverified`; unverified source
  claims remain source notes, not verified licences.
- Raw UTF-8 source content is stored immutably in SQLite with SHA-256 and
  normalized hourly sample rows. This is source provenance preservation, not an
  attestation of measurement authenticity.
- CSV strictly requires UTC-offset ISO-8601 timestamps. DST ambiguity is rejected
  if a source provides only local time. Skipped UTC hours remain missing; additional
  repeated instants fail ingestion.
- A single P0.2 record always includes all four numeric fields. Blank/estimated
  values cannot be silently filled: such files require a documented separate
  transformation before ingestion, with source+method traceability.
- `samples/gaps-and-outliers.csv` is a deliberately fictional test file.

See `docs/specs/003-p02-hourly-ingestion.md` for precise bounds.
