#!/usr/bin/env python3
"""P0.6 deterministic offline scenario report renderer.

Single structured report view, four outputs: standalone HTML, PDF, full hourly CSV,
and provenance JSON. Reads a persisted P0.5 snapshot bundle from stdin; no network,
client data lookup, optimizer call or speculative financial metrics.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError

VERSION = "p0.6.0"
MAX_INPUT_BYTES = 24 * 1024 * 1024
MAX_HOURS = 8784
APPROVED_REPORTLAB = "5.1.3"

class ReportError(ValueError):
    pass


def require_reportlab():
    """Fail closed on PDF generation until the security-updated runtime is installed."""
    try:
        installed = version("reportlab")
    except PackageNotFoundError as exc:
        raise ReportError("ReportLab is not installed") from exc
    if installed != APPROVED_REPORTLAB:
        raise ReportError(f"PDF disabled: ReportLab {APPROVED_REPORTLAB} required (installed {installed})")


def finite(value, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ReportError(f"{field}: finite number required")
    return float(value)


def safe_str(value, field, limit=150):
    if not isinstance(value, str) or len(value) > limit or "\x00" in value:
        raise ReportError(f"{field}: invalid text")
    return value


def number(value, unit="", digits=2):
    if value is None:
        return "Not comparable"
    v = finite(value, "displayed metric")
    return f"{v:,.{digits}f}" + (f" {unit}" if unit else "")


def h(value):
    return html.escape(str(value), quote=True)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _hours(case):
    if case.get("status") == "optimal":
        return case.get("hours", []), "Strict optimal dispatch"
    if case.get("status") == "infeasible":
        return (case.get("diagnostic") or {}).get("hours", []), "RELAXED DIAGNOSTIC - NOT A FEASIBLE PLAN"
    raise ReportError("Unknown solver status")


def report_view(bundle):
    if not isinstance(bundle, dict) or bundle.get("schema_version") != VERSION:
        raise ReportError("P0.6 report bundle schema_version required")
    study, run = bundle.get("study"), bundle.get("run")
    if not isinstance(study, dict) or not isinstance(run, dict):
        raise ReportError("Missing study or run snapshot")
    for field in ("id", "name", "timezone", "currency"):
        safe_str(study.get(field), "study." + field, 150)
    if len(study["name"]) < 1 or len(study["currency"]) != 3:
        raise ReportError("Invalid study name or currency")
    for field in ("id", "study_id", "created_at", "dataset_id", "dataset_sha256", "input_sha256", "engine_sha256", "model_version", "scenario_kind", "status"):
        safe_str(run.get(field), "run." + field)
    if run["study_id"] != study["id"] or run["model_version"] != "p0.5.0":
        raise ReportError("Run/study mismatch or unexpected model version")
    for field in ("input_sha256", "engine_sha256", "dataset_sha256"):
        if len(run[field]) != 64 or any(c not in "0123456789abcdef" for c in run[field]):
            raise ReportError("Invalid run provenance digest")
    inp, result = run.get("input"), run.get("result")
    if not isinstance(inp, dict) or not isinstance(result, dict) or result.get("model_version") != "p0.5.0":
        raise ReportError("Expected saved P0.5 input and result snapshots")
    for key, expected in (("study_id", study["id"]), ("dataset_id", run["dataset_id"]),
                          ("dataset_sha256", run["dataset_sha256"]), ("currency", study["currency"]),
                          ("model_version", "p0.5.0")):
        if inp.get(key) != expected:
            raise ReportError(f"Snapshot provenance mismatch: {key}")
    if result.get("scenario_kind") != run["scenario_kind"]:
        raise ReportError("Scenario kind mismatch")
    summary = result.get("summary")
    if not isinstance(summary, dict) or not isinstance(summary.get("reference"), dict) or not isinstance(summary.get("variant"), dict):
        raise ReportError("Missing paired comparison metrics")
    if result.get("status") != run["status"]:
        raise ReportError("Persisted status and snapshot status differ")
    comparable = summary.get("strictly_comparable_operating_cost")
    if type(comparable) is not bool:
        raise ReportError("Invalid strict comparison flag")
    ref_case, var_case = result.get("reference"), result.get("variant")
    if not isinstance(ref_case, dict) or not isinstance(var_case, dict):
        raise ReportError("Expected reference and variant solver results")
    ref_hours, ref_label = _hours(ref_case)
    var_hours, var_label = _hours(var_case)
    if not isinstance(ref_hours, list) or not isinstance(var_hours, list) or not 1 <= len(ref_hours) == len(var_hours) <= MAX_HOURS:
        raise ReportError("Missing, unequal or oversized hourly outputs")
    if len(ref_hours) != run.get("sample_count"):
        raise ReportError("Hour count differs from saved run")
    if comparable != (ref_case["status"] == "optimal" and var_case["status"] == "optimal"):
        raise ReportError("Invalid strict-comparability claim")
    if comparable:
        delta = finite(summary.get("variable_cost_delta"), "strict variable cost delta")
        for k in ("reference", "variant"):
            finite(summary[k].get("variable_cost"), k + ".variable_cost")
        expected = summary["variant"]["variable_cost"] - summary["reference"]["variable_cost"]
        if abs(delta - expected) > max(1e-5, abs(delta) * 1e-8):
            raise ReportError("Cost delta disagrees with reference and variant totals")
    elif summary.get("variable_cost_delta") is not None or summary["reference"].get("variable_cost") is not None and ref_case["status"] == "infeasible" or summary["variant"].get("variable_cost") is not None and var_case["status"] == "infeasible":
        raise ReportError("An infeasible run must not claim comparable costs")
    previous_time = None
    for idx, (a, b) in enumerate(zip(ref_hours, var_hours)):
        if not isinstance(a, dict) or not isinstance(b, dict):
            raise ReportError("Invalid hour row")
        if a.get("timestamp_utc") != b.get("timestamp_utc"):
            raise ReportError("Reference/variant timestamps differ")
        timestamp = safe_str(a.get("timestamp_utc"), f"hour {idx} timestamp", 40)
        try:
            if not timestamp.endswith("Z") or len(timestamp) != 20:
                raise ValueError("UTC seconds and Z suffix required")
            clock = datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError as exc:
            raise ReportError("Invalid recorded UTC timestamp") from exc
        if previous_time is not None and clock - previous_time != timedelta(hours=1):
            raise ReportError("Hourly report rows must be consecutive UTC hours")
        previous_time = clock
        for k in ("demand_mwth", "generation_mwth", "served_mwth", "unserved_mwth", "soc_end_mwhth", "variable_cost"):
            finite(a.get(k), f"ref.hour.{idx}.{k}")
            finite(b.get(k), f"variant.hour.{idx}.{k}")
        # A self-consistent summary is insufficient: each recorded heat service
        # row must also satisfy the service identity and physical signs.
        for row in (a, b):
            for k in ("demand_mwth", "generation_mwth", "served_mwth", "unserved_mwth", "soc_end_mwhth", "variable_cost"):
                if row[k] < -2e-6:
                    raise ReportError(f"Negative recorded quantity: {k}")
            demand, served, unmet = (row[k] for k in ("demand_mwth", "served_mwth", "unserved_mwth"))
            tol = 2e-6 + 1e-8 * max(1., abs(demand), abs(served), abs(unmet))
            if abs(served + unmet - demand) > tol or unmet > demand + tol or served > demand + tol:
                raise ReportError("Recorded heat service violates demand identity")
    # Do not let a modified summary silently disagree with the hourly evidence.
    def agrees(a, b, field):
        x, y = finite(a, field), finite(b, field)
        if abs(x-y) > max(1e-5, 1e-8 * max(abs(x),abs(y))):
            raise ReportError(f"{field}: summary disagrees with hourly evidence")
    for key, case, rows in (("reference", ref_case, ref_hours), ("variant", var_case, var_hours)):
        summary_row = summary[key]
        strict = case["status"] == "optimal"
        if summary_row.get("status") != case["status"] or summary_row.get("strictly_feasible") is not strict:
            raise ReportError("Summary status disagrees with saved solver status")
        for total, hourly in (("demand_mwhth","demand_mwth"),("served_mwhth","served_mwth"),("unserved_mwhth","unserved_mwth")):
            agrees(summary_row.get(total), math.fsum(finite(r[hourly],hourly) for r in rows),key+"."+total)
        agrees(summary_row.get("peak_demand_mwth"),max(r["demand_mwth"] for r in rows),key+".peak")
        agrees(summary_row.get("end_soc_mwhth"),rows[-1]["soc_end_mwhth"],key+".end_soc")
        cost_field = "variable_cost" if strict else "diagnostic_cost_not_feasible"
        agrees(summary_row.get(cost_field),math.fsum(r["variable_cost"] for r in rows),key+"."+cost_field)
        if strict and any(r["unserved_mwth"] > 2e-6 for r in rows):
            raise ReportError("Strict result contains unserved heat")
    # Historical P0.5 comparisons with preloaded new storage must be rerun.
    variant_input = inp.get("variant") or {}
    if variant_input.get("kind") == "add_storage" and (variant_input.get("storage") or {}).get("initial_soc_mwhth") != 0:
        raise ReportError("Legacy comparison includes unpriced initial storage energy; rerun with empty storage")
    sources = inp.get("sources")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 64:
        raise ReportError("Invalid frozen source configuration")
    for source in sources:
        if not isinstance(source, dict):
            raise ReportError("Invalid source")
        safe_str(source.get("name", source.get("id", "")), "source.name", 120)
        for k in ("min_mwth", "max_mwth", "variable_cost_per_mwhth"):
            finite(source.get(k), "source." + k)
    notes = result.get("notes", [])
    if not isinstance(notes, list) or len(notes) > 20:
        raise ReportError("Invalid notes")
    for note in notes:
        safe_str(note, "note", 1500)
    payload_digest = hashlib.sha256(canonical(bundle)).hexdigest()
    renderer_digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    provenance = result.get("provenance") or {}
    kind = safe_str(provenance.get("dataset_kind", inp.get("dataset_kind", "unknown")), "dataset_kind")
    return {"study": study, "run": run, "input": inp, "result": result, "summary": summary,
            "comparable": comparable, "reference_hours": ref_hours, "variant_hours": var_hours,
            "reference_label": ref_label, "variant_label": var_label, "sources": sources,
            "notes": notes, "dataset_kind": kind, "bundle_sha256": payload_digest,
            "renderer_sha256": renderer_digest}


def manifest(view):
    run, study = view["run"], view["study"]
    return {"schema_version": VERSION, "report_format": "scenario_comparison", "report_source": "immutable_saved_p05_run",
            "study_id": study["id"], "scenario_run_id": run["id"],
            "run_created_at_utc": run["created_at"], "study_label_source": "current_study_record",
            "scientific_model_version": run["model_version"],
            "scenario_kind": run["scenario_kind"], "strictly_comparable_operating_cost": view["comparable"],
            "dataset_kind": view["dataset_kind"], "dataset_id": run["dataset_id"],
            "dataset_sha256": run["dataset_sha256"], "input_sha256": run["input_sha256"],
            "engine_sha256": run["engine_sha256"], "report_bundle_sha256": view["bundle_sha256"],
            "renderer_sha256": view["renderer_sha256"], "hours": len(view["reference_hours"]),
            "currency": study["currency"], "time_zone": study["timezone"],
            "limitations": ["Model is not calibrated to an actual installation.",
              "Operating costs exclude CAPEX, maintenance, fixed costs, financing and taxes.",
              "No plant control recommendation or forecast validity is claimed.",
              "Source labels are a current study display label; source parameters are frozen run input.",
              "Export original run JSON separately to inspect full source hours and solver diagnostics."]}


METRICS = (("Demand", "demand_mwhth", "MWhth"), ("Heat served", "served_mwhth", "MWhth"),
           ("Unserved heat", "unserved_mwhth", "MWhth"), ("Peak demand", "peak_demand_mwth", "MWth"),
           ("End stored heat", "end_soc_mwhth", "MWhth"),
           ("Maximum balance residual", "max_abs_balance_residual_mwhth", "MWhth"))


def _rows(view):
    summary = view["summary"]
    for label, key, unit in METRICS:
        yield label, number(summary["reference"].get(key), unit), number(summary["variant"].get(key), unit)
    cur = view["study"]["currency"]
    yield "Strict variable operating cost", number(summary["reference"].get("variable_cost"), cur), number(summary["variant"].get("variable_cost"), cur)


def _points(view, key="demand_mwth", limit=180):
    a, b = view["reference_hours"], view["variant_hours"]
    size = len(a)
    indexes = sorted({round(i * (size - 1) / (min(size, limit) - 1)) for i in range(min(size, limit))}) if size > 1 else [0]
    return [(a[i]["timestamp_utc"], float(a[i][key]), float(b[i][key])) for i in indexes]


def _svg(view, key, caption):
    data = _points(view, key, 180)
    top = max(1., *(max(a, b) for _, a, b in data))
    w, hi = 760, 220
    plot_w, plot_h = 696., 165.
    def coords(which):
        return " ".join(f"{36 + i * plot_w / max(1, len(data) - 1):.2f},{190 - (pair[which] / top) * plot_h:.2f}" for i, pair in enumerate(data))
    return (f'<figure><figcaption>{h(caption)} · sampled {len(data)} of {len(view["reference_hours"])} hours for display</figcaption>'
            f'<svg role="img" aria-label="{h(caption)}: grey dashed reference; blue solid variant. Detailed values in CSV." viewBox="0 0 {w} {hi}" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="36" y="25" width="696" height="165" fill="#f3f6fa"/>'
            f'<polyline fill="none" stroke="#64748b" stroke-width="2" stroke-dasharray="6 5" points="{coords(1)}"/>'
            f'<polyline fill="none" stroke="#2563eb" stroke-width="2" points="{coords(2)}"/>'
            f'<text x="36" y="212" font-size="11">{h(data[0][0])} UTC</text>'
            f'<text x="732" y="212" text-anchor="end" font-size="11">{h(data[-1][0])} UTC</text>'
            '</svg></figure>')


def html_report(view):
    study, run, summary = view["study"], view["run"], view["summary"]
    strict = view["comparable"]
    status = "Strictly feasible comparison" if strict else "INFEASIBLE - diagnostic only; no comparable savings"
    table = "".join(f"<tr><th scope=\"row\">{h(label)}</th><td>{h(reference)}</td><td>{h(variant)}</td></tr>" for label, reference, variant in _rows(view))
    source_rows = "".join(f'<tr><th scope="row">{h(s.get("name",s.get("id","")))}</th><td>{h(s.get("kind","unspecified"))}</td><td>{number(s["min_mwth"], "MWth")}</td><td>{number(s["max_mwth"], "MWth")}</td><td>{number(s["variable_cost_per_mwhth"],study["currency"] + "/MWhth")}</td></tr>' for s in view["sources"])
    notes = "".join(f'<li>{h(note)}</li>' for note in view["notes"])
    man = manifest(view)
    hashes = "".join(f'<tr><th scope="row">{h(k.replace("_", " " ).replace("sha256", "SHA-256").title().replace("Sha-256","SHA-256"))}</th><td class="mono">{h(v)}</td></tr>' for k,v in man.items() if k.endswith("sha256"))
    kind = view["dataset_kind"]
    source_warning = "Dataset is SYNTHETIC, not calibrated site data." if kind == "synthetic" else "Dataset is user-provided/unverified; confirm rights, accuracy and provenance before a client report."
    warning = "Both strict solves are feasible. Cost delta is not a return on investment." if strict else "At least one strict solve is infeasible. No comparable cost delta or savings are reported. Hours shown for infeasible cases are relaxed diagnostics, NOT operating plans."
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>EnergyTwin study report - {h(study["name"])}</title>
<style>
@page {{size:A4;margin:18mm 17mm}}*{{box-sizing:border-box}}body{{margin:0;font:15px/1.55 system-ui,-apple-system,Segoe UI,Arial,sans-serif;color:#182538;background:#fff}}
main{{max-width:1000px;margin:auto;padding:35px 30px}}.eyebrow{{font-size:12px;font-weight:700;letter-spacing:.13em;color:#446b9a;text-transform:uppercase}}h1{{font-size:32px;line-height:1.2;margin:12px 0}}h2{{font-size:20px;margin-top:32px;border-bottom:1px solid #dbe3ef;padding-bottom:8px}}.lead{{font-size:18px;color:#465569}}.meta{{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0}}.meta span{{background:#eff4f9;padding:7px 11px;border-radius:5px;font-size:13px}}.alert{{padding:13px 16px;border-left:5px solid #c37515;background:#fff7eb;margin:18px 0}}.alert.bad{{border-left-color:#b72d40;background:#fff0f2}}.small{{color:#64748b;font-size:12px}}table{{border-collapse:collapse;width:100%;font-size:13px;margin:14px 0}}th,td{{padding:9px 11px;border-bottom:1px solid #e5eaf1;text-align:left;vertical-align:top}}th{{color:#314a6b}}thead th{{background:#f0f4f9}}td.mono,.mono{{font-family:ui-monospace,SFMono-Regular,monospace;overflow-wrap:anywhere;font-size:11px}}figure{{margin:24px 0;break-inside:avoid}}figcaption{{font-size:13px;font-weight:600;margin-bottom:5px}}svg{{width:100%;height:auto}}.legend{{color:#64748b;font-size:12px}}footer{{border-top:1px solid #dae1eb;margin-top:35px;padding-top:14px;color:#64748b;font-size:12px}}section{{break-inside:auto}}.avoid{{break-inside:avoid}}@media print{{main{{padding:0}}a{{color:inherit;text-decoration:none}}h2,figure,thead{{break-after:avoid}}}}
</style></head><body><main>
<div class="eyebrow">EnergyTwin Iceland · Consultant's technical study</div>
<h1>{h(study["name"])}</h1><p class="lead">Thermal dispatch and scenario comparison · {h(run["scenario_kind"].replace("_"," "))}</p>
<div class="meta"><span>Run {h(run["id"])}</span><span>Recorded {h(run["created_at"])} UTC</span><span>{len(view["reference_hours"])} hourly observations</span><span>{h(study["currency"])} · {h(study["timezone"])}</span></div>
<div class="alert {' ' if strict else 'bad'}"><strong>{h(status)}.</strong> {h(warning)}<br/>{h(source_warning)}</div>
<section><h2>Executive comparison</h2><p>Reference: <strong>{h(view["reference_label"])}</strong> · Variant: <strong>{h(view["variant_label"])}</strong>.</p>
<table><caption>Hourly thermal model totals, with explicit heat and currency units.</caption><thead><tr><th scope="col">Metric</th><th scope="col">Reference</th><th scope="col">Variant</th></tr></thead><tbody>{table}</tbody></table>
<p><strong>Variable operating cost delta (variant − reference): {h(number(summary["variable_cost_delta"], study["currency"]))}</strong>.</p>
<p class="small">This difference compares modified physical scenarios. It does not include investment costs, taxes, fixed maintenance, financing or avoided emissions; it is not an investment ROI.</p></section>
<section><h2>Hourly profiles</h2><p class="legend">Grey dashed: reference · Blue solid: variant. Infeasible scenarios show diagnostic trajectories only; charts are downsampled for display and full hourly data are in CSV.</p>
{_svg(view,"demand_mwth","Hourly demand (MWth)")}{_svg(view,"soc_end_mwhth","Thermal energy stored at end of hour (MWhth)")}</section>
<section><h2>Installed sources captured at simulation time</h2><table><thead><tr><th>Source</th><th>Technology</th><th>Min</th><th>Max</th><th>Variable cost</th></tr></thead><tbody>{source_rows}</tbody></table>
<p class="small">Source configuration is frozen in the saved run input. Study name and timezone are the current local display labels.</p></section>
<section><h2>Scenario and numerical assumptions</h2><p>Requested variant: <code>{h(json.dumps(view['input'].get('variant',{}),sort_keys=True,ensure_ascii=False))}</code>.</p>
<ul>{notes}</ul><p>Single-bus hourly thermal model. Heat and electricity must not be confused. Costs represent static marginal prices per thermal MWh. No district-network hydraulic model, geological reservoir model, SCADA control or weather forecast is implied.</p></section>
<section><h2>Provenance and reproducibility</h2><table><tbody>{hashes}</tbody></table>
<p class="small">Dataset kind: {h(kind)} · scientific model: {h(run["model_version"])} · renderer: {VERSION}. Run is reproduced using its frozen input JSON and compatible pinned solver/renderer versions. The source input and result can be separately exported as P0.5 JSON.</p></section>
<footer>EnergyTwin Iceland · Open source Apache-2.0 · {VERSION} · Generated offline from a persisted P0.5 run · For analysis, not plant control. No claim of calibration or certification.</footer>
</main></body></html>'''.encode("utf-8")


def hourly_csv(view):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    fields = ("demand_mwth","generation_mwth","served_mwth","unserved_mwth","soc_end_mwhth","variable_cost")
    writer.writerow(("timestamp_utc","reference_status","variant_status") + tuple(f"reference_{k}" for k in fields) + tuple(f"variant_{k}" for k in fields))
    for a, b in zip(view["reference_hours"],view["variant_hours"]):
        writer.writerow((a["timestamp_utc"],view["reference_label"],view["variant_label"]) + tuple(format(a[k],".12g") for k in fields) + tuple(format(b[k],".12g") for k in fields))
    return out.getvalue().encode("utf-8")


def pdf_report(view):
    require_reportlab()
    """Portable PDF using ReportLab, without browser/WebKit/network services."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable, KeepTogether
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    font = "Helvetica"
    bold_font = "Helvetica-Bold"
    # Never vendor fonts; use optional system font for Icelandic characters where present.
    candidates = ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                  "/usr/local/share/fonts/DejaVuSans.ttf")
    for candidate in candidates:
        if Path(candidate).is_file():
            if "ETWDejaVu" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("ETWDejaVu", candidate))
                bold = Path(candidate).with_name("DejaVuSans-Bold.ttf")
                if bold.exists():
                    pdfmetrics.registerFont(TTFont("ETWDejaVu-Bold", str(bold)))
            font, bold_font = "ETWDejaVu", "ETWDejaVu-Bold" if "ETWDejaVu-Bold" in pdfmetrics.getRegisteredFontNames() else "ETWDejaVu"
            break

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ETWTitle",parent=styles["Title"],fontName=bold_font,fontSize=21,leading=28,textColor=colors.HexColor("#172b48"),spaceAfter=9))
    styles.add(ParagraphStyle(name="ETWH",parent=styles["Heading2"],fontName=bold_font,fontSize=12,leading=17,textColor=colors.HexColor("#1f476d"),spaceBefore=15,spaceAfter=8))
    styles.add(ParagraphStyle(name="ETWText",parent=styles["Normal"],fontName=font,fontSize=9,leading=14,spaceAfter=8))
    styles.add(ParagraphStyle(name="ETWSmall",parent=styles["Normal"],fontName=font,fontSize=7,leading=11,textColor=colors.HexColor("#60748d"),spaceAfter=8,wordWrap="CJK"))
    styles.add(ParagraphStyle(name="ETWCell",parent=styles["Normal"],fontName=font,fontSize=8,leading=11,wordWrap="CJK"))
    def p(txt, style="ETWText"):
        return Paragraph(h(txt), styles[style])
    def table(rows, widths, header=True):
        item=Table([[p(cell,"ETWCell") for cell in row] for row in rows],colWidths=widths,repeatRows=1 if header else 0,hAlign="LEFT")
        item.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#eef3f9")),
                                  ("LINEBELOW",(0,0),(-1,-1),.3,colors.HexColor("#dae4ee")),
                                  ("VALIGN",(0,0),(-1,-1),"TOP"),
                                  ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
                                  ("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
        return item

    class ProfileChart(Flowable):
        def __init__(self,key,title):
            super().__init__();self.key=key;self.title=title;self.width=470;self.height=150
        def draw(self):
            data=_points(view,self.key,150)
            top=max(1.,*(max(a,b) for _,a,b in data))
            c=self.canv
            c.setFont(font,8);c.setFillColor(colors.HexColor("#263f5e"));c.drawString(6,136,self.title)
            c.setFillColor(colors.HexColor("#f4f6fa"));c.rect(6,12,455,114,stroke=0,fill=1)
            for column,color,dash in ((1,colors.HexColor("#77879d"),[4,3]),(2,colors.HexColor("#2563eb"),[])):
                c.setStrokeColor(color);c.setLineWidth(1.6);c.setDash(dash)
                path=c.beginPath()
                for i,(_,a,b) in enumerate(data):
                    x=8+449*i/max(1,len(data)-1);y=14+110*[None,a,b][column]/top
                    if i==0:path.moveTo(x,y)
                    else:path.lineTo(x,y)
                c.drawPath(path,stroke=1,fill=0)
            c.setDash([]);c.setFont(font,6.5);c.setFillColor(colors.HexColor("#60748d"))
            c.drawString(6,2,"Grey dashed = reference; blue solid = variant; graph sampled. Exact values in CSV.")

    def footer(canv, doc):
        canv.saveState();canv.setFont(font,7);canv.setFillColor(colors.HexColor("#63788d"))
        canv.drawString(18*mm,12*mm,"EnergyTwin Iceland · Synthetic or user-supplied input · Not plant control")
        canv.drawRightString(A4[0]-18*mm,12*mm,f"Page {doc.page}")
        canv.restoreState()

    storage=io.BytesIO()
    class StableCanvas(canvas.Canvas):
        def __init__(self,*args,**kwargs):
            kwargs["invariant"]=1
            super().__init__(*args,**kwargs)
            self.setTitle("EnergyTwin Iceland scenario study")
            self.setAuthor("EnergyTwin Iceland (open source)")
    doc=SimpleDocTemplate(storage,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=18*mm,bottomMargin=20*mm,
                          title="EnergyTwin Iceland scenario study",author="EnergyTwin Iceland",pageCompression=1)
    s=view["summary"];cur=view["study"]["currency"]
    flow=[]
    flow += [p("ENERGYTWIN ICELAND / CONSULTANT REPORT","ETWSmall"),p(view["study"]["name"],"ETWTitle"),
             p("Scenario comparison: " + view["run"]["scenario_kind"].replace("_"," ")),
             p("Saved " + view["run"]["created_at"] + " UTC · " + str(len(view["reference_hours"])) + " hours · " + cur,"ETWSmall"),
             p("Executive comparison","ETWH")]
    if not view["comparable"]:
        flow.append(p("INFEASIBLE: At least one strict optimization failed. Diagnostic heat deficits are not a feasible plan, and no cost saving can be reported."))
    else:
        flow.append(p("Both strict optimizations are feasible. The cost difference is a scenario operating-cost delta, not investment ROI."))
    flow.append(p("Dataset provenance: " + view["dataset_kind"] + (" (SYNTHETIC, not field calibrated)." if view["dataset_kind"]=="synthetic" else " (unverified imported source).")))
    flow.append(table([["Metric","Reference","Variant"]] + [list(r) for r in _rows(view)],[175,150,150]))
    flow.append(Spacer(1,8))
    flow.append(p("Variable operating cost delta (variant minus reference): " + number(s["variable_cost_delta"],cur)))
    flow.append(p("A lower variable operating cost is not evidence of a profitable investment. CAPEX, fixed OPEX, maintenance, taxes and financing are omitted.","ETWSmall"))
    flow.append(PageBreak())
    flow.append(p("Hourly operation profiles","ETWH"))
    flow.append(p("The graphs are downsampled for presentation. Full recorded hourly values are available in the CSV export.","ETWSmall"))
    flow.append(ProfileChart("demand_mwth","Thermal demand (MWth)"))
    flow.append(Spacer(1,15));flow.append(ProfileChart("soc_end_mwhth","Thermal storage state (MWhth)"))
    flow.append(p("Input sources saved at scenario execution","ETWH"))
    flow.append(table([["Source","Kind","Min MWth","Max MWth","Cost "+cur+"/MWhth"]] +
              [[str(src.get("name",src.get("id",""))),str(src.get("kind","-")),
                number(src["min_mwth"]),number(src["max_mwth"]),number(src["variable_cost_per_mwhth"])] for src in view["sources"]],
              [130,77,76,76,116]))
    flow.append(PageBreak())
    flow.append(p("Assumptions and traceability","ETWH"))
    flow.append(p("Scenario parameters: " + json.dumps(view["input"].get("variant",{}),sort_keys=True,ensure_ascii=False)))
    for note in view["notes"]:
        flow.append(p("• " + note))
    for k, v in (("Run ID",view["run"]["id"]),("Dataset ID",view["run"]["dataset_id"]),
                 ("Dataset SHA-256",view["run"]["dataset_sha256"]),
                 ("Input SHA-256",view["run"]["input_sha256"]),
                 ("Engine SHA-256",view["run"]["engine_sha256"]),
                 ("Report renderer SHA-256",view["renderer_sha256"]),
                 ("Report payload SHA-256",view["bundle_sha256"])):
        flow.append(p(k+": "+v,"ETWSmall"))
    flow.append(p("Scope and limitations","ETWH"))
    for item in manifest(view)["limitations"]:
        flow.append(p("• " + item))
    flow.append(p("The reference and variant have identical chronological boundaries. Costs use static source marginal prices. In infeasible cases, relaxed diagnostics quantify unmet heat only. This report is not a recommendation to control equipment.","ETWSmall"))
    doc.build(flow,onFirstPage=footer,onLaterPages=footer,canvasmaker=StableCanvas)
    return storage.getvalue()


def render(bundle, format_name):
    view=report_view(bundle)
    if format_name=="html": return html_report(view)
    if format_name=="pdf": return pdf_report(view)
    if format_name=="csv": return hourly_csv(view)
    if format_name=="manifest":return canonical(manifest(view))+b"\n"
    raise ReportError("Invalid report output format")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--format",choices=("html","pdf","csv","manifest"),required=True)
    args=parser.parse_args()
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:
            raise ReportError("Report bundle is too large")
        blob=render(json.loads(raw),args.format)
        if len(blob)>12*1024*1024:
            raise ReportError("Report output too large")
        sys.stdout.buffer.write(blob)
        return 0
    except (ReportError, ValueError, TypeError, KeyError, OverflowError) as exc:
        sys.stderr.write("Invalid P0.6 report: " + str(exc)[:240] + "\n")
        return 2


if __name__=="__main__":
    raise SystemExit(main())
