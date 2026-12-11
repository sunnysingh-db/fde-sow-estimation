"""Render the 5-tab FDE Estimates workbook (.xlsx) from estimate.json.

Usage:  python build_estimates_xlsx.py estimate.json "<Customer>_<Use_case>_FDE_Estimates_v<N>.xlsx"
Needs:  openpyxl (falls back to CSV files if missing).  Do not edit per run — fill the JSON instead.
Also writes a hidden "_meta" tab so read_estimates_xlsx.py can rebuild estimate.json after users edit the workbook.
Prints a JSON report: status ok | check_failed | invalid | fallback_csv, totals and problems.
"""
import json, re

REQUIRED_META = ["customer", "use_case", "version"]
ROW_KEYS = ["workstream", "phase", "activity", "sub_activities", "deliverable",
            "effort", "resource", "trace", "weeks"]
EFFORTS = {"Advisory", "Hands-on", "Conditional", "Buffer"}
RESOURCES = {"FDE", "PM"}
BANNED = re.compile(r"\bRSA\b|Resident Solutions? Architect", re.I)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate(m):
    """Return a list of problems (empty list = valid)."""
    errs = []
    meta = m.get("meta", {})
    for k in REQUIRED_META:
        if not meta.get(k):
            errs.append(f"meta.{k} missing")
    rows = m.get("rows") or []
    if not rows:
        errs.append("rows empty")
    nweeks = None
    for i, r in enumerate(rows, 1):
        for k in ROW_KEYS:
            if k not in r:
                errs.append(f"row {i}: '{k}' missing")
        if r.get("effort") not in EFFORTS:
            errs.append(f"row {i}: effort '{r.get('effort')}' not in {sorted(EFFORTS)}")
        if r.get("resource") not in RESOURCES:
            errs.append(f"row {i}: resource '{r.get('resource')}' not in {sorted(RESOURCES)}")
        if r.get("effort") != "Buffer" and r.get("resource") == "FDE" and not r.get("trace"):
            errs.append(f"row {i}: trace (R-number or rule ID) missing")
        w = r.get("weeks") or []
        if nweeks is None:
            nweeks = len(w)
        elif len(w) != nweeks:
            errs.append(f"row {i}: has {len(w)} weeks, expected {nweeks}")
        if any((x or 0) < 0 for x in w):
            errs.append(f"row {i}: negative weekly hours")
    if sum(1 for r in rows if r.get("effort") == "Buffer") != 1:
        errs.append("exactly one Buffer row required")
    # pace check: no FDE over pace*fde_count (and never > 40 per FDE) in any week
    pace = float(meta.get("pace_hpw") or 40)
    fdes = float(meta.get("fde_count") or 1)
    cap = min(pace, 40.0) * fdes
    if nweeks:
        for wk in range(nweeks):
            tot = sum((r["weeks"][wk] or 0) for r in rows if r.get("resource") == "FDE")
            if tot > cap + 1e-6:
                errs.append(f"week {wk+1}: FDE hours {tot} exceed capacity {cap}")
    text = json.dumps(m, ensure_ascii=False)
    if BANNED.search(text):
        errs.append("banned term 'RSA' / 'Resident Solution Architect' found")
    return errs


def row_hours(r):
    return round(sum((x or 0) for x in r.get("weeks", [])), 2)


def totals(m):
    rows = m["rows"]
    fde = sum(row_hours(r) for r in rows if r["resource"] == "FDE")
    pm = sum(row_hours(r) for r in rows if r["resource"] == "PM")
    nweeks = len(rows[0]["weeks"])
    last = 0
    for wk in range(nweeks):
        if any((r["weeks"][wk] or 0) > 0 for r in rows):
            last = wk + 1
    rates = m.get("rates", {})
    india = str(m.get("meta", {}).get("region", "india")).lower() == "india"
    cost = (fde * float(rates.get("FDE", 0) or 0) + pm * float(rates.get("PM", 0) or 0)) if india else None
    return {"fde_hours": round(fde, 2), "pm_hours": round(pm, 2),
            "total_hours": round(fde + pm, 2), "weeks": last, "cost": round(cost, 2) if cost is not None else None}


# ---------------------------------------------------------------- XLSX renderer
import csv, os, sys

META_KEYS = ["meta", "sow", "objective", "background", "disclaimer", "deliverables", "conditional_rows",
             "prerequisites", "databricks_provides", "customer_provides", "budget", "rate_source", "scenarios"]


