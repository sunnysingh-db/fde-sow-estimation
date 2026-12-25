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
RESOURCES = {"FDE", "PM", "Partner"}  # v3.9: Partner = partner hands-on hours under FDE direction (never FDE hours)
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


def partner_sold(m):
    """v3.9: True when Databricks sells the partner hours (they enter the Databricks total)."""
    return bool(m.get("meta", {}).get("partner_sold_by_databricks"))


def has_partner(m):
    return any(r.get("resource") == "Partner" for r in m.get("rows", []))


def partner_label(r):
    """Sub-activities prefix for a Partner row: '<role> (partner)'."""
    role = str(r.get("partner_role") or "Partner engineer").strip()
    return role if role.lower().endswith("(partner)") else f"{role} (partner)"


def partner_roles(m):
    out = []
    for r in m.get("rows", []):
        if r.get("resource") == "Partner":
            lab = partner_label(r)
            if lab not in out:
                out.append(lab)
    return out


def totals(m):
    rows = m["rows"]
    fde = sum(row_hours(r) for r in rows if r["resource"] == "FDE")
    pm = sum(row_hours(r) for r in rows if r["resource"] == "PM")
    partner = sum(row_hours(r) for r in rows if r["resource"] == "Partner")
    nweeks = len(rows[0]["weeks"])
    last = 0
    for wk in range(nweeks):
        if any((r["weeks"][wk] or 0) > 0 for r in rows):
            last = wk + 1
    rates = m.get("rates", {})
    india = str(m.get("meta", {}).get("region", "india")).lower() == "india"
    cost = (fde * float(rates.get("FDE", 0) or 0) + pm * float(rates.get("PM", 0) or 0)) if india else None
    sold = partner_sold(m)
    if cost is not None and sold and partner:
        pr = rates.get("Partner")
        cost = cost + partner * float(pr) if isinstance(pr, (int, float)) else cost
    out = {"fde_hours": round(fde, 2), "pm_hours": round(pm, 2),
           "total_hours": round(fde + pm, 2), "weeks": last, "cost": round(cost, 2) if cost is not None else None}
    if partner:  # v3.9 keys only when Partner rows exist (old reports unchanged)
        out.update({"partner_hours": round(partner, 2), "partner_sold_by_databricks": sold,
                    "databricks_total_hours": round(fde + pm + (partner if sold else 0), 2),
                    "programme_hours": round(fde + pm + partner, 2)})
    return out


# ---------------------------------------------------------------- XLSX renderer
import csv, os, sys

LAYOUT_VERSION = "3.7"  # v3.9 workbook layout (Partner rows); read_estimates_xlsx.py also reads 3.5 (no Overview, no Hands-on by, header row 2) and 3.6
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
                    "Effort", "Resource", "Ownership", "Hands-on by", "Trace", "Hours"] + [f"Week {i+1}" for i in range(nweeks)])
        for i, r in enumerate(m["rows"], 1):
            w.writerow([i, r["workstream"], r["phase"], r["activity"], _sub_text(r), r["deliverable"],
                        _effort_text(r), r["resource"], r.get("ownership", "Databricks"), _hands_on_by(r, m["meta"]), r["trace"], row_hours(r)] + r["weeks"])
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


def PRICING_TOTAL_ROW(m):
    """Pricing row holding the Databricks fee total: 4 without Partner rows (3.6 layout), 5 with them (v3.9)."""
    return 5 if has_partner(m) else 4


def _sub_text(r):
    """Sub-activities cell; Partner rows are prefixed '<role> (partner) — ' (v3.9; the reader strips it)."""
    return f"{partner_label(r)} — {r['sub_activities']}" if r.get("resource") == "Partner" else r["sub_activities"]


def _effort_text(r):
    """Partner rows are hands-on work (v3.9); Conditional stays Conditional."""
    return "Hands-on" if r.get("resource") == "Partner" and r.get("effort") != "Conditional" else r["effort"]


def _hands_on_by(r, meta):
    """Who does the hands-on work for this row (v3.6). Advisory rows: the partner or customer builds; Databricks advises."""
    if r.get("hands_on_by"):
        return r["hands_on_by"]
    if r.get("resource") == "Partner":
        p = meta.get("partner")
        return p if p and str(p).lower() not in ("none", "n/a", "") else "Partner"
    if r.get("effort") == "Advisory" and r.get("resource") == "FDE":
        p = meta.get("partner")
        return p if p and str(p).lower() not in ("none", "n/a", "") else "Customer"
    return "Databricks"


# Visual standard (v3.6): restrained palette; dark text on light fills; status never by colour alone.
PALETTE = {"title": "142A38", "header": "344D5C", "accent": "FF3621", "band": "F4F7F9", "border": "D7E1E6",
           "input": "EAF3FF", "calc": "F1F4F6", "buffer": "FFF1D6", "pm": "EDE8F7", "partner": "E3F4E1", "bar": "8BCAE7", "warn": "FFF0CC"}


