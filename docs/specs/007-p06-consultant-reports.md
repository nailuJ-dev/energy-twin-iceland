# SPEC-007 — P0.6 Consultant reports and reproducible evidence

Status: **source implemented; Python report tests executed; Rust browser/HTTP release gates NOT EXECUTED**.

## User and job

An energy consultant must deliver an intelligible study report for one **saved P0.5 reference/variant run**. The report must be useful offline and not imply real-world geothermal calibration, automatic plant control or investment profitability. Installation is local/on-premise; no cloud account, internet or paid PDF service.

## Immutable evidence boundary

- Only a previously persisted `scenario_runs` record is eligible; never recalculate during report generation.
- The API queries by `(study_id, run_id)`; cross-study access and unknown run IDs return 404.
- Original `input_json` is checked against stored `input_sha256` before rendering.
- Source definitions, scenario parameters, simulation result, statuses and UTC hours are frozen in the run. The **study title/timezone/currency** are current local labels (there is no study-edit API in P0).
- Underlying datasets can be deleted while run snapshots and reports remain available. The original raw CSV itself is not silently included in a report.
- Report Python subprocess (`python -I`, no network) receives canonical JSON on stdin and returns only one selected format on stdout. It cannot mutate SQLite. Report source and payload hashes are included in an accompanying JSON manifest.
- A replay requires the saved P0.5 JSON input/result, the identified scientific-engine sources, pinned solver dependencies, and the versioned P0.6 renderer. The PDF can depend on installed fonts; output byte identity was tested on a fixed runtime, not claimed across operating systems.

## Routes, formats, contract

All are **GET**, under `/api/v1/studies/{study_id}/scenarios/{run_id}`:

| Path suffix | MIME | Content |
|---|---|---|
| `/report.html` | `text/html; charset=utf-8` | Standalone, script-free, print-friendly report; same-origin preview with CSP sandbox |
| `/report.pdf` | `application/pdf` | ReportLab offline PDF attachment, A4, 3 pages for the 2-source demonstrator |
| `/report.csv` | `text/csv; charset=utf-8` | Full hourly data, both outcomes, strict/diagnostic status per row |
| `/report-manifest.json` | `application/json` | Source digests, model and report version, dataset origin, report payload digest, limitations |

The existing `/export` returns the complete P0.5 input/result JSON (not replaced).

## Report information architecture

1. Title, study, run date, operating assumptions, scenario type and data provenance.
2. Mandatory status: strict optimal vs infeasible; explicit diagnostics label and **no financial delta if either is infeasible**.
3. Comparable energy-served, energy-unserved, peak, initial/terminal storage, variable costs with units and currency. State that CAPEX, fixed OPEX, financing and taxes are omitted; never infer ROI.
4. Timestamped reference (dashed) and variant (solid) trend plots; chart downsampling is labeled, CSV contains *every* hour and status.
5. Frozen source settings and numerical assumptions, engine/dataset/report hashes, scientific and industrial limits.

Display values are rounded for readability; all hourly values are exported separately with 12 significant digits. PDF is a report artifact, not a claim of external review or certification.

## Security and resource invariants

- Input payload maximum 24 MiB; output maximum 12 MiB; worker timeout 30s, up to 2 concurrent reports with 2s admission window. Failure returns 413/429/503/504, never a fabricated document.
- Only isolated `python -I` renderer process; no external network, shell, markup evaluation or JavaScript generation. ReportLab renders PDF, Python stdlib escapes every HTML dynamic field; HTML endpoint includes CSP `sandbox; default-src 'none'` plus a narrowly-scoped inline CSS exception. No secrets or raw client data in logs.
- Strict UTC timestamp monotonicity, finite numeric values, exact study-run linkage and strict comparability constraints are checked by the Python renderer.
- CSV data fields are numeric and UTC RFC3339 dates, not free text formulas. No client-provided title is embedded in CSV cells.
- PDF output must begin with `%PDF-`; HTML, CSV and manifest format signatures checked server-side before response.
- The local API remains loopback-only with Host/Origin policy from P0.1. Remote SaaS distribution remains explicitly excluded.

## Negative tests and acceptance

| Scenario | Expected |
|---|---|
| Infeasible strict variant | Clear infeasible warning, no comparable variable-cost delta |
| Source/site label contains HTML tags | HTML-escaped content, no script execution |
| Malformed UTC, nonfinite or mismatched source values | Fail closed, no report |
| Original data deleted after saved run | Report still reproducible from run snapshots |
| Wrong study or missing run | 404 |
| Report renderer missing/unavailable | 503 without substituting a static mock |
| PDF font missing / platform portability | Document limitation or fail closed; verify Icelandic names on target |
| Long (8760/8784 h) input | Preserve full CSV, bounded plot sampling and memory |
| Repeated report identical fixed environment | PDF and manifest byte-equivalent |
| User interface click | Opens/downloads actual same-origin API endpoints |

**Executed locally:** Python render tests, deterministic PDF, PDF text extraction and page raster inspection, Node link tests, inherited Python/SQLite/Node tests.

**Must run on target:** `make p06`, Rust/HTTP test module `tests_p06.rs`, actual localhost worker, Playwright `reports.spec.js`, keyboard/mobile and PDF on macOS & Linux, high-load measurements, dependency audit and lockfiles. A source candidate is not a release.