def run_validator(m, mode=None):
    """Run validate_estimate.py if present next to this script. Returns (errors, warnings, note)."""
    here = os.path.dirname(os.path.abspath(__file__))
    if not os.path.exists(os.path.join(here, "validate_estimate.py")):
        return [], [], "validate_estimate.py not found next to the renderer; full rule set NOT checked"
    sys.path.insert(0, here)
    import validate_estimate as ve
    f = ve.run(m, mode=mode)
    return ([x for x in f if x["severity"] == "ERROR"], [x for x in f if x["severity"] == "WARNING"], "validated")


def _plain_csv(m, out_path):
    """Last-resort fallback: one CSV per tab next to out_path."""
    base = os.path.splitext(out_path)[0]
    paths = []
    nweeks = len(m["rows"][0]["weeks"])
    est = base + "_Estimation.csv"
    with open(est, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Sno", "Workstream", "Phases", "Activities/tasks", "Sub-activities", "Deliverables",
                    "Effort", "Resource", "Ownership", "Trace", "Hours"] + [f"Week {i+1}" for i in range(nweeks)])
        for i, r in enumerate(m["rows"], 1):
            w.writerow([i, r["workstream"], r["phase"], r["activity"], r["sub_activities"], r["deliverable"],
                        r["effort"], r["resource"], r.get("ownership", "Databricks"), r["trace"], row_hours(r)] + r["weeks"])
    paths.append(est)
    ao = base + "_Assumptions_OOS.csv"
    with open(ao, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["#", "Assumptions", "Out of Scope", "Deliverables"])
        a, o, d = m.get("assumptions", []), m.get("out_of_scope", []), m.get("deliverables", [])
        for i in range(max(len(a), len(o), len(d))):
            w.writerow([i + 1, a[i] if i < len(a) else "", o[i] if i < len(o) else "", d[i] if i < len(d) else ""])
    paths.append(ao)
    return paths