def build(m, out_path, styled=True):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule

    meta = m["meta"]
    rows = m["rows"]
    nweeks = len(rows[0]["weeks"])
    rates = m.get("rates", {})
    india = (meta.get("region", "india").lower() == "india")
    cur = meta.get("currency", "USD")
    money = '"$"#,##0.00' if cur == "USD" else '#,##0.00'
    hrs_fmt = '#,##0;-#,##0;""'
    wb = Workbook()
    P = PALETTE
    thin = Side(style="thin", color=P["border"])
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    hdr_fill = PatternFill("solid", fgColor=P["header"])
    fill = lambda k: PatternFill("solid", fgColor=P[k])
    kind = "Advisory" if meta.get("archetype", "") in ("A1", "A2", "A6") else "Delivery"
    t = totals(m)

    def title(ws, text, sub=None, width=8):
        ws.cell(1, 1, text)
        if sub:
            ws.cell(2, 1, sub)
        if styled:
            ws.cell(1, 1).font = Font(bold=True, size=14, color=P["title"])
            if sub:
                ws.cell(2, 1).font = Font(italic=True, size=9, color="536773")

    def style_header(ws, r, c1, c2):
        if not styled:
            return
        for c in range(c1, c2 + 1):
            cell = ws.cell(r, c)
            cell.font = Font(bold=True, size=10, color="FFFFFF")
            cell.fill = hdr_fill
            cell.border = border
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[r].height = 30

    def style_body(ws, r1, r2, c1, c2, bold=False, band=True):
        if not styled:
            return
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                cell = ws.cell(r, c)
                cell.font = Font(size=10, bold=bold, color="203440")
                cell.border = border
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                if band and not bold and (r - r1) % 2 == 1:
                    cell.fill = fill("band")
                if bold:
                    cell.fill = fill("calc")

    def setup(ws, landscape=True, header_rows=None):
        if not styled:
            return
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation = "landscape" if landscape else "portrait"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        if header_rows:
            ws.print_title_rows = header_rows

    # ---- Tab 0: Overview (v3.6; derived view, never read back)
    ov = wb.active
    ov.title = "Overview"
    title(ov, f"{meta['customer']} — {meta.get('use_case', '')}: Databricks FDE {kind} Estimate (v{meta.get('version', 1)})",
          "Summary view. Edit the Estimation tab; figures here are live formulas.")
    first = 4  # Estimation first data row (header row 3)
    last = first + len(rows) - 1
    hp, sold = has_partner(m), partner_sold(m)
    kv = [("Customer", meta["customer"]), ("Partner", meta.get("partner", "None")), ("Use case", meta.get("use_case", "")),
          ("Engagement type", f"{kind} ({meta.get('archetype', '')})"), ("Funding", meta.get("funding", "")),
          ("Duration (weeks)", nweeks), ("FDE hours (incl. buffer)", f'=SUMIF(Estimation!$H${first}:$H${last},"FDE",Estimation!$L${first}:$L${last})'),
          ("PM hours", f'=SUMIF(Estimation!$H${first}:$H${last},"PM",Estimation!$L${first}:$L${last})')]
    if hp:  # v3.9: partner hands-on effort shown next to FDE/PM, never inside the FDE figure
        kv += [("Partner hands-on effort (hours)", f'=SUMIF(Estimation!$H${first}:$H${last},"Partner",Estimation!$L${first}:$L${last})'),
               ("Databricks total hours" + (" (incl. partner, sold by Databricks)" if sold else " (FDE + PM)"), "=B10+B11+B12" if sold else "=B10+B11"),
               ("Programme effort (FDE + PM + Partner)", "=B10+B11+B12")]
        hrs_rows, tot_rows = (10, 11, 12, 13, 14), (13, 14)
    else:
        kv += [("Total hours", "=B10+B11")]
        hrs_rows, tot_rows = (10, 11, 12), (12,)
    fee_row = 4 + len(kv)
    kv += [("Estimated fees", f"=Pricing!D{PRICING_TOTAL_ROW(m)}"), ("Version", meta.get("version", 1))]
    for k, (a, b) in enumerate(kv):
        ov.cell(4 + k, 1, a); ov.cell(4 + k, 2, b)
    style_body(ov, 4, 3 + len(kv), 1, 2, band=False)
    if styled:
        for k in range(len(kv)):
            ov.cell(4 + k, 1).font = Font(bold=True, size=10, color="203440")
        for rr in hrs_rows:
            ov.cell(rr, 2).number_format = hrs_fmt
        ov.cell(fee_row, 2).number_format = money
        for rr in tot_rows + (fee_row,):
            ov.cell(rr, 2).font = Font(bold=True, size=12, color=P["title"])
    r0 = 5 + len(kv)
    ov.cell(r0, 1, "Objective"); ov.cell(r0, 2, m.get("objective", ""))
    if styled:
        ov.cell(r0, 1).font = Font(bold=True, size=11, color=P["title"])
        ov.cell(r0, 2).alignment = Alignment(wrap_text=True, vertical="top")
    ws_r = r0 + 2
    ov.cell(ws_r, 1, "What you get, by workstream")
    if styled: ov.cell(ws_r, 1).font = Font(bold=True, size=11, color=P["title"])
    oh = ["Workstream", "Deliverables (count × artefact; exit)", "FDE hours", "Weeks active", "Databricks capability", "Who builds"]
    if hp:
        oh.append("Partner hours")
    for c, h in enumerate(oh, 1):
        ov.cell(ws_r + 1, c, h)
    style_header(ov, ws_r + 1, 1, len(oh))
    wss = []
    for r in rows:
        if r["effort"] in ("Buffer",) or r["resource"] not in ("FDE", "Partner"):
            continue
        if r["workstream"] not in wss:
            wss.append(r["workstream"])
    for k, wsn in enumerate(wss):
        rr = ws_r + 2 + k
        mine = [r for r in rows if r["workstream"] == wsn and r["resource"] == "FDE" and r["effort"] != "Buffer"]
        prow = [r for r in rows if r["workstream"] == wsn and r["resource"] == "Partner"]
        act = [i for i, w_ in enumerate(map(sum, zip(*[r["weeks"] for r in (mine or prow)]))) if w_]
        ov.cell(rr, 1, wsn)
        ov.cell(rr, 2, "\n".join(f"• {r['deliverable']}" for r in (mine + prow) if r.get("deliverable")))
        ov.cell(rr, 3, f'=SUMIFS(Estimation!$L${first}:$L${last},Estimation!$B${first}:$B${last},A{rr},Estimation!$H${first}:$H${last},"FDE",Estimation!$G${first}:$G${last},"<>Buffer")')
        ov.cell(rr, 4, f"W{act[0]+1}–W{act[-1]+1}" if act else "")
        caps_ = []
        for r in mine:
            for c_ in str(r.get("capability") or "").split(";"):
                if c_.strip() and c_.strip() not in caps_:
                    caps_.append(c_.strip())
        ov.cell(rr, 5, ", ".join(caps_))  # v3.7
        who = []  # v3.9: who does the hands-on work in this workstream
        for r in mine:
            if r.get("effort") == "Hands-on":
                h_ = _hands_on_by(r, meta)
                h_ = "Databricks FDE" if h_ == "Databricks" else h_
                if h_ not in who:
                    who.append(h_)
        for r in prow:
            if partner_label(r) not in who:
                who.append(partner_label(r) + " under FDE direction")
        if not who:
            for r in mine:
                h_ = _hands_on_by(r, meta)
                if h_ not in who:
                    who.append(h_)
        ov.cell(rr, 6, ", ".join(who))
        if hp:
            ov.cell(rr, 7, f'=SUMIFS(Estimation!$L${first}:$L${last},Estimation!$B${first}:$B${last},A{rr},Estimation!$H${first}:$H${last},"Partner")')
    wl_ = ws_r + 1 + len(wss)
    style_body(ov, ws_r + 2, wl_, 1, len(oh))
    if styled:
        for rr in range(ws_r + 2, wl_ + 1):
            ov.cell(rr, 3).number_format = hrs_fmt
            if hp:
                ov.cell(rr, 7).number_format = hrs_fmt
            ov.row_dimensions[rr].height = max(30, 14 * (1 + str(ov.cell(rr, 2).value or "").count("\n")))
    nr = wl_ + 2
    cust = [x for x in (m.get("customer_provides") or m.get("prerequisites") or [])]
    if cust:
        ov.cell(nr, 1, "What we need from you")
        if styled: ov.cell(nr, 1).font = Font(bold=True, size=11, color=P["title"])
        for k, x in enumerate(cust):
            ov.cell(nr + 1 + k, 1, k + 1); ov.cell(nr + 1 + k, 2, x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))
        style_body(ov, nr + 1, nr + len(cust), 1, 2)
        nr = nr + len(cust) + 2
    oos = m.get("out_of_scope", [])
    if oos:
        ov.cell(nr, 1, "Not included (see Assumptions & OOS)")
        if styled: ov.cell(nr, 1).font = Font(bold=True, size=11, color=P["title"])
        for k, x in enumerate(oos[:5]):
            ov.cell(nr + 1 + k, 1, k + 1); ov.cell(nr + 1 + k, 2, x)
        style_body(ov, nr + 1, nr + min(5, len(oos)), 1, 2)
        nr = nr + min(5, len(oos)) + 2
    if m.get("conditional_rows"):
        ov.cell(nr, 1, f"Optional / conditional scope: {len(m['conditional_rows'])} item(s), outside the total (Estimation tab)")
        if styled: ov.cell(nr, 1).font = Font(italic=True, size=10, color="536773")
        nr += 2
    ov.cell(nr, 1, "Disclaimer"); ov.cell(nr, 2, m.get("disclaimer", "Estimates are indicative and based on current understanding; changes follow change control."))
    if styled:
        ov.cell(nr, 1).font = Font(bold=True, size=10); ov.cell(nr, 2).alignment = Alignment(wrap_text=True, vertical="top")
    for col, wdt in zip("ABCDEFG", (30, 80, 12, 14, 22, 26, 12)):
        ov.column_dimensions[col].width = wdt
    setup(ov, landscape=False)

    # ---- Tab 1: Assumptions & OOS (columns B and D are read back; v3.6 drops the duplicated Sections/Deliverables lists)
    ws = wb.create_sheet("Assumptions & OOS")
    heads = ["#", "Assumptions", "", "Out of Scope"]
    for c, h in enumerate(heads, 1):
        ws.cell(1, c, h)
    style_header(ws, 1, 1, len(heads))
    a, o = m.get("assumptions", []), m.get("out_of_scope", [])
    n = max(len(a), len(o), 1)
    for i in range(n):
        ws.cell(i + 2, 1, i + 1)
        if i < len(a): ws.cell(i + 2, 2, a[i])
        if i < len(o): ws.cell(i + 2, 4, o[i])
    style_body(ws, 2, n + 1, 1, len(heads))
    if styled:
        for i in range(n):
            ws.cell(i + 2, 3).fill = PatternFill(fill_type=None); ws.cell(i + 2, 3).border = Border()
        ws.cell(1, 3).fill = PatternFill(fill_type=None); ws.cell(1, 3).border = Border()
    r0 = n + 3
    ws.cell(r0, 1, "Engagement Objective"); ws.cell(r0, 2, m.get("objective", ""))
    ws.cell(r0 + 1, 1, "Disclaimer"); ws.cell(r0 + 1, 2, m.get("disclaimer", "Estimates are indicative and based on current understanding; changes follow change control."))
    if styled:
        for rr in (r0, r0 + 1):
            ws.cell(rr, 1).font = Font(bold=True); ws.cell(rr, 2).alignment = Alignment(wrap_text=True, vertical="top")
    for col, wdt in zip("ABCD", (5, 70, 2, 55)):
        ws.column_dimensions[col].width = wdt
    ws.freeze_panes = "A2"
    setup(ws, landscape=True, header_rows="1:1")

    # ---- Tab 2: Estimation (system of record; headers are read back by name)
    es = wb.create_sheet("Estimation")
    es.cell(1, 1, f"{meta['customer']} — Scope, deliverables & effort (v{meta.get('version', 1)})")
    es.cell(2, 1, (f"Scoping doc: {meta['doc_file']}. " if meta.get("doc_file") else "") +
            "Edit blue week cells only; Hours, Cost and totals are formulas. Rates come from the Pricing tab.")
    if styled:
        es.cell(1, 1).font = Font(bold=True, size=14, color=P["title"]); es.cell(2, 1).font = Font(italic=True, size=9, color="536773")
    H = 3
    fixed = ["Sno", "Workstream", "Phases", "Activities/tasks", "Sub-activities", "Deliverables", "Effort",
             "Resource", "Ownership", "Hands-on by", "Trace", "Hours", "Rate", "Cost"]
    ci = {h: k + 1 for k, h in enumerate(fixed)}
    cH, cR, cC = L(ci["Hours"]), L(ci["Rate"]), L(ci["Cost"])
    wk0 = len(fixed) + 1
    heads = fixed + [f"Week {i+1}" for i in range(nweeks)]
    for c, h in enumerate(heads, 1):
        es.cell(H, c, h)
    style_header(es, H, 1, len(heads))
    rate_ref = {"FDE": "Pricing!$B$2", "PM": "Pricing!$B$3", "Partner": "Pricing!$B$4"}
    for i, r in enumerate(rows):
        rr = first + i
        vals = [i + 1, r["workstream"], r["phase"], r["activity"], _sub_text(r), r["deliverable"],
                _effort_text(r), r["resource"], r.get("ownership", "Partner" if r["resource"] == "Partner" else "Databricks"), _hands_on_by(r, meta), r["trace"]]
        for c, v in enumerate(vals, 1):
            es.cell(rr, c, v)
        wl, wr = L(wk0), L(wk0 + nweeks - 1)
        es.cell(rr, ci["Hours"], f"=SUM({wl}{rr}:{wr}{rr})")
        es.cell(rr, ci["Rate"], f"={rate_ref[r['resource']]}" if r["resource"] in rate_ref else "[rate needed]")
        es.cell(rr, ci["Cost"], f"=IFERROR({cH}{rr}*{cR}{rr},0)")
        for k, h in enumerate(r["weeks"]):
            es.cell(rr, wk0 + k, h if h else None)
    tr = last + 1
    es.cell(tr, ci["Activities/tasks"], "Totals")
    es.cell(tr, ci["Hours"], f"=SUM({cH}{first}:{cH}{last})")
    es.cell(tr, ci["Cost"], f"=SUM({cC}{first}:{cC}{last})")
    for k in range(nweeks):
        cl = L(wk0 + k)
        es.cell(tr, wk0 + k, f"=SUM({cl}{first}:{cl}{last})")
    style_body(es, first, last, 1, len(heads))
    style_body(es, tr, tr, 1, len(heads), bold=True)
    if styled:
        for i, r in enumerate(rows):
            rr = first + i
            tint = "buffer" if r["effort"] == "Buffer" else ("pm" if r["resource"] == "PM" else ("partner" if r["resource"] == "Partner" else None))
            for c in range(1, len(heads) + 1):
                if tint:
                    es.cell(rr, c).fill = fill(tint)
            for k in range(nweeks):
                es.cell(rr, wk0 + k).fill = fill("input") if not tint else fill(tint)
                es.cell(rr, wk0 + k).alignment = Alignment(horizontal="center", vertical="top")
                es.cell(rr, wk0 + k).number_format = hrs_fmt
            es.cell(rr, ci["Hours"]).number_format = hrs_fmt
            es.cell(rr, ci["Rate"]).number_format = money
            es.cell(rr, ci["Cost"]).number_format = money
            longest = max(len(str(r.get(k_, "") or "")) for k_ in ("sub_activities", "deliverable", "activity"))
            es.row_dimensions[rr].height = min(120, max(30, 15 * (1 + longest // 55)))
        es.cell(tr, ci["Cost"]).number_format = money
        es.cell(tr, ci["Hours"]).number_format = hrs_fmt
        es.auto_filter.ref = f"A{H}:{L(len(heads))}{last}"
        lists = {"Effort": '"Advisory,Hands-on,Conditional,Buffer"', "Resource": '"FDE,PM,Partner"'}
        for h, f_ in lists.items():
            dv = DataValidation(type="list", formula1=f_, allow_blank=False)
            es.add_data_validation(dv); dv.add(f"{L(ci[h])}{first}:{L(ci[h])}{last}")
    rs = tr + 2
    for c, h in enumerate(["Role", "Rate card (per hour)", "Hours", "Cost"], 1):
        es.cell(rs, c, h)
    style_header(es, rs, 1, 4)
    roles_ = ["FDE", "PM"] + (["Partner"] if hp else [])
    for j, role in enumerate(roles_, 1):
        rr = rs + j
        es.cell(rr, 1, role)
        es.cell(rr, 2, f"={rate_ref[role]}")
        es.cell(rr, 3, f'=SUMIF(H{first}:H{last},"{role}",{cH}{first}:{cH}{last})')
        es.cell(rr, 4, f"=IFERROR(B{rr}*C{rr},0)")
    if hp:  # v3.9: Databricks total = FDE + PM (+ Partner only when sold by Databricks); programme effort = all three
        dt = rs + 4
        es.cell(dt, 1, "Databricks total" + (" (incl. partner, sold by Databricks)" if sold else " (FDE + PM; partner contracted separately)"))
        es.cell(dt, 3, f"=C{rs+1}+C{rs+2}+C{rs+3}" if sold else f"=C{rs+1}+C{rs+2}")
        es.cell(dt, 4, f"=D{rs+1}+D{rs+2}+D{rs+3}" if sold else f"=D{rs+1}+D{rs+2}")
        es.cell(dt + 1, 1, "Programme effort (FDE + PM + Partner)"); es.cell(dt + 1, 3, f"=C{rs+1}+C{rs+2}+C{rs+3}")
        style_body(es, rs + 1, rs + 3, 1, 4)
        style_body(es, dt, dt + 1, 1, 4, bold=True)
        sum_end = dt + 1
    else:
        es.cell(rs + 3, 1, "Total"); es.cell(rs + 3, 3, f"=C{rs+1}+C{rs+2}"); es.cell(rs + 3, 4, f"=D{rs+1}+D{rs+2}")
        style_body(es, rs + 1, rs + 2, 1, 4)
        style_body(es, rs + 3, rs + 3, 1, 4, bold=True)
        sum_end = rs + 3
    if styled:
        for rr in range(rs + 1, sum_end + 1):
            es.cell(rr, 2).number_format = money; es.cell(rr, 3).number_format = hrs_fmt; es.cell(rr, 4).number_format = money
    if m.get("conditional_rows"):
        cr = sum_end + 2
        es.cell(cr, 1, "Conditional scope — excluded from the totals above; added only by written approval (change control)")
        if styled: es.cell(cr, 1).font = Font(bold=True, color=P["title"])
        chs = ["Activity", "Trigger", "Indicative FDE hours", "Deliverables", "Trace"]
        for c, h in enumerate(chs, 1):
            es.cell(cr + 1, c, h)
        style_header(es, cr + 1, 1, len(chs))
        for j, c in enumerate(m["conditional_rows"], 2):
            es.cell(cr + j, 1, c["activity"]); es.cell(cr + j, 2, c["trigger"]); es.cell(cr + j, 3, c["hours"])
            es.cell(cr + j, 4, c.get("deliverable", "")); es.cell(cr + j, 5, c.get("trace", ""))
        style_body(es, cr + 2, cr + 1 + len(m["conditional_rows"]), 1, len(chs))
        if styled:
            for j in range(len(m["conditional_rows"])):
                es.cell(cr + 2 + j, 3).fill = fill("warn")
    es.freeze_panes = f"E{H+1}"
    for h, wdt in {"Sno": 5, "Workstream": 20, "Phases": 15, "Activities/tasks": 34, "Sub-activities": 55, "Deliverables": 45,
                   "Effort": 11, "Resource": 9, "Ownership": 12, "Hands-on by": 13, "Trace": 14, "Hours": 8, "Rate": 10, "Cost": 12}.items():
        es.column_dimensions[L(ci[h])].width = wdt
    for k in range(nweeks):
        es.column_dimensions[L(wk0 + k)].width = 7
    setup(es, landscape=True, header_rows=f"{H}:{H}")

    # ---- Tab 3: Gantt Chart (v3.6: every cell links to Estimation, so it can never drift)
    gs = wb.create_sheet("Gantt Chart")
    pace, nf = meta.get("pace_hpw"), meta.get("fde_count", 1)
    gs.cell(1, 1, f"{meta['customer']} — Databricks FDE {kind} : {t['weeks']}-Week Gantt (tied to Estimation)")
    gs.cell(2, 1, f"FDE {t['fde_hours']} h incl. buffer; pace {pace if pace else '?'} h/week × {nf} FDE; PM {t['pm_hours']} h; "
            + (f"Partner {t.get('partner_hours', 0)} h hands-on (not FDE; outside FDE capacity); " if hp else "") + f"funding: {meta.get('funding','[funding]')}")
    gs.merge_cells(start_row=2, start_column=1, end_row=2, end_column=nweeks + 4)
    if styled:
        gs.cell(1, 1).font = Font(bold=True, size=14, color=P["title"]); gs.cell(2, 1).font = Font(italic=True, size=9, color="536773")
    gh = 3
    for c, h in enumerate(["Activities/tasks", "Role", "Effort"] + [f"W{i+1}" for i in range(nweeks)] + ["Total"], 1):
        gs.cell(gh, c, h)
    style_header(gs, gh, 1, nweeks + 4)
    g0 = 4
    for i, r in enumerate(rows):
        rr, er = gh + 1 + i, first + i
        gs.cell(rr, 1, f"=Estimation!{L(ci['Activities/tasks'])}{er}")
        gs.cell(rr, 2, f"=Estimation!{L(ci['Resource'])}{er}")
        gs.cell(rr, 3, f"=Estimation!{L(ci['Effort'])}{er}")
        for k in range(nweeks):
            gs.cell(rr, g0 + k, f'=IF(Estimation!{L(wk0+k)}{er}="","",Estimation!{L(wk0+k)}{er})')
        gs.cell(rr, g0 + nweeks, f"=SUM({L(g0)}{rr}:{L(g0+nweeks-1)}{rr})")
    gl = gh + len(rows)
    style_body(gs, gh + 1, gl, 1, nweeks + 4, band=False)
    sums = [("FDE total (hrs)", "FDE"), ("PM total (hrs)", "PM")] + ([("Partner total (hrs, weekly)", "Partner")] if hp else []) + \
           [("Weekly programme total (hrs)" if hp else "Weekly total (hrs)", None)]
    for j, (lab, role) in enumerate(sums, 1):
        rr = gl + j
        gs.cell(rr, 1, lab)
        for k in range(nweeks + 1):
            cl = L(g0 + k)
            gs.cell(rr, g0 + k, f'=SUMIF($B${gh+1}:$B${gl},"{role}",{cl}{gh+1}:{cl}{gl})' if role else f"=SUM({cl}{gh+1}:{cl}{gl})")
    cap_r = gl + len(sums) + 1
    if pace:
        gs.cell(cap_r, 1, "FDE capacity (pace × FDEs)")
        gs.cell(cap_r + 1, 1, "FDE headroom (capacity − FDE total)")
        for k in range(nweeks):
            cl = L(g0 + k)
            gs.cell(cap_r, g0 + k, pace * nf)
            gs.cell(cap_r + 1, g0 + k, f"={cl}{cap_r}-{cl}{gl+1}")
        gs.cell(cap_r, g0 + nweeks, f"=SUM({L(g0)}{cap_r}:{L(g0+nweeks-1)}{cap_r})")
        gs.cell(cap_r + 1, g0 + nweeks, f"={L(g0+nweeks)}{cap_r}-{L(g0+nweeks)}{gl+1}")
    style_body(gs, gl + 1, gl + len(sums), 1, nweeks + 4, bold=True)
    if pace:
        style_body(gs, cap_r, cap_r + 1, 1, nweeks + 4, band=False)
    gs.column_dimensions["A"].width = 46; gs.column_dimensions["B"].width = 7; gs.column_dimensions["C"].width = 11
    for k in range(nweeks + 1):
        gs.column_dimensions[L(g0 + k)].width = 7
    if styled:  # bars and capacity flags follow edits (conditional formatting, not static fills)
        rng = f"{L(g0)}{gh+1}:{L(g0+nweeks-1)}{gl}"
        gs.conditional_formatting.add(rng, CellIsRule(operator="greaterThan", formula=["0"], fill=fill("bar")))
        if pace:
            gs.conditional_formatting.add(f"{L(g0)}{cap_r+1}:{L(g0+nweeks-1)}{cap_r+1}",
                                          CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", fgColor="FDE5E3"), font=Font(bold=True, color="9C0006")))
        for rr in range(gh + 1, cap_r + 2):
            for k in range(nweeks + 1):
                gs.cell(rr, g0 + k).alignment = Alignment(horizontal="center"); gs.cell(rr, g0 + k).number_format = hrs_fmt
    gs.freeze_panes = f"{L(g0)}{gh+1}"
    setup(gs, landscape=True, header_rows=f"{gh}:{gh}")

    # ---- Tab 4: Volumetric
    vs = wb.create_sheet("Volumetric")
    vs.cell(1, 1, f"Volumetric & {'Advisory-Sample' if kind == 'Advisory' else 'Delivery'} Reference")
    if styled: vs.cell(1, 1).font = Font(bold=True, size=14, color=P["title"])
    for c, h in enumerate(["#", "Dimension / Workload", "Volume (as-is, per source document)", "Sample reviewed / scope basis"], 1):
        vs.cell(3, c, h)
    style_header(vs, 3, 1, 4)
    vol = m.get("volumetric", [])
    for i, v in enumerate(vol, 1):
        vs.cell(3 + i, 1, i); vs.cell(3 + i, 2, v.get("dimension", "")); vs.cell(3 + i, 3, v.get("volume", "not stated")); vs.cell(3 + i, 4, v.get("basis", ""))
    style_body(vs, 4, 3 + len(vol), 1, 4)
    if styled:
        for i, v in enumerate(vol, 1):
            if str(v.get("volume", "not stated")).strip().lower() in ("not stated", "", "tbc"):
                vs.cell(3 + i, 3).fill = fill("warn")
    es_r = 5 + len(vol)
    for j, (k, v) in enumerate([("Customer", meta["customer"]), ("Partner", meta.get("partner", "None")),
                                 ("Archetype", meta.get("archetype", "")), ("Funding", meta.get("funding", ""))]):
        vs.cell(es_r + j, 2, k); vs.cell(es_r + j, 3, v)
    for col, wdt in zip("ABCD", (5, 34, 44, 44)):
        vs.column_dimensions[col].width = wdt
    setup(vs, landscape=True, header_rows="3:3")

    # ---- Tab 5: Pricing (rates in B2:B3 are the single source; Estimation links to them; reader reads rows 2-3)
    ps = wb.create_sheet("Pricing")
    for c, h in enumerate(["Role", "Rate card (per hour)", "Hours", "Cost"], 1):
        ps.cell(1, c, h)
    style_header(ps, 1, 1, 4)
    for j, role in enumerate(["FDE", "PM"], 2):
        ps.cell(j, 1, role)
        ps.cell(j, 2, rates.get(role) if india else "[regional rate card needed]")
        ps.cell(j, 3, f"=Estimation!C{rs + j - 1}")
        ps.cell(j, 4, f"=IFERROR(B{j}*C{j},0)")
    TR = PRICING_TOTAL_ROW(m)
    if hp:  # v3.9 Partner row (B4 is the single partner rate; null -> "[partner rate]")
        pr = rates.get("Partner")
        ps.cell(4, 1, "Partner — " + ", ".join(partner_roles(m)) + (" (sold by Databricks)" if sold else " (contracted by partner — not in Databricks fee)"))
        ps.cell(4, 2, pr if isinstance(pr, (int, float)) else "[partner rate]")
        ps.cell(4, 3, f"=Estimation!C{rs + 3}")
        ps.cell(4, 4, f"=IFERROR(B4*C4,0)")
        ps.cell(5, 1, "Databricks total" + (" (incl. partner)" if sold else " (FDE + PM)"))
        ps.cell(5, 3, "=C2+C3+C4" if sold else "=C2+C3"); ps.cell(5, 4, "=D2+D3+D4" if sold else "=D2+D3")
        ps.cell(6, 1, "Programme effort (FDE + PM + Partner)"); ps.cell(6, 3, "=C2+C3+C4")
        nxt = 7
    else:
        ps.cell(4, 1, "Total"); ps.cell(4, 3, "=C2+C3"); ps.cell(4, 4, "=D2+D3")
        nxt = 5
    if m.get("budget"):
        ps.cell(nxt, 1, "Budget"); ps.cell(nxt, 4, m["budget"])
        ps.cell(nxt + 1, 1, "Headroom"); ps.cell(nxt + 1, 4, f"=D{nxt}-D{TR}")
        nxt += 2
    style_body(ps, 2, nxt - 1, 1, 4, band=False)
    if styled:
        for rr in range(2, nxt):
            ps.cell(rr, 2).number_format = money; ps.cell(rr, 3).number_format = hrs_fmt; ps.cell(rr, 4).number_format = money
        for rr in ((2, 3, 4) if hp else (2, 3)):
            ps.cell(rr, 2).fill = fill("input")
        if hp:
            ps.cell(4, 1).fill = fill("partner")
        for c in range(1, 5):
            for rr in ((TR, TR + 1) if hp else (TR,)):
                ps.cell(rr, c).font = Font(bold=True, size=11, color=P["title"]); ps.cell(rr, c).fill = fill("calc")
        if m.get("budget"):
            ps.conditional_formatting.add(f"D{nxt - 1}", CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", fgColor="FDE5E3")))
    ps.cell(nxt + 1, 1, m.get("rate_source", "Rates: FDE & Enablement Services Offerings - Rates & Pricing, India tier (pricing/rate-card-india.md)"))
    if styled: ps.cell(nxt + 1, 1).font = Font(italic=True, size=9, color="536773")
    if m.get("scenarios"):  # optional compact scenario comparison; read_estimates_xlsx.py only reads Pricing rows 2-3
        s0 = nxt + 3
        ps.cell(s0, 1, "Scenario comparison (Option B drives this workbook)")
        if styled: ps.cell(s0, 1).font = Font(bold=True, color=P["title"])
        sh = ["Option", "Label", "Scope", "FDE hours", "PM hours", "Weeks", "Estimated cost", "Key trade-offs"]
        for c, h in enumerate(sh, 1):
            ps.cell(s0 + 1, c, h)
        style_header(ps, s0 + 1, 1, len(sh))
        for j, s in enumerate(m["scenarios"], 2):
            vals = [s.get("name"), s.get("label"), s.get("scope_summary"), s.get("fde_hours"), s.get("pm_hours"), s.get("weeks"),
                    s.get("estimated_cost") if india else "[regional rate card needed]", s.get("key_tradeoffs")]
            for c, v in enumerate(vals, 1):
                ps.cell(s0 + j, c, v)
            if styled:
                ps.cell(s0 + j, 7).number_format = money
        style_body(ps, s0 + 2, s0 + 1 + len(m["scenarios"]), 1, len(sh))
        for col, wdt in zip("EFGH", (10, 8, 14, 40)):
            ps.column_dimensions[col].width = wdt
    for col, wdt in zip("ABCD", (24, 22, 10, 14)):
        ps.column_dimensions[col].width = wdt
    setup(ps, landscape=True)

    # ---- hidden _meta tab (round-trip support for read_estimates_xlsx.py)
    mt = wb.create_sheet("_meta")
    payload = {k: m[k] for k in META_KEYS if k in m}
    payload["row_tags"] = [[r["activity"], r["scenarios"]] for r in rows if r.get("scenarios")]
    payload["layout_version"] = LAYOUT_VERSION if has_partner(m) else "3.6"  # 3.7 only adds Partner rows; without them the 3.6 layout is kept
    prs = [[r["activity"], r.get("partner_role"), r.get("sold_by", "partner"), r.get("effort")] for r in rows if r.get("resource") == "Partner"]
    if prs:  # v3.9 round trip: partner_role / sold_by / original effort per Partner row (matched by activity)
        payload["partner_rows"] = prs
    if "Partner" in rates:
        payload["partner_rate"] = rates.get("Partner")
    if 'adaptive' in m:
        # Private research stays in the private source, never inside the customer workbook.
        payload['meta']={k:v for k,v in m['meta'].items() if k in ('customer','use_case','version','revision','archetype','region','fde_count','delivery','mode','pace_hpw','partner','delivery_model','partner_sold_by_databricks','platform_ready','packs','funding')}
        payload.pop('sow',None)
        if len(json.dumps(payload, ensure_ascii=False).encode('utf-16-le'))>65534:raise ValueError('Metadata exceeds Excel limit')
    mt.cell(1, 1, json.dumps(payload, ensure_ascii=False))
    mt.sheet_state = "hidden"
    try:
        from openpyxl.workbook.properties import CalcProperties
        wb.calculation = CalcProperties(fullCalcOnLoad=True)
    except Exception:
        pass
    wb.active = 0
    import adaptive as rc2
    if 'adaptive' in m:
        rc2.attach(wb,m)
    rc2.compact(wb)
    wb.save(out_path)


def self_check(m, out_path):
    from openpyxl import load_workbook
    wb = out_path if hasattr(out_path, "sheetnames") else load_workbook(out_path)
    want = ["Overview", "Assumptions & OOS", "Estimation", "Gantt Chart", "Volumetric", "Pricing"]
    problems = [f"missing tab {t}" for t in want if t not in wb.sheetnames]
    es = wb["Estimation"]
    n = sum(1 for r in range(4, 4 + len(m["rows"])) if es.cell(r, 4).value)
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
