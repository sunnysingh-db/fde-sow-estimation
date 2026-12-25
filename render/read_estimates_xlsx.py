"""Rebuild estimate.json from an Estimates workbook (.xlsx) — the workbook is the system of record (SKILL.md 14.1).

Usage:  python read_estimates_xlsx.py "<...>_FDE_Estimates_v<N>.xlsx" estimate.json
        python read_estimates_xlsx.py --values tabs.json estimate.json
        (tabs.json = {"<tab name>": [[row values...], ...]} or {"<tab name>": {"values": [[...]]}} as returned by the
         Google Drive google_file_read tool for a Drive link: tabs Estimation, Assumptions & OOS, Volumetric, Pricing, _meta)
Reads the visible tabs (Estimation rows and weekly hours, Assumptions & OOS, Volumetric, Pricing rates) as the user
left them, plus the hidden "_meta" tab written by build_estimates_xlsx.py (meta, sow, objective, deliverables...).
Edited rows, hours, assumptions and exclusions win over _meta. Needs openpyxl for .xlsx input only.
v3.9: reads Partner rows (Resource = Partner; '<role> (partner) — ' prefix in Sub-activities) and the Pricing Partner rate;
layouts 3.5, 3.6 and 3.7 are all read by header name.
Prints a JSON report with totals so they can be checked against SQL before rendering the SOW.
"""
import json, re, sys


def _txt(v):
    return "" if v is None else str(v).strip()


def _num(v):
    if v in (None, ""):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    return float(str(v).replace(",", "").strip())


class _Cell:
    def __init__(self, v):
        self.value = v


class _Sheet:
    """Minimal openpyxl-like view over a 2-D list of values (1-based cell access)."""
    def __init__(self, values):
        self.v = values or []
        self.max_row = len(self.v)
        self.max_column = max((len(r) for r in self.v), default=0)

    def cell(self, r, c):
        try:
            return _Cell(self.v[r - 1][c - 1])
        except (IndexError, TypeError):
            return _Cell(None)


class _Book:
    def __init__(self, tabs):
        self.tabs = {k: _Sheet(v) for k, v in tabs.items()}
        self.sheetnames = list(self.tabs)

    def __getitem__(self, k):
        return self.tabs[k]