def build(m, out_path, styled=True):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from openpyxl.utils import get_column_letter as L

    meta = m["meta"]
    rows = m["rows"]
    nweeks = len(rows[0]["weeks"])
    rates = m.get("rates", {})
    india = (meta.get("region", "india").lower() == "india")
    wb = Workbook()
    thin = Side(style="thin", color="000000")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    hdr_fill = PatternFill("solid", fgColor="D9D9D9")
    bar_fill = PatternFill("solid", fgColor="8BCAE7")

    def style_header(ws, r, c1, c2):
        if not styled:
            return
        for c in range(c1, c2 + 1):
            cell = ws.cell(r, c)
            cell.font = Font(bold=True, size=11)
            cell.fill = hdr_fill
            cell.border = border
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    def style_body(ws, r1, r2, c1, c2, bold=False):
        if not styled:
            return
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                cell = ws.cell(r, c)
                cell.font = Font(size=10, bold=bold)
                cell.border = border
                cell.alignment = Alignment(wrap_text=True, vertical="top")

    # ---- Tab 1: Assumptions & OOS
    ws = wb.active
    ws.title = "Assumptions & OOS"
    heads = ["#", "Assumptions", "", "Out of Scope", "", "Advisory Sections" if meta.get("archetype", "") in ("A1", "A2") else "Delivery Sections", "", "Deliverables"]
    for c, h in enumerate(heads, 1):
        ws.cell(1, c, h)
    style_header(ws, 1, 1, len(heads))
    a, o = m.get("assumptions", []), m.get("out_of_scope", [])
    secs = [r for r in rows if r["effort"] not in ("Buffer",) and r["resource"] == "FDE"]
    n = max(len(a), len(o), len(secs))
    for i in range(n):
        ws.cell(i + 2, 1, i + 1)
        if i < len(a): ws.cell(i + 2, 2, a[i])
        if i < len(o): ws.cell(i + 2, 4, o[i])
        if i < len(secs):
            ws.cell(i + 2, 6, secs[i]["activity"])
            ws.cell(i + 2, 8, secs[i]["deliverable"])
    style_body(ws, 2, n + 1, 1, len(heads))
    r0 = n + 3
    ws.cell(r0, 1, "Engagement Objective"); ws.cell(r0, 2, m.get("objective", ""))
    ws.cell(r0 + 1, 1, "Disclaimer"); ws.cell(r0 + 1, 2, m.get("disclaimer", "Estimates are indicative and based on current understanding; changes follow change control."))
    if styled:
        ws.cell(r0, 1).font = Font(bold=True); ws.cell(r0 + 1, 1).font = Font(bold=True)
    for col, wdt in zip("ABCDEFGH", (5, 60, 2, 50, 2, 40, 2, 40)):
        ws.column_dimensions[col].width = wdt

    # ---- Tab 2: Estimation
    es = wb.create_sheet("Estimation")
    if meta.get("doc_file"):
        es.cell(1, 1, f"Scoping Doc: {meta['doc_file']}")
    H = 2
    fixed = ["Sno", "Workstream", "Phases", "Activities/tasks", "Sub-activities", "Deliverables", "Effort",
             "Resource", "Ownership", "Trace", "Hours", "Rate", "Cost"]
    wk0 = len(fixed) + 1
    heads = fixed + [f"Week {i+1}" for i in range(nweeks)] + ["Totals"]
    for c, h in enumerate(heads, 1):
        es.cell(H, c, h)
    style_header(es, H, 1, len(heads))
    first = H + 1
    for i, r in enumerate(rows):
        rr = first + i
        vals = [i + 1, r["workstream"], r["phase"], r["activity"], r["sub_activities"], r["deliverable"],
                r["effort"], r["resource"], r.get("ownership", "Databricks"), r["trace"]]
        for c, v in enumerate(vals, 1):
            es.cell(rr, c, v)
        wl, wr = L(wk0), L(wk0 + nweeks - 1)
        es.cell(rr, 11, f"=SUM({wl}{rr}:{wr}{rr})")
        rate = rates.get(r["resource"]) if india else None
        es.cell(rr, 12, rate if rate is not None else "[regional rate card needed]")
        es.cell(rr, 13, f"=IFERROR(K{rr}*L{rr},0)")
        for k, h in enumerate(r["weeks"]):
            es.cell(rr, wk0 + k, h if h else None)
        es.cell(rr, wk0 + nweeks, f"=K{rr}")
    last = first + len(rows) - 1
    tr = last + 1
    es.cell(tr, 4, "Totals")
    es.cell(tr, 11, f"=SUM(K{first}:K{last})")
    es.cell(tr, 13, f"=SUM(M{first}:M{last})")
    for k in range(nweeks):
        cl = L(wk0 + k)
        es.cell(tr, wk0 + k, f"=SUM({cl}{first}:{cl}{last})")
    es.cell(tr, wk0 + nweeks, f"=K{tr}")
    style_body(es, first, last, 1, len(heads))
    style_body(es, tr, tr, 1, len(heads), bold=True)
    rs = tr + 2
    for c, h in enumerate(["Role", "Rate card (per hour)", "Hours", "Cost"], 1):
        es.cell(rs, c, h)
    style_header(es, rs, 1, 4)
    for j, role in enumerate(["FDE", "PM"], 1):
        rr = rs + j
        es.cell(rr, 1, role)
        es.cell(rr, 2, rates.get(role) if india else "[regional rate card needed]")
        es.cell(rr, 3, f'=SUMIF(H{first}:H{last},"{role}",K{first}:K{last})')
        es.cell(rr, 4, f"=IFERROR(B{rr}*C{rr},0)")
    es.cell(rs + 3, 1, "Total"); es.cell(rs + 3, 3, f"=C{rs+1}+C{rs+2}"); es.cell(rs + 3, 4, f"=D{rs+1}+D{rs+2}")
    style_body(es, rs + 1, rs + 2, 1, 4)
    style_body(es, rs + 3, rs + 3, 1, 4, bold=True)
    if m.get("conditional_rows"):
        cr = rs + 5
        es.cell(cr, 1, "Conditional activities (outside the total unless approved)")
        if styled: es.cell(cr, 1).font = Font(bold=True)
        for c, h in enumerate(["Activity", "Trigger", "Indicative FDE hours"], 1):
            es.cell(cr + 1, c, h)
        style_header(es, cr + 1, 1, 3)
        for j, c in enumerate(m["conditional_rows"], 2):
            es.cell(cr + j, 1, c["activity"]); es.cell(cr + j, 2, c["trigger"]); es.cell(cr + j, 3, c["hours"])
        style_body(es, cr + 2, cr + 1 + len(m["conditional_rows"]), 1, 3)
    es.freeze_panes = "E3"
    for col, wdt in {"A": 5, "B": 22, "C": 16, "D": 34, "E": 60, "F": 32, "G": 11, "H": 9, "I": 11, "J": 14, "K": 8, "L": 10, "M": 11}.items():
        es.column_dimensions[col].width = wdt
    for k in range(nweeks + 1):
        es.column_dimensions[L(wk0 + k)].width = 7

    # ---- Tab 3: Gantt Chart
    gs = wb.create_sheet("Gantt Chart")
    t = totals(m)
    kind = "Advisory" if meta.get("archetype", "") in ("A1", "A2") else "Delivery"
    gs.cell(1, 1, f"{meta['customer']} — Databricks FDE {kind} : {t['weeks']}-Week Gantt (tied to Estimation)")
    gs.cell(2, 1, f"FDE {t['fde_hours']} h incl. buffer; pace {meta.get('pace_hpw','?')} h/week × {meta.get('fde_count',1)} FDE; PM {t['pm_hours']} h; funding: {meta.get('funding','[funding]')}")
    gs.merge_cells(start_row=2, start_column=1, end_row=2, end_column=nweeks + 2)
    if styled:
        gs.cell(1, 1).font = Font(bold=True, size=12)
    gh = 3
    for c, h in enumerate(["Activities/tasks"] + [f"W{i+1}" for i in range(nweeks)] + ["Total"], 1):
        gs.cell(gh, c, h)
    style_header(gs, gh, 1, nweeks + 2)
    for i, r in enumerate(rows):
        rr = gh + 1 + i
        gs.cell(rr, 1, f"{r['activity']} ({r['resource']})")
        for k, h in enumerate(r["weeks"]):
            gs.cell(rr, 2 + k, h if h else None)
        gs.cell(rr, nweeks + 2, f"=SUM(B{rr}:{L(nweeks+1)}{rr})")
    gl = gh + len(rows)
    style_body(gs, gh + 1, gl, 1, nweeks + 2)
    wt = gl + 1
    gs.cell(wt, 1, "Weekly total (hrs)")
    for k in range(nweeks + 1):
        cl = L(2 + k)
        gs.cell(wt, 2 + k, f"=SUM({cl}{gh+1}:{cl}{gl})")
    style_body(gs, wt, wt, 1, nweeks + 2, bold=True)
    gs.column_dimensions["A"].width = 50
    for k in range(nweeks + 1):
        gs.column_dimensions[L(2 + k)].width = 7
    if styled:  # shade Gantt bars after body styling
        for i, r in enumerate(rows):
            for k, h in enumerate(r["weeks"]):
                if h:
                    gs.cell(gh + 1 + i, 2 + k).fill = bar_fill

    # ---- Tab 4: Volumetric
    vs = wb.create_sheet("Volumetric")
    vs.cell(1, 1, f"Volumetric & {'Advisory-Sample' if kind == 'Advisory' else 'Delivery'} Reference")
    if styled: vs.cell(1, 1).font = Font(bold=True, size=12)
    for c, h in enumerate(["#", "Dimension / Workload", "Volume (as-is, per source document)", "Sample reviewed / scope basis"], 1):
        vs.cell(3, c, h)
    style_header(vs, 3, 1, 4)
    vol = m.get("volumetric", [])
    for i, v in enumerate(vol, 1):
        vs.cell(3 + i, 1, i); vs.cell(3 + i, 2, v.get("dimension", "")); vs.cell(3 + i, 3, v.get("volume", "not stated")); vs.cell(3 + i, 4, v.get("basis", ""))
    style_body(vs, 4, 3 + len(vol), 1, 4)
    es_r = 5 + len(vol)
    for j, (k, v) in enumerate([("Customer", meta["customer"]), ("Partner", meta.get("partner", "None")),
                                 ("Archetype", meta.get("archetype", "")), ("Funding", meta.get("funding", ""))]):
        vs.cell(es_r + j, 2, k); vs.cell(es_r + j, 3, v)
    for col, wdt in zip("ABCD", (5, 34, 44, 44)):
        vs.column_dimensions[col].width = wdt

    # ---- Tab 5: Pricing
    ps = wb.create_sheet("Pricing")
    for c, h in enumerate(["Role", "Rate card (per hour)", "Hours", "Cost"], 1):
        ps.cell(1, c, h)
    style_header(ps, 1, 1, 4)
    for j, role in enumerate(["FDE", "PM"], 2):
        ps.cell(j, 1, role)
        ps.cell(j, 2, rates.get(role) if india else "[regional rate card needed]")
        ps.cell(j, 3, f"=Estimation!C{rs + j - 1}")
        ps.cell(j, 4, f"=IFERROR(B{j}*C{j},0)")
    ps.cell(4, 1, "Total"); ps.cell(4, 3, "=C2+C3"); ps.cell(4, 4, "=D2+D3")
    nxt = 5
    if m.get("budget"):
        ps.cell(5, 1, "Budget"); ps.cell(5, 4, m["budget"])
        ps.cell(6, 1, "Headroom"); ps.cell(6, 4, "=D5-D4")
        nxt = 7
    style_body(ps, 2, nxt - 1, 1, 4)
    ps.cell(nxt + 1, 1, m.get("rate_source", "Rates: FDE & Enablement Services Offerings - Rates & Pricing, India tier (pricing/rate-card-india.md)"))
    if m.get("scenarios"):  # optional compact scenario comparison; read_estimates_xlsx.py only reads Pricing rows 2-3
        s0 = nxt + 3
        ps.cell(s0, 1, "Scenario comparison (Option B drives this workbook)")
        if styled: ps.cell(s0, 1).font = Font(bold=True)
        sh = ["Option", "Label", "Scope", "FDE hours", "PM hours", "Weeks", "Estimated cost", "Key trade-offs"]
        for c, h in enumerate(sh, 1):
            ps.cell(s0 + 1, c, h)
        style_header(ps, s0 + 1, 1, len(sh))
        for j, s in enumerate(m["scenarios"], 2):
            vals = [s.get("name"), s.get("label"), s.get("scope_summary"), s.get("fde_hours"), s.get("pm_hours"), s.get("weeks"),
                    s.get("estimated_cost") if india else "[regional rate card needed]", s.get("key_tradeoffs")]
            for c, v in enumerate(vals, 1):
                ps.cell(s0 + j, c, v)
        style_body(ps, s0 + 2, s0 + 1 + len(m["scenarios"]), 1, len(sh))
        for col, wdt in zip("EFGH", (10, 8, 14, 40)):
            ps.column_dimensions[col].width = wdt
    for col, wdt in zip("ABCD", (24, 22, 10, 14)):
        ps.column_dimensions[col].width = wdt

    # ---- hidden _meta tab (round-trip support for read_estimates_xlsx.py)
    mt = wb.create_sheet("_meta")
    payload = {k: m[k] for k in META_KEYS if k in m}
    payload["row_tags"] = [[r["activity"], r["scenarios"]] for r in rows if r.get("scenarios")]
    mt.cell(1, 1, json.dumps(payload, ensure_ascii=False))
    mt.sheet_state = "hidden"

    wb.save(out_path)


