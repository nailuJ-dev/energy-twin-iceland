# P0.6 consultant report workflow

## Local workflow

1. Configure a study, its heat sources and optional storage.
2. Generate synthetic data or import an authorized UTF-8 CSV; inspect data flags and units.
3. Complete a P0.5 scenario comparison with reference and variant explicitly configured. Strict solver results or infeasibility diagnostics are saved under the study.
4. Open **P0.6 Consultant report** in the Scenario comparison panel. Choose HTML preview, PDF download, full hourly CSV or provenance manifest. The existing P0.5 JSON export is also mandatory for a fully independent numerical replay.
5. Check that the study label, timestamp, sources, dataset type, assumptions and report status are correct before showing to a customer. If using user-imported data, independently check rights of redistribution.

All report routes operate on **saved run snapshots**, so printing does not re-run HiGHS. No account, public API or paid PDF conversion service is required. The backend needs Python 3.13 and ReportLab from `services/solver/requirements.lock` to produce the four formats. Run `python3 -m pip install -r services/solver/requirements.lock` in a dedicated virtual environment. To view a saved fixture with no Rust server, run:

```bash
python3 -I services/reports/render.py --format html < tests/fixtures/p06-feasible.json > report.html
python3 -I services/reports/render.py --format pdf < tests/fixtures/p06-feasible.json > report.pdf
python3 -I services/reports/render.py --format csv < tests/fixtures/p06-feasible.json > hourly.csv
python3 -I services/reports/render.py --format manifest < tests/fixtures/p06-feasible.json > manifest.json
```

These fixture IDs are fictional. Values come from deterministic synthetic inputs and the P0.5 optimizer, not from Icelandic customer records.

## Metrics and reporting cautions

- Heat power: MWth; heat energy: MWhth; variable operational cost: study currency, at a fixed cost per MWhth declared on each source.
- The cost difference is **variant minus reference**. A negative difference means only lower modeled variable operating cost under the stated scenario. It is **not** a guaranteed saving, NPV, payback period or ROI.
- An infeasible strict optimization results in a **diagnostic only**: no comparable cost delta is exported. The diagnostic relaxed run includes unserved heat that invalidates plant operating feasibility.
- Chart geometry is sampled for print; CSV contains all hours (up to 8784 per run) with both outcomes and diagnostic qualifiers.
- Synthetic weather/demand is illustrative. Public or client data needs independently verified licensing, calibration, provenance and scientific qualification.
- Frozen source configuration and engine hash come from the original run. The study title and timezone are the current local display metadata. Reproducible PDF bytes are not guaranteed across different OS font installations or ReportLab versions.

## Fonts and PDF

DejaVu Sans is used if present on supported Linux paths to display Icelandic characters correctly. The renderer does not ship any fonts. For other platforms confirm that the local PDF fonts cover project text. UTF-8 HTML remains the portable primary version. Visually inspect every exported PDF before customer distribution.

## Debugging

- Report endpoint 404: wrong study/run identifier or no saved run.
- 413: scenario snapshot exceeds 24 MiB.
- 429: report concurrency limit (two in-flight).
- 503: no ReportLab/Python renderer, failed integrity or invalid saved data; inspect local setup and original run without revealing client data in logs.
- 504: 30-second report deadline exceeded.
- HTML opens but cannot run scripts: correct; self-contained reports deliberately contain no JavaScript and are served with a restrictive Content Security Policy.

## P0.7 audit changes
PDF generation requires ReportLab 5.1.3. Older runtimes fail closed. HTML, CSV and manifest continue independently. Summary/hourly inconsistency and preloaded legacy add-storage comparisons are rejected; rerun the latter with initial SOC zero.
