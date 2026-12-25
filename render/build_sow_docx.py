"""Render the formal SOW (.docx) from estimate.json, in the Databricks standard structure (templates/sow-template.md).

Usage:  python build_sow_docx.py estimate.json "<Customer>_<Use_case>_Statement_of_Work_v<N>.docx"
Needs:  python-docx (auto-installs if missing; falls back to a Markdown .md SOW) and matplotlib for the
        roadmap visual (skipped with a note if unavailable). Do not edit per run — fill the JSON.
Header uses the official Databricks logo (downloaded once, cached as databricks_logo.png; text fallback offline).
Prints a JSON report: status ok | check_failed | invalid | fallback_markdown, totals, visual, logo and problems.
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
    partner = sum(row_hours(r) for r in rows if r["resource"] == "Partner")
    nweeks = len(rows[0]["weeks"])
    last = 0
    for wk in range(nweeks):
        if any((r["weeks"][wk] or 0) > 0 for r in rows):
            last = wk + 1
    rates = m.get("rates", {})
    india = str(m.get("meta", {}).get("region", "india")).lower() == "india"
    cost = (fde * float(rates.get("FDE", 0) or 0) + pm * float(rates.get("PM", 0) or 0)) if india else None
    sold = bool(m.get("meta", {}).get("partner_sold_by_databricks"))
    if cost is not None and sold and partner and isinstance(rates.get("Partner"), (int, float)):
        cost += partner * float(rates["Partner"])
    out = {"fde_hours": round(fde, 2), "pm_hours": round(pm, 2),
           "total_hours": round(fde + pm, 2), "weeks": last, "cost": round(cost, 2) if cost is not None else None}
    if partner:  # v3.9 keys only when Partner rows exist
        out.update({"partner_hours": round(partner, 2), "partner_sold_by_databricks": sold,
                    "databricks_total_hours": round(fde + pm + (partner if sold else 0), 2),
                    "programme_hours": round(fde + pm + partner, 2)})
    return out


def _partner_label(r):
    role = str(r.get("partner_role") or "Partner engineer").strip()
    return role if role.lower().endswith("(partner)") else f"{role} (partner)"


def _partner_roles(rows):
    """[(label, hours)] per distinct partner role, in row order (v3.9)."""
    out = {}
    for r in rows:
        if r.get("resource") == "Partner":
            out[_partner_label(r)] = out.get(_partner_label(r), 0) + row_hours(r)
    return list(out.items())


# ---------------------------------------------------------------- SOW DOCX renderer
import os, sys

STD_OOS = ["Any task not explicitly mentioned in the Scope of Services.",
           "Configuration and integration of non-Databricks products and systems.",
           "Workspace management, infrastructure and network provisioning.",
           "Data validation on downstream applications.",
           "Product fixes for platform limitations; workarounds only.",
           "Platform consumption costs."]
STD_ASM = ["Customer will provide access to environments, data and artifacts by Week 1.",
           "Customer will provide SMEs and domain experts on demand.",
           "Customer team deploys all artifacts to production environments."]


def _week_groups(n):
    if n <= 12:
        return [(i, i) for i in range(n)]
    return [(i, min(i + 3, n - 1)) for i in range(0, n, 4)]


def sections(m):
    """Return the SOW as an ordered list of (kind, payload). Shared by docx and markdown output."""
    meta, rows, sow = m["meta"], m["rows"], m.get("sow", {})
    t = totals(m)
    india = meta.get("region", "india").lower() == "india"
    rates = m.get("rates", {})
    cust = sow.get("legal_entity") or meta["customer"]
    num = sow.get("number", "[001]")
    out = []
    out.append(("title", f"STATEMENT OF WORK No. {num}"))
    out.append(("p", f'This Statement of Work Number {num} (the "SOW") describes professional services to be performed by Databricks, Inc. ("Databricks") for {cust} ("Customer") under the Order to which it is attached. This SOW may not be modified or amended except in writing signed by a duly authorized representative of each party.'))
    out.append(("h", 'Project Name (the "Project")'))
    out.append(("p", f"{meta['customer']} - {meta['use_case']}"))
    out.append(("h", "Duration of the Project"))
    out.append(("p", f"The total project duration is estimated at {sow.get('duration_text') or str(t['weeks']) + ' weeks'}."))
    if m.get("background") or m.get("objective"):
        out.append(("h", "Background and Objective"))
        if m.get("background"): out.append(("p", "Background: " + m["background"]))
        if m.get("objective"): out.append(("p", "Objective: " + m["objective"]))
    out.append(("h", "Service Description"))
    pat = sow.get("service_pattern", "TM")
    if pat == "advisory":
        ws = sorted({r["workstream"] for r in rows if r["effort"] != "Buffer" and r["resource"] == "FDE"})
        out.append(("p", "The Databricks Forward Deployed Engineer (FDE) will provide technical advisory and delivery guidance on the following focus areas: " + "; ".join(ws) + "."))
    else:
        out.append(("p", "This is a Time and Material services engagement for Databricks to perform the tasks highlighted in the Scope of Services section of this document with best efforts."))
    out.append(("h", "Scope of Services"))
    per_row = sow.get("detail_hours", True)
    head = ["Workstream / Phase", "Activities/tasks", "Sub-activities", "Deliverables"] + (["Hours"] if per_row else [])
    body = []
    for r in rows:
        sub_ = f"{_partner_label(r)} — {r['sub_activities']}" if r["resource"] == "Partner" else r["sub_activities"]
        line = [f"{r['workstream']} / {r['phase']}", r["activity"], sub_, r["deliverable"]]
        if per_row: line.append(f"{row_hours(r):g} ({r['resource']})")
        body.append(line)
    ptxt = f" · Partner {t['partner_hours']:g}" if t.get("partner_hours") else ""
    tot = ["Total", "", "", ""] + ([f"FDE {t['fde_hours']:g} · PM {t['pm_hours']:g}{ptxt}"] if per_row else [])
    out.append(("table", {"head": head, "rows": body, "total": tot}))
    if not per_row:
        out.append(("p", f"Total effort: FDE {t['fde_hours']:g} hours; PM {t['pm_hours']:g} hours"
                    + (f"; Partner hands-on {t['partner_hours']:g} hours (not FDE hours)." if ptxt else ".")))
    if m.get("conditional_rows"):
        out.append(("h", "Conditional activities (subject to trigger)"))
        out.append(("table", {"head": ["Activity", "Trigger", "Indicative FDE hours"],
                              "rows": [[c["activity"], c["trigger"], f"{c['hours']:g}"] for c in m["conditional_rows"]], "total": None}))
    out.append(("h", "Deliverables"))
    out.append(("bullets", m.get("deliverables", [])))
    out.append(("h", "Timelines"))
    n = len(rows[0]["weeks"])
    groups = _week_groups(n)
    gh = ["Task", "Resources"] + [f"W{a+1}" if a == b else f"Wk {a+1}–{b+1}" for a, b in groups]
    grows = []
    for r in rows:
        grows.append([r["activity"], r["resource"]] + [f"{sum(r['weeks'][a:b+1]):g}" if sum(r['weeks'][a:b+1]) else "" for a, b in groups])
    out.append(("gantt", {"head": gh, "rows": grows}))
    out.append(("note", "The Gantt is indicative; weekly allocation may shift by mutual agreement within total hours."))
    if sow.get("gantt_visual", True):
        out.append(("figure", "Figure 1 — Delivery roadmap and weekly effort (visual summary of the Timelines table above; the table governs)."))
    out.append(("h", "Databricks Resources"))
    res = [["Forward Deployed Engineer (FDE)", "Architecture, solutioning, delivery guidance and build support", str(meta.get("fde_count", 1)), f"{t['fde_hours']:g}"]]
    if t["pm_hours"]:
        res.append(["Databricks Project Manager / TPM", "Coordination, tracking of hours, risks and escalations", "1", f"{t['pm_hours']:g}"])
    sold = bool(t.get("partner_sold_by_databricks"))
    proles = _partner_roles(rows)
    if sold:  # v3.9: partner hours sold by Databricks appear as their own resource line, never as FDE hours
        for lab, hrs in proles:
            res.append([f"{lab.removesuffix(' (partner)')} (partner resources under FDE direction)",
                        "Hands-on build under FDE direction and review", "[n]", f"{hrs:g}"])
    n_res = int(meta.get('fde_count', 1)) + (1 if t['pm_hours'] else 0)
    out.append(("table", {"head": ["Profile", "Role", "No. of Resources", "Available Hours"], "rows": res,
                          "total": ["Total Resources", "", str(n_res) + (" + partner" if sold and proles else ""),
                                    f"{t.get('databricks_total_hours', t['total_hours']):g}"]}))
    out.append(("h", "Assumptions"))
    asm = list(m.get("assumptions", []))
    for s in STD_ASM:
        if s not in asm: asm.append(s)
    if meta.get("delivery", "remote") == "remote" and not any("remote" in a.lower() for a in asm):
        asm.append("The work will be delivered remotely.")
    out.append(("bullets", asm))
    out.append(("h", "Out of Scope"))
    oos = list(m.get("out_of_scope", []))
    for s in STD_OOS:
        if s not in oos: oos.append(s)
    out.append(("bullets", oos))
    out.append(("h", "Description of Databricks and Customer Responsibilities & Prerequisites"))
    out.append(("sub", "Pre-Requisites:"))
    out.append(("bullets", m.get("prerequisites") or ["Databricks workspace deployed with access for Databricks personnel.", "Cloud storage provisioned and source connectivity configured.", "Code artifacts in scope made available."]))
    out.append(("sub", "Databricks to provide:"))
    out.append(("bullets", m.get("databricks_provides") or ["Forward Deployed Engineer and, as needed, other Databricks SMEs.", "Engagement of Databricks engineering or product teams for technical blockers."]))
    cp = list(m.get("customer_provides") or ["Technical, business and domain experts on demand.", "A Customer project lead and executive sponsorship.", "Access to environment, data and artifacts."])
    if t.get("partner_hours") and not sold:  # v3.9: partner effort named, outside the Databricks fee
        pn = meta.get("partner") if str(meta.get("partner", "")).lower() not in ("", "none", "n/a") else "The partner"
        cp.append(f"{pn} provides {t['partner_hours']:g} hours of hands-on build effort ({', '.join(l for l, _ in proles)}) "
                  "under Databricks FDE direction and review; these hours are contracted by the partner and are outside the Databricks fee.")
    out.append(("sub", "Customer / Partner to provide:" if t.get("partner_hours") and not sold else "Customer to provide:"))
    out.append(("bullets", cp))
    out.append(("h", "Fees and Expenses"))
    def money(x): return f"{x:,.2f}"
    if india:
        fr = [["FDE", money(float(rates.get("FDE", 0))), f"{t['fde_hours']:g}", money(t['fde_hours'] * float(rates.get('FDE', 0)))]]
        if t["pm_hours"]:
            fr.append(["PM", money(float(rates.get("PM", 0))), f"{t['pm_hours']:g}", money(t['pm_hours'] * float(rates.get('PM', 0)))])
        if sold and t.get("partner_hours"):
            pr = rates.get("Partner")
            prt = isinstance(pr, (int, float))
            fr.append(["Partner (sold by Databricks)", money(float(pr)) if prt else "[partner rate]", f"{t['partner_hours']:g}",
                       money(t["partner_hours"] * float(pr)) if prt else "[tbd]"])
        ftot = ["Total", "", f"{t.get('databricks_total_hours', t['total_hours']):g}", money(t["cost"])]
    else:
        fr = [["FDE", "[regional rate card needed]", f"{t['fde_hours']:g}", "[tbd]"]]
        if t["pm_hours"]: fr.append(["PM", "[regional rate card needed]", f"{t['pm_hours']:g}", "[tbd]"])
        if sold and t.get("partner_hours"): fr.append(["Partner (sold by Databricks)", "[partner rate]", f"{t['partner_hours']:g}", "[tbd]"])
        ftot = ["Total", "", f"{t.get('databricks_total_hours', t['total_hours']):g}", "[tbd]"]
    out.append(("table", {"head": ["Role", "Rate (per hour, USD)", "Hours", "Fees (USD)"], "rows": fr, "total": ftot}))
    out.append(("p", sow.get("fees_sentence") or "Fees are invoiced as per the Order. If further complexities or new requirements are uncovered, the Change Control Process applies. Travel and living expenses, if on-site work is requested, are reimbursed at actuals as per Customer policy."))
    if 'adaptive' in m:
        from adaptive import summary
        out.insert(1,('p',summary(m)))
        out.insert(1,('note','WORKING DRAFT — NOT FOR SIGNATURE'))
        out.append(('h','Component scope and acceptance'))
        for r in rows:
            t=m['adaptive']['tasks'][r['activity'].split(' · ')[0]]
            if not t.get('control'):
                out.append(('p',f"{r['activity']} | {t['feature']} | {t['qty']} × {t['unit']} | {r['resource']} | {t['hours']} h | {r['deliverable']}"))
    out.append(("signature", cust))
    return out

# ---------------------------------------------------------------- Consulting-grade Gantt visual (matplotlib, deterministic)
PALETTE = {"Hands-on": "#1B3139", "Advisory": "#00A972", "Conditional": "#8BCAE7", "Buffer": "#B9C3C7", "PM": "#FFAB00", "Partner": "#7BC47F",
           "accent": "#FF3621", "ink": "#1B3139", "muted": "#6B7A80", "band": "#F4F6F7", "grid": "#E3E8EA"}


def _runs(weeks):
    """Contiguous runs of non-zero weeks -> [(start, end_inclusive, hours)]."""
    out, s = [], None
    for i, h in enumerate(weeks + [0]):
        if h and s is None:
            s = i
        elif not h and s is not None:
            out.append((s, i - 1, sum(weeks[s:i]))); s = None
    return out


def gantt_png(m, path, dpi=200):
    """Render an infographic-style roadmap of the Gantt table. Every number comes from the JSON."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Patch
    from matplotlib.lines import Line2D

    meta, rows = m["meta"], m["rows"]
    t = totals(m)
    n = len(rows[0]["weeks"])
    pace = min(float(meta.get("pace_hpw") or 40), 40.0)
    fdes = float(meta.get("fde_count") or 1)
    H = len(rows)
    fig_h = 2.2 + 0.46 * H + 1.9
    fig = plt.figure(figsize=(11, fig_h), dpi=dpi)
    gs = fig.add_gridspec(2, 1, height_ratios=[0.46 * H + 0.6, 1.6], hspace=0.35,
                          left=0.38, right=0.97, top=1 - 1.35 / fig_h, bottom=0.95 / fig_h)
    ax = fig.add_subplot(gs[0]); ax2 = fig.add_subplot(gs[1], sharex=ax)
    plt.rcParams["font.family"] = "DejaVu Sans"

    # header
    fig.text(0.03, 1 - 0.38 / fig_h, f"Delivery roadmap — {t['weeks']} weeks", fontsize=17, fontweight="bold", color=PALETTE["ink"])
    sub = f"{meta['customer']} · {meta['use_case']}   |   FDE {t['fde_hours']:g} h (incl. buffer) · PM {t['pm_hours']:g} h · pace {pace:g} h/week × {fdes:g} FDE"
    fig.text(0.03, 1 - 0.72 / fig_h, sub, fontsize=9.5, color=PALETTE["muted"])
    fig.add_artist(Line2D([0.03, 0.97], [1 - 0.92 / fig_h] * 2, color=PALETTE["accent"], lw=2.2, transform=fig.transFigure))

    # workstream bands
    ws_order, ws_rows = [], {}
    for i, r in enumerate(rows):
        if r["workstream"] not in ws_rows:
            ws_order.append(r["workstream"]); ws_rows[r["workstream"]] = []
        ws_rows[r["workstream"]].append(i)
    for k, wsn in enumerate(ws_order):
        idx = ws_rows[wsn]
        if k % 2 == 0:
            ax.axhspan(min(idx) - 0.5, max(idx) + 0.5, color=PALETTE["band"], zorder=0, lw=0)
        import textwrap as _tw
        ax.annotate("\n".join(_tw.wrap(wsn.upper(), 16)), xy=(0.02, (min(idx) + max(idx)) / 2), xycoords=("figure fraction", "data"),
                    ha="left", va="center", fontsize=7.5, fontweight="bold", color=PALETTE["accent"])
    # bars
    for i, r in enumerate(rows):
        colr = PALETTE["PM"] if r["resource"] == "PM" else (PALETTE["Partner"] if r["resource"] == "Partner" else PALETTE.get(r["effort"], PALETTE["Hands-on"]))
        for s, e, hrs in _runs(r["weeks"]):
            x0, wdt = s + 0.08, (e - s + 1) - 0.16
            box = FancyBboxPatch((x0, i - 0.30), wdt, 0.60, boxstyle="round,pad=0,rounding_size=0.18",
                                 fc=colr, ec="none", zorder=3,
                                 hatch="////" if r["effort"] == "Buffer" else None)
            if r["effort"] == "Conditional":
                box.set_linestyle("--"); box.set_edgecolor(PALETTE["ink"]); box.set_linewidth(1)
            ax.add_patch(box)
            label = f"{hrs:g} h"
            light = r["effort"] in ("Buffer", "Conditional") or r["resource"] in ("PM", "Partner")
            if wdt >= 0.9:
                ax.text(x0 + wdt / 2, i, label, ha="center", va="center", fontsize=8, fontweight="bold",
                        color=PALETTE["ink"] if light else "white", zorder=4)
            else:
                ax.text(x0 + wdt + 0.08, i, label, ha="left", va="center", fontsize=7.5, color=PALETTE["ink"], zorder=4)
    # milestones: end of each delivery workstream
    for wsn in ws_order:
        idx = [i for i in ws_rows[wsn] if rows[i]["effort"] != "Buffer" and rows[i]["resource"] == "FDE"]
        if not idx:
            continue
        last = max(max((w for w, h in enumerate(rows[i]["weeks"]) if h), default=-1) for i in idx)
        if last < 0:
            continue
        yi = max(idx)
        ax.scatter([last + 1], [yi], marker="D", s=46, color=PALETTE["accent"], zorder=5, edgecolor="white", linewidth=0.8)
    # axes styling
    ax.set_yticks(range(H))
    ax.set_yticklabels([(r["activity"][:37] + "…") if len(r["activity"]) > 38 else r["activity"] for r in rows], fontsize=8.5, color=PALETTE["ink"])
    ax.set_ylim(H - 0.5, -0.5)
    ax.set_xlim(0, n + 0.25)
    step = 1 if n <= 16 else 2
    ax.set_xticks([k + 0.5 for k in range(0, n, step)])
    ax.set_xticklabels([f"W{k+1}" for k in range(0, n, step)], fontsize=8, color=PALETTE["muted"])
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for k in range(n + 1):
        ax.axvline(k, color=PALETTE["grid"], lw=0.6, zorder=1)
    for s_ in ax.spines.values():
        s_.set_visible(False)
    # weekly load strip
    fde_w = [sum((r["weeks"][k] or 0) for r in rows if r["resource"] == "FDE") for k in range(n)]
    pm_w = [sum((r["weeks"][k] or 0) for r in rows if r["resource"] == "PM") for k in range(n)]
    xs = [k + 0.5 for k in range(n)]
    ax2.bar(xs, fde_w, width=0.62, color=PALETTE["Hands-on"], zorder=3, label="FDE hours")
    ax2.bar(xs, pm_w, width=0.62, bottom=fde_w, color=PALETTE["PM"], zorder=3, label="PM hours")
    pa_w = [sum((r["weeks"][k] or 0) for r in rows if r["resource"] == "Partner") for k in range(n)]
    if any(pa_w):  # v3.9: partner hands-on stacked on top; the capacity line stays FDE-only
        ax2.bar(xs, pa_w, width=0.62, bottom=[a + b for a, b in zip(fde_w, pm_w)], color=PALETTE["Partner"], zorder=3, label="Partner hours")
    ax2.axhline(pace * fdes, color=PALETTE["accent"], lw=1.2, ls="--", zorder=4)
    for x, f, p, q in zip(xs, fde_w, pm_w, pa_w):
        if f + p + q:
            ax2.text(x, f + p + q + 0.8, f"{f + p + q:g}", ha="center", va="bottom", fontsize=7, color=PALETTE["muted"])
    ax2.set_ylim(0, max(max(a + b + c for a, b, c in zip(fde_w, pm_w, pa_w)), pace * fdes) * 1.28)
    ax2.set_ylabel("Hours / week", fontsize=8, color=PALETTE["muted"])
    ax2.tick_params(axis="y", labelsize=7.5, colors=PALETTE["muted"], length=0)
    ax2.tick_params(axis="x", labelsize=8, colors=PALETTE["muted"], length=0)
    ax2.set_xticks([k + 0.5 for k in range(0, n, step)])
    ax2.set_xticklabels([f"W{k+1}" for k in range(0, n, step)])
    ax2.grid(axis="y", color=PALETTE["grid"], lw=0.6, zorder=0)
    for s_ in ax2.spines.values():
        s_.set_visible(False)
    ax2.set_title("Weekly effort", fontsize=9, color=PALETTE["ink"], loc="left", fontweight="bold")
    # legend
    handles = [Patch(fc=PALETTE["Hands-on"], label="Hands-on (FDE)"), Patch(fc=PALETTE["Advisory"], label="Advisory (FDE)"),
               Patch(fc=PALETTE["Buffer"], hatch="////", label="Buffer 15%"), Patch(fc=PALETTE["PM"], label="Project management"),
               *([Patch(fc=PALETTE["Partner"], label="Partner hands-on (not FDE)")] if any(pa_w) else []),
               Line2D([], [], marker="D", ls="none", color=PALETTE["accent"], markeredgecolor="white", label="Workstream milestone"),
               Line2D([], [], ls="--", color=PALETTE["accent"], label=f"FDE capacity {pace * fdes:g} h/wk")]
    fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False, fontsize=8, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(path, dpi=dpi, facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- Databricks logo (downloaded at run time, cached locally)
LOGO_URLS = ["https://upload.wikimedia.org/wikipedia/commons/thumb/6/63/Databricks_Logo.png/1280px-Databricks_Logo.png",
             "https://upload.wikimedia.org/wikipedia/commons/6/63/Databricks_Logo.png"]


def get_logo(work_dir="."):
    """Return a path to the official Databricks logo PNG, or None (callers fall back to the text logo)."""
    import os, urllib.request
    for p in (os.path.join(work_dir, "databricks_logo.png"), "databricks_logo.png"):
        try:
            if os.path.exists(p) and open(p, "rb").read(8) == b"\x89PNG\r\n\x1a\n":
                return p
        except Exception:
            pass
    target = os.path.join(work_dir, "databricks_logo.png")
    for u in LOGO_URLS:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (fde-sow-estimation renderer)"})
            data = urllib.request.urlopen(req, timeout=20).read()
            if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 5000:
                with open(target, "wb") as f:
                    f.write(data)
                return target
        except Exception:
            continue
    return None


def add_header(doc, title, styled=True, work_dir="."):
    """Logo (or text fallback) + document title in every page header. Returns 'image' or 'text'."""
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_TAB_ALIGNMENT
    sec = doc.sections[0]
    hp = sec.header.paragraphs[0]
    logo = get_logo(work_dir)
    mode = "text"
    if logo:
        try:
            hp.add_run().add_picture(logo, height=Inches(0.42))
            mode = "image"
        except Exception:
            logo = None
    if not logo:
        r1 = hp.add_run("databricks"); r1.bold = True; r1.font.size = Pt(14)
        if styled: r1.font.color.rgb = RGBColor(0xFF, 0x36, 0x21)
    usable = sec.page_width - sec.left_margin - sec.right_margin
    hp.paragraph_format.tab_stops.add_tab_stop(usable, WD_TAB_ALIGNMENT.RIGHT)
    r2 = hp.add_run("\t" + title); r2.bold = True; r2.font.size = Pt(10)
    return mode


def _make_visual(m, out_path, status):
    """Create the roadmap PNG next to out_path; record the result in status['visual']."""
    png = os.path.splitext(out_path)[0] + "_roadmap.png"
    try:
        gantt_png(m, png)
        status["visual"] = png
        return png
    except Exception as e:
        status["visual"] = f"skipped: {e}"
        return None


def to_markdown(m, path, status=None):
    status = status if status is not None else {}
    lines = ["# Statement of Work", ""]
    for kind, p in sections(m):
        if kind == "title": lines += [f"**{p}**", ""]
        elif kind == "h": lines += [f"## {p}", ""]
        elif kind == "sub": lines += [f"**{p}**", ""]
        elif kind in ("p", "note"): lines += [p, ""]
        elif kind == "bullets": lines += [f"- {b}" for b in p] + [""]
        elif kind == "figure":
            png = _make_visual(m, path, status)
            if png: lines += [f"![{p}]({os.path.basename(png)})", "", f"*{p}*", ""]
        elif kind in ("table", "gantt"):
            lines.append("| " + " | ".join(p["head"]) + " |")
            lines.append("|" + "---|" * len(p["head"]))
            for r in p["rows"]: lines.append("| " + " | ".join(str(x).replace("\n", " ") for x in r) + " |")
            if p.get("total"): lines.append("| " + " | ".join(f"**{x}**" if x else "" for x in p["total"]) + " |")
            lines.append("")
        elif kind == "signature":
            lines += ["---", "| For Databricks, Inc. | For " + p + " |", "|---|---|",
                      "| Signature: | Signature: |", "| Name: | Name: |", "| Title: | Title: |", "| Date: | Date: |"]
    open(path, "w", encoding="utf-8").write("\n".join(lines))


def to_docx(m, path, styled=True, status=None):
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    status = status if status is not None else {}

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1)
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10)

    def shade(cell, hexcolor):
        if not styled: return
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
        tcPr.append(shd)

    status["logo"] = add_header(doc, "Statement of Work", styled, os.path.dirname(os.path.abspath(path)))

    def table(p, gantt=False):
        head = p["head"]
        t = doc.add_table(rows=1, cols=len(head))
        t.style = "Table Grid"
        for i, h in enumerate(head):
            c = t.rows[0].cells[i]; c.text = str(h)
            for run in c.paragraphs[0].runs: run.bold = True
            shade(c, "D9E7FD")
        for r in p["rows"]:
            cells = t.add_row().cells
            for i, v in enumerate(r):
                cells[i].text = str(v)
                if gantt and i >= 2 and str(v).strip():
                    shade(cells[i], "B4C7E7")
        if p.get("total"):
            cells = t.add_row().cells
            for i, v in enumerate(p["total"]):
                cells[i].text = str(v)
                for run in cells[i].paragraphs[0].runs: run.bold = True
                shade(cells[i], "B4C7E7")
        if gantt and styled:
            for row in t.rows:
                for c in row.cells:
                    for para in c.paragraphs:
                        for run in para.runs: run.font.size = Pt(8)
        doc.add_paragraph()

    for kind, p in sections(m):
        if kind == "title":
            para = doc.add_paragraph(); run = para.add_run(p); run.bold = True
        elif kind == "h":
            para = doc.add_paragraph(); run = para.add_run(p); run.bold = True; run.underline = True; run.font.size = Pt(11)
        elif kind == "sub":
            para = doc.add_paragraph(); run = para.add_run(p); run.bold = True
        elif kind == "p":
            doc.add_paragraph(p)
        elif kind == "note":
            para = doc.add_paragraph(); run = para.add_run(p); run.font.size = Pt(8)
        elif kind == "figure":
            png = _make_visual(m, path, status)
            if png:
                doc.add_picture(png, width=Inches(6.5))
                cap = doc.add_paragraph(); run = cap.add_run(p); run.italic = True; run.font.size = Pt(8)
        elif kind == "bullets":
            for b in p: doc.add_paragraph(str(b), style="List Bullet")
        elif kind == "table":
            table(p)
        elif kind == "gantt":
            table(p, gantt=True)
        elif kind == "signature":
            doc.add_page_break()
            t = doc.add_table(rows=5, cols=2)
            t.rows[0].cells[0].text = "For Databricks, Inc."; t.rows[0].cells[1].text = f"For {p}"
            for i, lab in enumerate(["Signature:", "Name:", "Title:", "Date:"], 1):
                t.rows[i].cells[0].text = lab + " ____________________"; t.rows[i].cells[1].text = lab + " ____________________"
    doc.save(path)