def self_check(m, out_path):
    from openpyxl import load_workbook
    wb = load_workbook(out_path)
    want = ["Assumptions & OOS", "Estimation", "Gantt Chart", "Volumetric", "Pricing"]
    problems = [f"missing tab {t}" for t in want if t not in wb.sheetnames]
    es = wb["Estimation"]
    n = sum(1 for r in range(3, 3 + len(m["rows"])) if es.cell(r, 4).value)
    if n != len(m["rows"]):
        problems.append(f"Estimation rows {n} != {len(m['rows'])}")
    for ws in wb.worksheets:
        if ws.title == "_meta":
            continue
        for row in ws.iter_rows(values_only=True):
            for v in row:
                if isinstance(v, str) and BANNED.search(v):
                    problems.append(f"banned term in {ws.title}: {v[:40]}")
    return problems


def main(json_path, out_path, skip_validate=False):
    m = load(json_path)
    errs = validate(m)
    if errs:
        print(json.dumps({"status": "invalid", "errors": errs}, indent=2)); return 2
    warnings, vnote = [], "skipped (--skip-validate)"
    if not skip_validate:
        verr, warnings, vnote = run_validator(m)
        if verr:
            print(json.dumps({"status": "invalid", "validator_errors": verr}, indent=2)); return 2
    mode = "styled"
    try:
        build(m, out_path, styled=True)
    except ImportError:
        paths = _plain_csv(m, out_path)
        print(json.dumps({"status": "fallback_csv", "files": paths, "totals": totals(m), "validator": vnote}, indent=2)); return 0
    except Exception as e:  # styling or layout failure -> plain workbook
        mode = f"plain (styled failed: {e})"
        build(m, out_path, styled=False)
    problems = self_check(m, out_path)
    print(json.dumps({"status": "ok" if not problems else "check_failed", "mode": mode, "file": out_path,
                      "totals": totals(m), "validator": vnote,
                      "validator_warnings": [f"{w['rule_id']}: {w['message']}" for w in warnings], "problems": problems}, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    _args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(_args[0], _args[1], skip_validate="--skip-validate" in sys.argv))