def read(path, values=None):
    if values is not None:
        wb = _Book(values)
    else:
        from openpyxl import load_workbook
        wb = path if hasattr(path, "sheetnames") else load_workbook(path, data_only=False)
    m = {}
    if "_meta" in wb.sheetnames:
        try:
            m.update(json.loads(wb["_meta"].cell(1, 1).value or "{}"))
        except Exception:
            pass
    warnings = []
    # Estimation
    es = wb["Estimation"]
    hdr_row = None
    for r in range(1, 6):
        if _txt(es.cell(r, 1).value) == "Sno":
            hdr_row = r; break
    if hdr_row is None:
        raise ValueError("Estimation header row (Sno) not found")
    heads = [_txt(es.cell(hdr_row, c).value) for c in range(1, es.max_column + 1)]
    col = {h: i + 1 for i, h in enumerate(heads) if h}
    week_cols = [col[h] for h in heads if h.startswith("Week ")]
    rows = []
    r = hdr_row + 1
    while r <= es.max_row:
        act = _txt(es.cell(r, col["Activities/tasks"]).value)
        if act == "Totals" or (not act and not _txt(es.cell(r, col["Workstream"]).value)):
            break
        weeks = []
        for c in week_cols:
            v = es.cell(r, c).value
            try:
                weeks.append(_num(v))
            except (TypeError, ValueError):
                weeks.append(0.0); warnings.append(f"row {r}: non-numeric week value '{v}' read as 0")
        weeks = [int(w) if float(w).is_integer() else w for w in weeks]
        rows.append({
            "workstream": _txt(es.cell(r, col["Workstream"]).value),
            "phase": _txt(es.cell(r, col["Phases"]).value),
            "activity": act,
            "sub_activities": _txt(es.cell(r, col["Sub-activities"]).value),
            "deliverable": _txt(es.cell(r, col["Deliverables"]).value),
            "effort": _txt(es.cell(r, col["Effort"]).value),
            "resource": _txt(es.cell(r, col["Resource"]).value),
            "ownership": _txt(es.cell(r, col.get("Ownership", 0)).value) if col.get("Ownership") else "Databricks",
            "trace": _txt(es.cell(r, col["Trace"]).value) if col.get("Trace") else "",
            **({"hands_on_by": _txt(es.cell(r, col["Hands-on by"]).value)} if col.get("Hands-on by") and _txt(es.cell(r, col["Hands-on by"]).value) else {}),
            "weeks": weeks})
        r += 1
    tags = {a: s for a, s in (m.pop("row_tags", None) or [])}  # scenario tags saved in _meta, matched by activity
    for row in rows:
        if row["activity"] in tags:
            row["scenarios"] = tags[row["activity"]]
    # v3.9 Partner rows: Sub-activities carry '<role> (partner) — ' (the workbook wins); _meta restores sold_by and the original effort
    pmeta = {a: (role, sold, eff) for a, role, sold, eff in (m.pop("partner_rows", None) or [])}
    for row in rows:
        if row["resource"] != "Partner":
            continue
        role, sold, eff = pmeta.get(row["activity"], (None, "partner", None))
        sub = row["sub_activities"]
        mt = re.match(r"^(.*?)\s*\(partner\)\s+—\s+(.*)$", sub, re.S)
        if mt:
            cell_role, row["sub_activities"] = mt.group(1).strip(), mt.group(2).strip()
            if not role or role.strip().lower().removesuffix("(partner)").strip() != cell_role.lower():
                role = cell_role
        if role:
            row["partner_role"] = role
        row["sold_by"] = sold or "partner"
        if eff and row["effort"] == "Hands-on" and eff != "Conditional":
            row["effort"] = eff
        if row.get("ownership") == "Partner" and pmeta:
            row.pop("ownership")  # default written by the builder for Partner rows
    m["rows"] = rows
    # Assumptions & OOS
    ao = wb["Assumptions & OOS"]
    asm, oos = [], []
    rr = 2
    while rr <= ao.max_row:
        first = _txt(ao.cell(rr, 1).value)
        if first in ("Engagement Objective", "Disclaimer"):
            if first == "Engagement Objective" and _txt(ao.cell(rr, 2).value): m["objective"] = _txt(ao.cell(rr, 2).value)
            if first == "Disclaimer" and _txt(ao.cell(rr, 2).value): m["disclaimer"] = _txt(ao.cell(rr, 2).value)
        else:
            if _txt(ao.cell(rr, 2).value): asm.append(_txt(ao.cell(rr, 2).value))
            if _txt(ao.cell(rr, 4).value): oos.append(_txt(ao.cell(rr, 4).value))
        rr += 1
    m["assumptions"], m["out_of_scope"] = asm, oos
    # Volumetric
    if "Volumetric" in wb.sheetnames:
        vs = wb["Volumetric"]; vol = []
        for rr in range(4, vs.max_row + 1):
            first = vs.cell(rr, 1).value
            try:
                ok = first not in (None, "") and float(str(first)).is_integer()
            except ValueError:
                ok = False
            if ok:
                vol.append({"dimension": _txt(vs.cell(rr, 2).value), "volume": _txt(vs.cell(rr, 3).value), "basis": _txt(vs.cell(rr, 4).value)})
        m["volumetric"] = vol
    # Pricing rates
    if "Pricing" in wb.sheetnames:
        ps = wb["Pricing"]; rates = {}
        prate = m.pop("partner_rate", "__absent__")
        for rr in range(2, 5):
            role, rate = _txt(ps.cell(rr, 1).value), ps.cell(rr, 2).value
            try:
                if role in ("FDE", "PM") and rate not in (None, ""):
                    rates[role] = _num(rate)
                elif role.startswith("Partner"):  # v3.9 Partner rate row (row 4); '[partner rate]' = null
                    rates["Partner"] = None if isinstance(rate, str) and rate.strip().startswith("[") else (_num(rate) if rate not in (None, "") else None)
            except ValueError:
                pass
        if "Partner" not in rates and prate != "__absent__":
            rates["Partner"] = prate
        if rates: m["rates"] = rates
    m.pop("layout_version", None)  # 3.6 / 3.7 marker; 3.5 workbooks have none (all layouts are read by header name)
    m.setdefault("meta", {})
    if not m.get("deliverables"):
        m["deliverables"] = [x["deliverable"] for x in rows if x["deliverable"] and x["effort"] != "Buffer" and x["resource"] == "FDE"]
    if values is None:
        from adaptive import restore
        restore(wb,m)
    return m, warnings


def main(xlsx_path, out_json, values_path=None):
    values = None
    if values_path:
        with open(values_path, encoding="utf-8") as f:
            values = json.load(f)
        values = {k: (v.get("values") if isinstance(v, dict) else v) for k, v in values.items()}
    m, warnings = read(xlsx_path, values)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2, ensure_ascii=False)
    fde = sum(sum(r["weeks"]) for r in m["rows"] if r["resource"] == "FDE")
    pm = sum(sum(r["weeks"]) for r in m["rows"] if r["resource"] == "PM")
    partner = sum(sum(r["weeks"]) for r in m["rows"] if r["resource"] == "Partner")
    print(json.dumps({"status": "ok", "file": out_json, "rows": len(m["rows"]), "fde_hours": fde, "pm_hours": pm,
                      **({"partner_hours": partner} if partner else {}),
                      "has_meta": bool(m.get("meta")), "warnings": warnings}, indent=2))
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "--values":
        sys.exit(main(None, sys.argv[3], values_path=sys.argv[2]))
    sys.exit(main(sys.argv[1], sys.argv[2]))