def self_check(m, path):
    from docx import Document
    d = Document(path)
    text = "\n".join(p.text for p in d.paragraphs)
    for t in d.tables:
        for row in t.rows:
            for c in row.cells: text += "\n" + c.text
    problems = []
    if BANNED.search(text): problems.append("banned term found")
    tt = totals(m)
    if f"{tt['fde_hours']:g}" not in text: problems.append("FDE total not found in document")
    if "Scope of Services" not in text: problems.append("Scope of Services missing")
    if "Timelines" not in text: problems.append("Timelines table missing")
    return problems


def run_validator(m):
    """Mode F validation (sizing rules downgraded; guardrails stay ERROR) if validate_estimate.py sits next to this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    if not os.path.exists(os.path.join(here, "validate_estimate.py")):
        return [], [], "validate_estimate.py not found next to the renderer; full rule set NOT checked"
    sys.path.insert(0, here)
    import validate_estimate as ve
    f = ve.run(m, mode="F")
    return ([x for x in f if x["severity"] == "ERROR"], [x for x in f if x["severity"] == "WARNING"], "validated (Mode F)")


def main(json_path, out_path, skip_validate=False):
    m = load(json_path)
    errs = validate(m)
    if errs:
        print(json.dumps({"status": "invalid", "errors": errs}, indent=2)); return 2
    if not skip_validate:
        verr, _vwarn, _vnote = run_validator(m)
        if verr:
            print(json.dumps({"status": "invalid", "validator_errors": verr}, indent=2)); return 2
    md_path = os.path.splitext(out_path)[0] + ".md"
    status = {"visual": "not requested"}
    try:
        import docx  # noqa: F401
    except ImportError:
        try:
            import subprocess
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "python-docx"], check=True, timeout=180)
        except Exception:
            pass
    mode = "styled"
    try:
        to_docx(m, out_path, styled=True, status=status)
    except ImportError:
        to_markdown(m, md_path, status)
        print(json.dumps({"status": "fallback_markdown", "file": md_path, "visual": status["visual"], "totals": totals(m)}, indent=2)); return 0
    except Exception as e:
        mode = f"plain (styled failed: {e})"
        try:
            to_docx(m, out_path, styled=False, status=status)
        except Exception as e2:
            to_markdown(m, md_path, status)
            print(json.dumps({"status": "fallback_markdown", "file": md_path, "error": str(e2), "visual": status["visual"], "totals": totals(m)}, indent=2)); return 0
    problems = self_check(m, out_path)
    print(json.dumps({"status": "ok" if not problems else "check_failed", "mode": mode, "file": out_path,
                      "visual": status["visual"], "logo": status.get("logo"), "totals": totals(m), "problems": problems}, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    _args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(_args[0], _args[1], skip_validate="--skip-validate" in sys.argv))
