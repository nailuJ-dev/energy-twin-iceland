# Proposed 8-minute consultant demo — **not available yet**

- Minute 0–1: open local app, create fictitious client study and select synthetic year.
- Minute 1–2: inspect 8,760 hourly samples, flags, units, time zone and provenance.
- Minute 2–3: define geothermal, boiler, heat pump (with COP/electric units), storage.
- Minute 3–4: run no-storage deterministic heuristic and show energy/cost baseline.
- Minute 4–5: run storage variant and compare operating cost, bounds, SOC and unmet load.
- Minute 5–6: disable an essential heat source; strict mode must say INFEASIBLE.
- Minute 6–7: open assumptions/limitations and export reproducible study/report.
- Minute 7–8: restart app and verify persisted study (offline); demonstrate demo-only
  reset without deleting non-demo client data.

Expected **types** of outputs are documented; no savings, solving times or numerical
conclusions are asserted until the model and tests exist.

## P0.5 five-to-ten minute scenario demonstration (future verified demo)
1. Configure a new study with two explicit thermal sources and different ISK/MWhth variable costs; generate the labelled synthetic 2025 hourly year with a fixed seed. Disclose the source is synthetic, not monitored plant data.
2. Choose 168 hours, select demand change (1.1) and run reference/variant; show strict statuses, operating cost delta, peak and assumptions. Emphasize this is a DIFFERENT-load cost comparison, not efficiency saving.
3. Select partial outage on the lowest-cost source (0.4 available fraction during 12 UTC hours) and run again; inspect the dotted/solid source-independent demand graph and accessible hourly table, then select generation metric to see dispatch effects.
4. Select added thermal storage relative to no-storage baseline (e.g., capacity 20 MWhth, charge/discharge 4 MWth, efficiency 0.95, initial 0). Emphasize initial energy/terminal policy and absent CAPEX/ROI calculations.
5. Show a deliberately infeasible scenario by reducing the only available source to zero during an interval: the result has no comparable strict cost delta, and the diagnostic is labelled non-operational.
6. Export JSON and inspect parameter snapshot, UTC hours, SHA-256 input/engine and P0.4 solver status. Reload page to verify saved run. Use a disposable demonstration dataset and follow the existing demo-only reset procedure; never delete an actual client dataset.

The detailed journey above is NOT YET BROWSER-VERIFIED; do not invent screenshots or real energy-site measurements.

## P0.6 demo addendum (not yet browser-verified)

After creating and saving a P0.5 scenario, open the P0.6 consultant export section: preview standalone HTML, download PDF, download the full hourly CSV and provenance manifest, then compare strict cost statuses to the original JSON. Show a separate synthetic infeasible case where the PDF states INFEASIBLE and cost difference is Not comparable. Use only fictitious datasets. Inspect three-page PDF readability and report hashes; all live-server/browser steps remain to be executed.
